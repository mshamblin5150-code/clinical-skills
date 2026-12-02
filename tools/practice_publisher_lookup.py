"""Fetch one already approved publisher document on a default practice evidence miss."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from artifact_lock import ArtifactBusy, hold
import practice_cdc_sources as cdc
import practice_evidence_snapshot as uspstf

USPSTF_STATEMENTS = frozenset(
    f"https://{uspstf.PUBLISHER}/uspstf/recommendation/{name}" for name in (
        "hepatitis-b-virus-infection-in-pregnant-women-screening",
        "hepatitis-b-virus-infection-screening",
        "osteoporosis-screening",
    )
)
APPROVED_URLS = frozenset(cdc.DOCUMENTS) | USPSTF_STATEMENTS
MAX_REQUESTS = 3
CACHE_NAME = "practice-publisher-lookup"


def approved_sections(url: str) -> frozenset[str]:
    if url in USPSTF_STATEMENTS:
        return frozenset(uspstf.SECTIONS)
    return frozenset(" — ".join(parts) for parts in cdc.DOCUMENTS[url][2]) if url in cdc.DOCUMENTS else frozenset()


def document_path(root: Path, url: str) -> Path:
    if url not in APPROVED_URLS:
        raise ValueError("Publisher document is outside the approved catalogue.")
    return root / sha256(url.encode()).hexdigest()


def _download(url: str) -> str:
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
    return html.decode("utf-8")


class PublisherLookup:
    """Limit live reads to one attempt per approved URL and three attempts per batch."""

    def __init__(self, root: Path, *, download: Callable[[str], str] = _download) -> None:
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
            html = self.download(url)
            capture = cdc.capture_document if url in cdc.DOCUMENTS else uspstf.capture_document
            files = capture(url, html, date.today())
            destination.mkdir(mode=0o700, parents=True, exist_ok=True)
            manifest = destination / uspstf.PRACTICE_MANIFEST_FILENAME
            with hold(manifest, "capture approved practice publisher evidence"):
                if self.root.is_symlink() or destination.is_symlink() or manifest.is_symlink():
                    return False
                for entry, content in files:
                    uspstf._atomic_write(destination / entry["path"], content)
                if url in cdc.DOCUMENTS:
                    notice = cdc.attribution_notice((url,))
                else:
                    notice = ("Source: U.S. Preventive Services Task Force. AHRQ and HHS do not endorse this excerpt. "
                              f"For local noncommercial use. {url}\nCopyright notice: {uspstf.COPYRIGHT_NOTICE}\n").encode()
                uspstf._atomic_write(destination / "PUBLISHER-ATTRIBUTION.txt", notice)
                uspstf._atomic_write(manifest, (json.dumps([entry for entry, _ in files]) + "\n").encode())
        except (ArtifactBusy, OSError, ValueError, subprocess.SubprocessError):
            return False
        return True
