"""Refresh a local snapshot of selected public USPSTF recommendation sections."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import TypedDict
from urllib.error import URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import guidelines_currency
from console_codec import require_python_floor, use_utf8
from repo_root import ensure_outside_checkout

REPO_ROOT = Path(__file__).resolve().parents[1]
PRACTICE_MANIFEST_FILENAME = "manifest.json"
PUBLISHER = "www.uspreventiveservicestaskforce.org"
AB_INDEX = f"https://{PUBLISHER}/uspstf/recommendation-topics/uspstf-a-and-b-recommendations"
COPYRIGHT_NOTICE = f"https://{PUBLISHER}/uspstf/recommendation-topics/copyright-notice"
STATEMENT_PATH = re.compile(r"/uspstf/(?:index\.php/)?recommendation/[a-z0-9-]+/?")
SECTIONS = {"Recommendation Summary", "Clinician Summary", "Clinical Summary"}
MAX_PAGES = 60
MAX_BYTES = 2_000_000
REQUEST_SECONDS = 12
REFRESH_AFTER_DAYS = 30
DECLARED_LIMITS = (
    "Refresh selects a bounded set of public USPSTF final statements and compatible summary sections.",
    "Publisher publication dates and observation dates describe captured passages and do not establish corpus completeness.",
    "The command takes no question text and stores publisher copies only in a local noncommercial cache.",
)


class SnapshotEntry(TypedDict):
    path: str
    title: str
    section: str
    url: str
    primary: bool
    topic: str
    version: str
    active: bool
    observed: str
    sha256: str


def snapshot_root() -> Path:
    return Path.home() / ".cache" / "clinical-skills" / "practice-evidence"


def _publisher_url(url: str) -> bool:
    parsed = urlsplit(url)
    return parsed.scheme == "https" and parsed.netloc == PUBLISHER and not parsed.fragment and (
        bool(STATEMENT_PATH.fullmatch(parsed.path) and not parsed.query)
        or url == AB_INDEX
        or parsed.path == "/uspstf/topic_search_results" and parsed.query == "topic_status=P"
    )


class PublisherRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _publisher_url(newurl):
            raise URLError("publisher redirected outside the authorized sources")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download(url: str) -> str:
    if not _publisher_url(url):
        raise ValueError("unexpected publisher URL")
    opener = build_opener(PublisherRedirect())
    request = Request(url, headers={"User-Agent": "clinical-skills-public-practice-snapshot/1"})
    deadline = time.monotonic() + REQUEST_SECONDS
    payload = bytearray()
    with opener.open(request, timeout=6) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("publisher did not return an HTML recommendation page")
        while chunk := response.read1(64 * 1024):
            payload.extend(chunk)
            if len(payload) > MAX_BYTES or time.monotonic() > deadline:
                raise ValueError("publisher response exceeds the materialization budget")
    return payload.decode("utf-8")


class IndexLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.urls: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        href = dict(attrs).get("href")
        if tag != "a" or not href:
            return
        url = urljoin(f"https://{PUBLISHER}/", href)
        if _publisher_url(url) and STATEMENT_PATH.fullmatch(urlsplit(url).path):
            canonical = url.replace("/index.php/", "/").rstrip("/")
            if canonical not in self.urls:
                self.urls.append(canonical)


class RecommendationPage(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.article = False
        self.ignored = 0
        self.heading = ""
        self.heading_parts: list[str] = []
        self.publication_heading = False
        self.final = False
        self.archived = False
        self.title = ""
        self.version = ""
        self.section = ""
        self.table_row = False
        self.sections: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        css = (attributes.get("class") or "").split()
        if attributes.get("id") == "archivedribbon":
            self.archived = True
        if tag == "article" and "ahrquspstf" in css:
            self.article = True
        if not self.article:
            return
        if tag in {"script", "style", "svg"}:
            self.ignored += 1
        if self.ignored:
            return
        if tag in {"h1", "h2", "h3", "h4"}:
            self.heading = tag
            self.heading_parts = []
            self.publication_heading = "pubdate" in css
        elif tag == "br" and self.section in SECTIONS:
            self.sections[self.section].append(" ")
        elif tag == "tr" and self.section in SECTIONS:
            self.table_row = True

    def handle_data(self, data: str) -> None:
        if not self.article or self.ignored:
            return
        if self.heading:
            self.heading_parts.append(data)
        elif self.section in SECTIONS:
            self.sections[self.section].append(data)

    def handle_endtag(self, tag: str) -> None:
        if not self.article:
            return
        if tag in {"script", "style", "svg"}:
            self.ignored = max(0, self.ignored - 1)
            return
        if self.ignored:
            return
        if tag == "article":
            self.article = False
        elif tag == self.heading:
            label = " ".join("".join(self.heading_parts).split())
            if label.casefold() in {"archived recommendation", "this recommendation is out of date"}:
                self.archived = True
            elif label == "Final Recommendation Statement":
                self.final = True
            elif self.publication_heading:
                self.version = label
            elif tag == "h1":
                self.title = label
            elif tag in {"h2", "h3"} or label in SECTIONS:
                self.section = label
                if label in SECTIONS:
                    self.sections.setdefault(label, [])
            self.heading = ""
        elif self.section in SECTIONS:
            if tag == "tr":
                self.table_row = False
                self.sections[self.section].append("\n\n")
            elif tag in {"p", "li", "table"}:
                self.sections[self.section].append(" " if self.table_row else "\n\n")
            elif tag in {"td", "th"}:
                self.sections[self.section].append(" | ")

    def extracted(self) -> dict[str, str]:
        if not self.final or self.archived or not self.title or not self.version:
            raise ValueError("page lacks a final recommendation title or publication date")
        datetime.strptime(self.version, "%B %d, %Y")
        sections: dict[str, str] = {}
        for heading, tokens in self.sections.items():
            paragraphs = (" ".join(part.split()).strip(" |") for part in "".join(tokens).split("\n\n"))
            text = "\n\n".join(part for part in paragraphs if part)
            if len(text) >= 40:
                sections[heading] = text
        if "Recommendation Summary" not in sections:
            raise ValueError("page lacks a usable recommendation summary")
        if "Clinical Summary" in sections and "Clinician Summary" in sections:
            del sections["Clinical Summary"]
        return sections


def _parse_statement(html: str) -> tuple[RecommendationPage, dict[str, str]]:
    page = RecommendationPage()
    page.feed(html)
    page.close()
    return page, page.extracted()


def _capture(url: str) -> tuple[str, RecommendationPage, dict[str, str]]:
    return url, *_parse_statement(_download(url))


def _section_files(
    url: str, page: RecommendationPage, sections: dict[str, str], observed: str,
) -> list[tuple[SnapshotEntry, bytes]]:
    captures: list[tuple[SnapshotEntry, bytes]] = []
    for section, text in sections.items():
        content = text.encode("utf-8")
        digest = hashlib.sha256(content).hexdigest()
        entry: SnapshotEntry = {
            "path": f"{digest}.txt", "title": page.title, "section": section, "url": url,
            "primary": True, "topic": page.title, "version": page.version,
            "active": True, "observed": observed, "sha256": digest,
        }
        captures.append((entry, content))
    return captures


def capture_document(url: str, html: str, observed: date, *, expected_title: str) -> list[tuple[SnapshotEntry, bytes]]:
    """Extract approved summary sections from one final USPSTF statement."""
    if not _publisher_url(url) or not STATEMENT_PATH.fullmatch(urlsplit(url).path):
        raise ValueError("unexpected publisher recommendation URL")
    page, sections = _parse_statement(html)
    if page.title != expected_title:
        raise ValueError("publisher recommendation title does not match the approved document")
    if datetime.strptime(page.version, "%B %d, %Y").date() > observed:
        raise ValueError("publisher recommendation date is later than the observation")
    return _section_files(url, page, sections, observed.isoformat())


def _capture_if_available(url: str) -> tuple[str, RecommendationPage, dict[str, str]] | str:
    try:
        return _capture(url)
    except (OSError, ValueError):
        return url


def _atomic_write(path: Path, data: bytes) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def _published_index() -> str:
    registry = guidelines_currency.parse_registry(
        (REPO_ROOT / "reference/guidelines-currency.md").read_text(encoding="utf-8")
    )
    matches = [entry.index for entry in registry.societies if entry.society == "USPSTF"]
    if registry.problems or len(matches) != 1:
        raise ValueError("the owning registry has no usable USPSTF publisher index")
    return matches[0]


def _check_snapshot_destination(manifest: Path) -> None:
    if not manifest.is_symlink() and not manifest.exists():
        return
    try:
        if manifest.is_symlink() or not manifest.is_file():
            raise ValueError
        with manifest.open("rb") as stream:
            raw = stream.read(1_000_001)
        records = json.loads(raw) if len(raw) <= 1_000_000 else None
        if not isinstance(records, list) or not records:
            raise ValueError
        for record in records:
            if not isinstance(record, dict):
                raise ValueError
            digest, url = record.get("sha256"), record.get("url")
            if (
                not isinstance(digest, str)
                or not re.fullmatch(r"[a-f0-9]{64}", digest)
                or record.get("path") != f"{digest}.txt"
                or not isinstance(url, str)
                or not _publisher_url(url)
                or not STATEMENT_PATH.fullmatch(urlsplit(url).path)
                or not isinstance(record.get("observed"), str)
            ):
                raise ValueError
    except (OSError, ValueError) as error:
        raise ValueError("The existing corpus is not a USPSTF snapshot. Select a separate snapshot directory.") from error


def materialize(root: Path, limit: int) -> dict[str, object]:
    """Download a bounded set of public publisher pages without question input."""
    if not 1 <= limit <= MAX_PAGES:
        raise ValueError(f"limit must be between 1 and {MAX_PAGES}")
    root = ensure_outside_checkout(root.resolve(), detail="Public snapshots stay outside worktrees.")
    manifest = root / PRACTICE_MANIFEST_FILENAME
    _check_snapshot_destination(manifest)
    links = IndexLinks()
    unavailable_indexes = []
    for index in (_published_index(), AB_INDEX):
        try:
            links.feed(_download(index))
        except (OSError, ValueError):
            unavailable_indexes.append(index)
    links.close()
    if not links.urls:
        raise ValueError("no public recommendation links were available")

    requested = links.urls[:limit]
    observed = date.today().isoformat()
    entries: list[SnapshotEntry] = []
    unavailable = []
    root.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(_capture_if_available, requested):
            if isinstance(result, str):
                unavailable.append(result)
                continue
            url, page, sections = result
            for entry, content in _section_files(url, page, sections, observed):
                _atomic_write(root / entry["path"], content)
                entries.append(entry)
    report = {
        "observed": observed, "pages_requested": len(requested),
        "pages_materialized": len(requested) - len(unavailable), "sections": len(entries),
        "unavailable": unavailable, "unavailable_indexes": unavailable_indexes,
        "copyright_notice": COPYRIGHT_NOTICE,
    }
    if entries:
        _check_snapshot_destination(manifest)
        _atomic_write(manifest, json.dumps(entries, indent=2).encode("utf-8"))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh-public", action="store_true", required=True,
        help="request public USPSTF pages for local noncommercial use; the command takes no question text",
    )
    parser.add_argument("--root", type=Path, default=snapshot_root(), help="local snapshot directory outside checkouts")
    parser.add_argument("--limit", type=int, default=MAX_PAGES, help="maximum number of public recommendation pages")
    args = parser.parse_args()
    try:
        report = materialize(args.root, args.limit)
        print(json.dumps(report, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(2, f"Public snapshot unavailable: {error}\n")
    return 0 if report["sections"] else 2


if __name__ == "__main__":
    use_utf8()
    require_python_floor()
    raise SystemExit(main())
