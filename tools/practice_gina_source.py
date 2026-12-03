"""Capture one bounded diagnostic table row from the audited GINA summary guide."""

from __future__ import annotations

from datetime import date
from hashlib import sha256
import subprocess
import sys

import pdf_engine
from practice_evidence_snapshot import SnapshotEntry

URL = "https://ginasthma.org/wp-content/uploads/2026/07/GINA-Summary-Guide-2026-WEB-WMS.pdf"
PDF_SHA256 = "b728ba31de6693823b85754b664d09f24f0c3845ca0f2934b547ad4f9891a422"
TITLE = "GINA Summary Guide for Asthma Management and Prevention"
SECTION = "Page 8, Table 1 — Positive bronchodilator responsiveness test"


def _diagnostic_page(pdf: bytes) -> str:
    try:
        engine = pdf_engine.acquire()
    except pdf_engine.EngineUnavailable:
        if sys.platform != "darwin":
            raise
        # The standard Mac OpenCode interpreter has PDFKit but no Python PDF engine.
        script = (
            'ObjC.import("PDFKit");'
            'const bytes = $.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;'
            'ObjC.unwrap($.PDFDocument.alloc.initWithData(bytes).pageAtIndex(7).string)'
        )
        result = subprocess.run(
            ["/usr/bin/osascript", "-l", "JavaScript", "-e", script],
            input=pdf, capture_output=True, check=True, timeout=10,
        )
        return result.stdout.decode("utf-8")

    with engine.open(stream=pdf, filetype="pdf") as doc:
        return doc[7].get_text()


def capture_document(pdf: bytes, observed: date) -> list[tuple[SnapshotEntry, bytes]]:
    if sha256(pdf).hexdigest() != PDF_SHA256:
        raise ValueError("GINA PDF differs from the audited edition.")
    page = " ".join(_diagnostic_page(pdf).split())
    _, heading_found, after_heading = page.partition("TABLE 1. ")
    heading, heading_end, _ = after_heading.partition(" 1. A history")
    if not heading_found or not heading_end or len(heading) > 180:
        raise ValueError("Could not verify the scope of GINA Table 1.")
    start = "Positive bronchodilator responsiveness test"
    stop = "Excessive average daily variability"
    _, found, remainder = page.partition(start)
    row, end, _ = remainder.partition(stop)
    if not found or not end or len(row) > 800 or "Adults:" not in row or "Children:" not in row:
        raise ValueError("Could not identify the complete GINA table row.")
    row = row.rstrip(" •").replace(" Adults:", "\nAdults:").replace(" Children:", "\nChildren:")
    excerpt = f"{TITLE} — Table 1. {heading}\n{start}{row}\n".encode()
    digest = sha256(excerpt).hexdigest()
    entry: SnapshotEntry = {
        "path": f"gina-{digest}.txt", "title": TITLE, "section": SECTION, "url": URL,
        "primary": True, "topic": "asthma diagnosis spirometry reversibility bronchodilator response FEV1 FVC",
        "version": "2026", "active": True, "observed": observed.isoformat(), "sha256": digest,
    }
    return [(entry, excerpt)]
