"""Fetch one already approved publisher document on a default practice evidence miss."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from artifact_lock import ArtifactBusy, hold
import pdf_engine
import practice_cdc_sources as cdc
import practice_gina_source as gina
import practice_evidence_snapshot as uspstf

USPSTF_STATEMENTS = {
    f"https://{uspstf.PUBLISHER}/uspstf/recommendation/{path}": title for path, title in (
        ("hepatitis-b-virus-infection-in-pregnant-women-screening", "Hepatitis B Virus Infection in Pregnant Women: Screening"),
        ("hepatitis-b-virus-infection-screening", "Hepatitis B Virus Infection in Adolescents and Adults: Screening"),
        ("osteoporosis-screening", "Osteoporosis to Prevent Fractures: Screening"),
    )
}
APPROVED_URLS = frozenset(cdc.DOCUMENTS) | frozenset(USPSTF_STATEMENTS) | {gina.URL}
MAX_REQUESTS = 3
CACHE_NAME = "practice-publisher-lookup"


def approved_sections(url: str) -> frozenset[str]:
    if url == gina.URL:
        return frozenset({gina.SECTION})
    if url in USPSTF_STATEMENTS:
        return frozenset(uspstf.SECTIONS)
    return frozenset(" — ".join(parts) for parts in cdc.DOCUMENTS[url][2]) if url in cdc.DOCUMENTS else frozenset()


def approved_title(url: str) -> str | None:
    if url == gina.URL:
        return gina.TITLE
    return f"CDC {cdc.DOCUMENTS[url][0]}" if url in cdc.DOCUMENTS else USPSTF_STATEMENTS.get(url)


def document_path(root: Path, url: str) -> Path:
    if url not in APPROVED_URLS:
        raise ValueError("Publisher document is outside the approved catalogue.")
    return root / sha256(url.encode()).hexdigest()


def _download(url: str) -> str | bytes:
    if url not in APPROVED_URLS:
        raise ValueError("Publisher URL is outside the approved catalogue.")
    completed = subprocess.run(
        ["curl", "--disable", "--proto", "=https", "--max-redirs", "0", "--fail", "--silent", "--show-error",
         "--max-time", "10", "--max-filesize", str(uspstf.MAX_BYTES), "--write-out", "\n%{http_code}", url],
        capture_output=True, check=True, timeout=12,
    )
    html, _, status = completed.stdout.rpartition(b"\n")
    if status != b"200" or len(html) > uspstf.MAX_BYTES:
        raise ValueError("Publisher response did not meet the acquisition bounds.")
    return html if url == gina.URL else html.decode("utf-8")


class PublisherLookup:
    """Limit live reads to one attempt per approved URL and three attempts per batch."""

    def __init__(self, root: Path, *, download: Callable[[str], str | bytes] = _download) -> None:
        self.root = root
        self.download = download
        self.attempted: set[str] = set()

    def acquire(self, url: str) -> bool | None:
        if url not in APPROVED_URLS or url in self.attempted or len(self.attempted) >= MAX_REQUESTS:
            return None
        self.attempted.add(url)
        destination = document_path(self.root, url)
        if self.root.parent.is_symlink() or self.root.is_symlink() or destination.is_symlink():
            return False
        try:
            payload = self.download(url)
            observed = date.today()
            if url == gina.URL and isinstance(payload, bytes):
                files = gina.capture_document(payload, observed)
            elif not isinstance(payload, str) or url == gina.URL:
                raise ValueError("Unexpected publisher document format.")
            elif url in cdc.DOCUMENTS:
                files = cdc.capture_document(url, payload, observed)
            else:
                files = uspstf.capture_document(url, payload, observed, expected_title=USPSTF_STATEMENTS[url])
            destination.mkdir(mode=0o700, parents=True, exist_ok=True)
            manifest = destination / uspstf.PRACTICE_MANIFEST_FILENAME
            with hold(manifest, "capture approved practice publisher evidence"):
                if self.root.is_symlink() or destination.is_symlink() or manifest.is_symlink():
                    return False
                for entry, content in files:
                    uspstf._atomic_write(destination / entry["path"], content)
                if url in cdc.DOCUMENTS:
                    notice = cdc.attribution_notice((url,))
                elif url == gina.URL:
                    notice = f"© Global Initiative for Asthma, 2026. {gina.TITLE}. {gina.SECTION}. {url}\n".encode()
                else:
                    notice = ("Source: U.S. Preventive Services Task Force. AHRQ and HHS do not endorse this excerpt. "
                              f"For local noncommercial use. {url}\nCopyright notice: {uspstf.COPYRIGHT_NOTICE}\n").encode()
                uspstf._atomic_write(destination / "PUBLISHER-ATTRIBUTION.txt", notice)
                uspstf._atomic_write(manifest, (json.dumps([entry for entry, _ in files]) + "\n").encode())
        except (ArtifactBusy, pdf_engine.EngineUnavailable, OSError, ValueError, subprocess.SubprocessError):
            return False
        return True
