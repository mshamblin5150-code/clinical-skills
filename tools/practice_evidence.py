"""Retrieve bounded source excerpts and citation locators for a practice question."""

from __future__ import annotations

import hashlib
import heapq
import json
import math
import os
import re
import sqlite3
import stat
from collections import Counter
from collections.abc import Iterator
from contextlib import ExitStack, closing
from dataclasses import dataclass
from datetime import date
from pathlib import Path, PurePosixPath, PureWindowsPath
from subprocess import SubprocessError
from typing import Literal, TypedDict
from urllib.parse import urlsplit

import artifact_provenance
import coverage_registry
import guidelines_catalog
import guidelines_currency
import guidelines_search
from practice_age_rows import GRADE_HEADER, select_age_row
import practice_evidence_snapshot
from repo_root import output_root

MAX_PASSAGES = 4
MAX_PASSAGE_CHARS = 700
MAX_QUESTION_CHARS = 8_000
MAX_FILE_BYTES = 1_000_000
MAX_SOURCES = 128
MAX_LOCATORS = 3
MAX_LOOKUP_FILES = 12
MAX_LOOKUP_PASSAGES = 2
LOCATOR_REGISTRY = "reference/blind-practice-locators.json"
REPO_ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"[a-z\d]+")
STOP_WORDS = frozenset("""
    about after again also and are been before being but can could does during each
    first following from had has have her here him his how into its may most next
    now one only ought out patient per she should shows some than that the their
    them then there these they this those through too use very was were what when
    where which who whom will with would year years yes you your
""".split())

Status = Literal["primary_evidence", "locator_only", "access_failure", "no_match"]


class PassageTableContext(TypedDict, total=False):
    table_header: str
    lookup_origin: str
    document_digest: str


class Passage(PassageTableContext):
    id: str
    text: str
    title: str
    section: str
    url: str
    primary: bool
    topic: str
    version: str
    source_path: str
    freshness: str
    edition_observed: str


class OfficialLocator(TypedDict):
    id: str
    title: str
    section: str
    url: str
    access: str


class RetrievalLocators(TypedDict, total=False):
    locators: list[OfficialLocator]


class Retrieval(RetrievalLocators):
    status: Status
    passages: list[Passage]
    issues: list[str]


@dataclass(frozen=True)
class LocatorMatch:
    locator: OfficialLocator
    topic_phrases: tuple[str, ...]
    authority_named: bool


@dataclass(frozen=True)
class Source:
    path: str
    title: str
    section: str
    url: str
    primary: bool
    topic: str
    version: str
    freshness: str
    edition_observed: str = ""

    def passage(self, text: str, table_header: str | None = None) -> Passage:
        identity = "\0".join((self.path, self.version, self.section, self.url, text))
        result: Passage = {
            "id": hashlib.sha256(identity.encode()).hexdigest()[:24],
            "text": text,
            "title": self.title,
            "section": self.section,
            "url": self.url,
            "primary": self.primary,
            "topic": self.topic,
            "version": self.version,
            "source_path": self.path,
            "freshness": self.freshness,
            "edition_observed": self.edition_observed,
        }
        if table_header is not None:
            result["table_header"] = table_header
        return result


@dataclass(frozen=True)
class DocumentMatch:
    source: Source
    length: int
    terms: dict[str, int]
    excerpt: str
    excerpt_matches: int
    digest: str
    table_header: str | None = None


def _words(text: str) -> list[str]:
    return [word for word in guidelines_search.tokens(text) if len(word) >= 3 and word not in STOP_WORDS]


def _source_url(value: str) -> str:
    if any(character.isspace() or ord(character) < 32 for character in value):
        return ""
    try:
        parsed = urlsplit(value)
        if parsed.scheme in {"https", "http"} and parsed.hostname and not (parsed.username or parsed.password):
            return value
    except ValueError:
        pass
    return ""


def _phrase_text(text: str) -> str:
    return " " + " ".join(WORD.findall(text.casefold())) + " "


def _phrases(values: object) -> tuple[str, ...]:
    if not isinstance(values, list) or len(values) > 24:
        return ()
    phrases = (_phrase_text(value) for value in values if isinstance(value, str) and len(value) <= 100)
    return tuple(phrase for phrase in phrases if phrase.strip())


def _official_locators(question: str) -> list[LocatorMatch]:
    try:
        rows = json.loads(_read(REPO_ROOT, LOCATOR_REGISTRY))
    except (OSError, RuntimeError, ValueError):
        return []
    if not isinstance(rows, list) or len(rows) > MAX_SOURCES:
        return []
    text = _phrase_text(question)
    matches: list[tuple[int, LocatorMatch]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        fields = {}
        for key in ("id", "title", "section", "url", "access"):
            value = row.get(key)
            if isinstance(value, str) and value.strip() and len(value) <= 400 and value.isprintable():
                fields[key] = value.strip()
        if len(fields) != 5 or fields["id"] in seen or not _source_url(fields["url"]).startswith("https://"):
            continue
        phrases = _phrases(row.get("terms"))
        score = max((len(phrase.split()) for phrase in phrases if phrase in text), default=0)
        if score:
            seen.add(fields["id"])
            locator: OfficialLocator = {
                "id": fields["id"], "title": fields["title"], "section": fields["section"],
                "url": fields["url"], "access": fields["access"],
            }
            named = any(phrase in text for phrase in _phrases(row.get("authorities")))
            matches.append((score, LocatorMatch(locator, phrases, named)))
    ranked = heapq.nlargest(MAX_LOCATORS, matches, key=lambda match: (match[1].authority_named, match[0]))
    return [record for _, record in ranked]


def _locator_url(value: str) -> tuple[str, str]:
    parsed = urlsplit(value)
    return (parsed.hostname or "").removeprefix("www."), parsed.path.rstrip("/")


def _document_url(value: str) -> str:
    return value.partition("#")[0]


def _in_locator_scope(passage: Passage, matches: list[LocatorMatch]) -> bool:
    if not passage["primary"] or not matches:
        return True
    named_urls = {_locator_url(match.locator["url"]) for match in matches if match.authority_named}
    if named_urls:
        return _locator_url(passage["url"]) in named_urls
    text = _phrase_text(f"{passage['title']} {passage['topic']} {passage['section']} {passage['text']}")
    return any(phrase in text for match in matches for phrase in match.topic_phrases)


def _read(root: Path, relative: str) -> str:
    location = PurePosixPath(relative)
    if not location.parts or location.is_absolute() or ".." in location.parts or (
        "\\" in relative or ":" in relative or PureWindowsPath(relative).drive
    ):
        raise ValueError("source path is outside the corpus")
    if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW"):
        directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        with ExitStack() as cleanup:
            directory = os.open(root, directory_flags)
            cleanup.callback(os.close, directory)
            for part in location.parts[:-1]:
                directory = os.open(part, directory_flags, dir_fd=directory)
                cleanup.callback(os.close, directory)
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            descriptor = os.open(location.parts[-1], flags, dir_fd=directory)
            with os.fdopen(descriptor, "rb") as stream:
                if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValueError("source must be a regular text file")
                data = stream.read(MAX_FILE_BYTES + 1)
    else:
        path = (root / location).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("source path is unavailable or outside the corpus")
        with path.open("rb") as stream:
            data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES or b"\0" in data or not data.strip():
        raise ValueError("source is not a bounded text file")
    return data.decode("utf-8")


def _manifest_source(entry: object) -> Source | None:
    if not isinstance(entry, dict) or type(entry.get("active")) is not bool or type(entry.get("primary")) is not bool:
        raise ValueError("source flags must be boolean")
    if not entry["active"]:
        return None
    fields: dict[str, str] = {}
    for key in ("path", "title", "section", "url", "topic", "version"):
        value = entry.get(key)
        if key == "version" and type(value) is int:
            value = str(value)
        if not isinstance(value, str) or not value.strip() or len(value) > 400 or not value.isprintable():
            raise ValueError("source metadata is incomplete")
        fields[key] = value.strip()
    if not _source_url(fields["url"]):
        raise ValueError("source URL is invalid")
    return Source(
        fields["path"], fields["title"], fields["section"], fields["url"], entry["primary"],
        fields["topic"], fields["version"], "manifest_active",
    )


def _chunks(text: str) -> Iterator[str]:
    text = re.sub(r"(?m)^ {0,3}#{1,6}[ \t]+.*$", "", text)
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        while len(paragraph) > MAX_PASSAGE_CHARS:
            end = paragraph.rfind(" ", 0, MAX_PASSAGE_CHARS + 1)
            end = end if end >= MAX_PASSAGE_CHARS // 2 else MAX_PASSAGE_CHARS
            yield paragraph[:end]
            paragraph = paragraph[end:].lstrip()
        if paragraph:
            yield paragraph


def _score(passage: str, query: set[str], metadata: str = "") -> tuple[int, int]:
    content = set(_words(passage)) & query
    context = set(_words(metadata)) & query
    if not content or len(content | context) < min(2, len(query)):
        return (0, 0)
    return (2 * len(content) + len(context), len(content))


def _excerpt_score(text: str, query: set[str]) -> tuple[int, int]:
    overlap = set(WORD.findall(text.casefold())) & query
    meaningful = {term for term in overlap if term not in STOP_WORDS and (len(term) >= 3 or term.isdecimal())}
    return len(meaningful), len(overlap)


def _manifest_candidates(
    root: Path, question: str, issues: set[str], *, public_snapshot: bool = False, verified_local: bool = False,
    within: tuple[str, str] | None = None, exclude: frozenset[str] = frozenset(),
) -> Iterator[tuple[tuple[float, int], Passage]]:
    try:
        root = root.resolve()
        entries = json.loads(_read(root, "manifest.json"))
        if not isinstance(entries, list) or len(entries) > MAX_SOURCES:
            raise ValueError("manifest must be a bounded array")
    except (OSError, RuntimeError, ValueError):
        issues.add("local_manifest_unavailable" if verified_local else
                   "snapshot_unavailable" if public_snapshot else "manifest_unavailable")
        return

    query = set(WORD.findall(question.casefold()))
    documents: list[DocumentMatch] = []
    blocked_topic_matches = 0
    matched_files = 0
    document_frequency: Counter[str] = Counter()
    for entry in entries:
        try:
            source = _manifest_source(entry)
        except ValueError:
            issues.add("manifest_entry_invalid")
            continue
        if source is None or (within is not None and (not source.primary or (_document_url(source.url), source.version) != within)):
            continue
        matched_files += 1
        if within is not None and matched_files > MAX_LOOKUP_FILES:
            issues.add("document_lookup_bound_exceeded")
            return
        try:
            text = _read(root, source.path)
        except (OSError, RuntimeError, ValueError):
            issues.add("source_unavailable")
            if source.primary:
                blocked_topic_matches = max(blocked_topic_matches, len(set(_words(source.topic)) & query))
            continue
        digest = hashlib.sha256(text.encode()).hexdigest()
        if public_snapshot or (verified_local and source.primary) or "observed" in entry or "sha256" in entry:
            try:
                observed = date.fromisoformat(entry["observed"])
                if not 0 <= (date.today() - observed).days <= practice_evidence_snapshot.REFRESH_AFTER_DAYS:
                    raise ValueError("publisher snapshot is outside its refresh interval")
                if digest != entry["sha256"]:
                    raise ValueError("publisher snapshot changed after capture")
            except (KeyError, TypeError, ValueError):
                issues.add("local_source_unverified" if verified_local else "snapshot_unverified")
                continue
            source = Source(
                source.path, source.title, source.section, source.url, source.primary, source.topic,
                source.version, "authorized_local_observed" if verified_local else "publisher_observed", observed.isoformat(),
            )
        tokens = WORD.findall(f"{source.title} {source.topic} {text}".casefold())
        matching = Counter(word for word in tokens if word in query)
        document_frequency.update(matching.keys())
        excerpt = max((chunk for chunk in _chunks(text) if chunk not in exclude),
                      key=lambda chunk: _excerpt_score(chunk, query), default="")
        table_header = None
        if public_snapshot and source.section == "Recommendation Summary":
            age_row = select_age_row(question, text)
            if age_row and age_row not in exclude and len(age_row) + 1 + len(GRADE_HEADER) <= MAX_PASSAGE_CHARS:
                excerpt = age_row
                table_header = GRADE_HEADER
        excerpt_matches = _excerpt_score(excerpt, query)[0]
        documents.append(DocumentMatch(source, len(tokens), dict(matching), excerpt, excerpt_matches, digest, table_header))

    if not documents:
        return
    available_topic_matches = max(
        (len(set(_words(doc.source.topic)) & query) for doc in documents if doc.source.primary), default=0
    )
    if blocked_topic_matches >= 2 and blocked_topic_matches > available_topic_matches:
        issues.add("governing_source_unavailable")
        return
    average_length = sum(document.length for document in documents) / len(documents) or 1
    weights = {
        word: math.log1p((len(documents) - count + 0.5) / (count + 0.5))
        for word, count in document_frequency.items()
    }
    origin = "publisher_snapshot" if public_snapshot else "approved_local" if verified_local else "explicit_manifest"
    grouped: dict[tuple[str, str], list[tuple[str, ...]]] = {}
    for row in documents:
        source = row.source
        if source.primary:
            key = (_document_url(source.url), source.version)
            grouped.setdefault(key, []).append((source.path, source.section, source.title, source.edition_observed, row.digest))
    fingerprints = {key: hashlib.sha256(json.dumps(sorted(values), ensure_ascii=False).encode()).hexdigest()
                    for key, values in grouped.items()}
    for document in sorted(documents, key=lambda item: item.source.path):
        if not document.excerpt_matches:
            continue
        normalization = 1.2 * (0.25 + 0.75 * document.length / average_length)
        score = math.fsum(
            weights[word] * frequency * 2.2 / (frequency + normalization)
            for word, frequency in document.terms.items()
        )
        if public_snapshot:
            topic_words = set(_words(document.source.topic)) & query
            if not topic_words and document.excerpt_matches < 2:
                continue
            score += math.fsum(weights[word] for word in topic_words if word in weights)
        if score:
            source = document.source
            passage = source.passage(document.excerpt, document.table_header)
            if source.primary:
                passage["lookup_origin"] = origin
                passage["document_digest"] = fingerprints[(_document_url(source.url), source.version)]
            yield (score, document.excerpt_matches), passage


def lookup_again(question: str, packet: Retrieval, source_root: Path | None, source_id: str) -> list[Passage]:
    """Return new bounded excerpts from the same unchanged authorized document and edition."""
    anchor = next((p for p in packet["passages"] if p["primary"] and p["id"] == source_id), None)
    if anchor is None or not anchor.get("document_digest") or not anchor["version"]:
        return []
    origin = anchor.get("lookup_origin")
    if source_root is not None:
        if origin != "explicit_manifest":
            return []
        root = source_root
    elif origin == "publisher_snapshot":
        root = practice_evidence_snapshot.snapshot_root()
    elif origin == "approved_local":
        root = output_root() / "practice-sources"
        if root.is_symlink():
            return []
    else:
        return []
    within = (_document_url(anchor["url"]), anchor["version"])
    exclude = frozenset(p["text"] for p in packet["passages"] if (_document_url(p["url"]), p["version"]) == within)
    issues: set[str] = set()
    candidates = _manifest_candidates(root, question[:MAX_QUESTION_CHARS], issues, public_snapshot=origin == "publisher_snapshot",
                                      verified_local=origin == "approved_local", within=within, exclude=exclude)
    ranked = heapq.nlargest(MAX_LOOKUP_PASSAGES, candidates, key=lambda candidate: candidate[0])
    return [passage for _, passage in ranked if passage.get("document_digest") == anchor["document_digest"]]


def _catalog_url(citation: str) -> str:
    doi = re.fullmatch(r"10\.\d{4,9}/\S+", citation)
    return f"https://doi.org/{doi[0]}" if doi else _source_url(citation)


def _index_passages(
    words: list[str], catalog: list[guidelines_catalog.Row], registry: guidelines_currency.Registry,
    issues: set[str],
) -> Iterator[tuple[tuple[int, int], Passage]]:
    editions = {(entry.society, entry.filename): entry for entry in registry.documents}
    documents = {f"{row.society}/{row.filename.removesuffix('.pdf')}": row for row in catalog}
    unique_words = list(dict.fromkeys(words))
    fts_query = " OR ".join(f'"{word}"' for word in unique_words[:24])
    try:
        commit = artifact_provenance.checkout_commit(REPO_ROOT)
        with closing(guidelines_search.open_index(expected_commit=commit)) as index:
            hits = guidelines_search.search(index, fts_query, raw=True, limit=24)
    except (OSError, SubprocessError, sqlite3.Error):
        issues.add("index_unavailable")
        return
    except (ValueError, guidelines_search.NotAnIndex):
        issues.add("index_unverified")
        return
    for hit in hits:
        row = documents.get(hit.doc_id)
        if row is None:
            continue
        edition = editions.get((row.society, row.filename))
        if edition is None or edition.verdict != "current" or edition.superseded_by:
            continue
        url = _catalog_url(row.citation) or _catalog_url(edition.join_value)
        if (
            hit.from_snippet
            or len(hit.line) >= guidelines_search.MAX_LINE
            or not url
            or row.cls not in {"guideline", "recommendation-statement"}
        ):
            continue
        score = _score(hit.line, set(unique_words), row.topic)
        if score > (0, 0):
            source = Source(
                f"{row.society}/{row.filename}", row.title, f"Page {hit.page}", url, True,
                row.topic, row.year, "registry_current", edition.observed,
            )
            yield score, source.passage(hit.line)


def _repository_candidates(
    question: str, words: list[str], issues: set[str]
) -> Iterator[tuple[tuple[float, int], Passage]]:
    query = set(words)
    private_sources = output_root() / "practice-sources"
    if private_sources.is_symlink():
        issues.add("local_manifest_unavailable")
    elif private_sources.exists():
        yield from _manifest_candidates(private_sources, question, issues, verified_local=True)
    snapshot = practice_evidence_snapshot.snapshot_root()
    if snapshot.exists():
        yield from _manifest_candidates(snapshot, question, issues, public_snapshot=True)
    try:
        catalog, _, catalog_problems = guidelines_catalog.parse_catalog(
            _read(REPO_ROOT, "reference/guidelines-catalog.md")
        )
        registry = guidelines_currency.parse_registry(_read(REPO_ROOT, "reference/guidelines-currency.md"))
        if catalog_problems or registry.problems:
            raise ValueError("catalog or currency registry is invalid")
    except (OSError, RuntimeError, ValueError):
        issues.add("catalog_unavailable")
    else:
        yield from _index_passages(words, catalog, registry, issues)

    try:
        entries, problems = coverage_registry.parse_registry(_read(REPO_ROOT, "reference/thresholds/coverage.md"))
        if problems:
            raise ValueError("coverage registry is invalid")
    except (OSError, RuntimeError, ValueError):
        issues.add("coverage_unavailable")
        return
    for entry in entries:
        score = _score(entry.topic, query)
        if score == (0, 0) or entry.state not in {"sheet", "unread"}:
            continue
        path = f"reference/thresholds/{entry.artifact}"
        if entry.state == "sheet":
            try:
                _read(REPO_ROOT, path)
            except (OSError, RuntimeError, ValueError):
                issues.add("threshold_sheet_unavailable")
                continue
        else:
            path = "reference/thresholds/coverage.md"
        source = Source(
            path, entry.topic, f"Coverage registry line {entry.line}", "", False,
            entry.topic, "", "locator_only",
        )
        yield score, source.passage(f"Threshold coverage for {entry.topic}: {entry.state}.")


def retrieve(question: str, source_root: Path | None = None) -> Retrieval:
    """Return excerpts scoped to a question and any access issues observed."""
    question = question[:MAX_QUESTION_CHARS]
    words = _words(question)
    locators = _official_locators(question) if source_root is None and words else []
    issues: set[str] = set()
    if not words:
        candidates: Iterator[tuple[tuple[float, int], Passage]] = iter(())
    elif source_root is None:
        candidates = _repository_candidates(question, words, issues)
    else:
        candidates = _manifest_candidates(source_root, question, issues)
    scoped = (candidate for candidate in candidates if _in_locator_scope(candidate[1], locators))
    ranked = heapq.nlargest(MAX_PASSAGES, scoped, key=lambda candidate: (candidate[1]["primary"], candidate[0]))
    passages = [passage for _, passage in ranked]
    if any(passage["primary"] for passage in passages):
        status: Status = "primary_evidence"
    elif passages or locators:
        status = "locator_only"
    elif issues:
        status = "access_failure"
    else:
        status = "no_match"
    result: Retrieval = {"status": status, "passages": passages, "issues": sorted(issues)}
    if locators:
        result["locators"] = [match.locator for match in locators]
    return result
