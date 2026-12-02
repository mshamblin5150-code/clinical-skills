"""Exercise the approved lookup through ordinary source retrieval."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from hashlib import sha256
import json
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import artifact_lock_test_support  # noqa: F401
import blind_practice
from practice_cdc_sources import ADULT, MEASLES, SHINGLES, TB
from practice_evidence import retrieve
from practice_publisher_lookup import PublisherLookup, document_path
from test_practice_cdc_sources import pages


class ApprovedPublisherLookupTests(unittest.TestCase):
    def test_cold_approved_source_is_read_despite_unrelated_same_issuer_primary(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            private = root / "practice-sources"
            private.mkdir()
            unrelated = b"Synthetic section mentioning measles clinical precautions for a different decision."
            (private / "alternative.txt").write_bytes(unrelated)
            (private / "manifest.json").write_text(json.dumps([{
                "path": "alternative.txt", "title": "Alternate CDC source",
                "section": "Alternate context", "url": "https://www.cdc.gov/alternate-practice-fixture.html",
                "topic": "measles clinical precautions", "version": "1", "active": True, "primary": True,
                "observed": date.today().isoformat(), "sha256": sha256(unrelated).hexdigest(),
            }]))
            calls = []

            def download(url):
                calls.append(url)
                return pages()[url]

            lookup = PublisherLookup(root / "practice-publisher-lookup", download=download)
            question = "According to CDC, what protective isolation does its measles clinical overview describe?"
            with patch("practice_evidence.output_root", return_value=root):
                before = retrieve(question)
                acquired = retrieve(question, publisher_lookup=lookup)
                replay = retrieve(question)
                isolated = retrieve(question, private, publisher_lookup=lookup)

            self.assertTrue(any(p["primary"] for p in before["passages"]))
            self.assertFalse(any(p["url"] == MEASLES for p in before["passages"]))
            self.assertIn(MEASLES, {p["url"] for p in acquired["passages"] if p["primary"]})
            self.assertEqual(replay, acquired)
            self.assertEqual(calls, [MEASLES])
            self.assertFalse(any(p["url"] == MEASLES for p in isolated["passages"]))
            notice = (document_path(lookup.root, MEASLES) / "PUBLISHER-ATTRIBUTION.txt").read_text()
            self.assertIn("available at no charge", notice)
            self.assertIn(MEASLES, notice)

    def test_approved_uspstf_statement_requires_final_summary_and_is_offline_replayable(self):
        url = "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/osteoporosis-screening"
        html = """<article class="ahrquspstf full"><h4>Final Recommendation Statement</h4>
            <h1>Osteoporosis to Prevent Fractures: Screening</h1><h4 class="pubdate">January 15, 2026</h4>
            <h3>Recommendation Summary</h3><p>Fixture osteoporosis screening mentions the violet specimen.</p>
            <h3>Unapproved background</h3><p>Keep this unrelated section out of the local cache.</p></article>"""
        calls = []

        def download(requested):
            calls.append(requested)
            return html

        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            lookup = PublisherLookup(root / "practice-publisher-lookup", download=download)
            question = "What does USPSTF recommend about osteoporosis screening in the fixture?"
            with patch("practice_evidence.output_root", return_value=root), patch(
                "practice_evidence_snapshot.snapshot_root", return_value=root / "absent-snapshot",
            ):
                packet = retrieve(question, publisher_lookup=lookup)
                self.assertEqual(retrieve(question), packet)
                manifest = document_path(lookup.root, url) / "manifest.json"
                obsolete = json.loads(manifest.read_text())
                for row in obsolete:
                    row["title"] = "Unrelated cached statement"
                manifest.write_text(json.dumps(obsolete))
                self.assertFalse(any(p["primary"] for p in retrieve(question)["passages"]))
        self.assertEqual(calls, [url])
        primary, = [p for p in packet["passages"] if p["primary"]]
        self.assertEqual((primary["section"], primary["version"]), ("Recommendation Summary", "January 15, 2026"))
        self.assertNotIn("unrelated section", primary["text"])

    def test_unrelated_successful_uspstf_response_is_not_published_under_an_approved_url(self):
        url = "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/osteoporosis-screening"
        html = """<article class="ahrquspstf full"><h4>Final Recommendation Statement</h4>
            <h1>Unrelated Final Statement for the Fixture</h1><h4 class="pubdate">January 15, 2026</h4>
            <h3>Recommendation Summary</h3><p>Fixture unrelated guidance has enough text to be parsed as a summary.</p></article>"""
        with tempfile.TemporaryDirectory() as stage:
            lookup = PublisherLookup(Path(stage) / "cache", download=lambda _url: html)
            self.assertFalse(lookup.acquire(url))
            self.assertFalse(document_path(lookup.root, url).exists())

    def test_only_approved_exact_urls_are_attempted_once_with_a_batch_limit(self):
        calls = []

        def download(url):
            calls.append(url)
            return pages()[url]

        with tempfile.TemporaryDirectory() as stage:
            lookup = PublisherLookup(Path(stage) / "cache", download=download)
            self.assertIsNone(lookup.acquire(MEASLES + "?question=private"))
            self.assertIsNone(lookup.acquire("https://www.nice.org.uk/guidance/ng81/chapter/recommendations"))
            self.assertTrue(lookup.acquire(MEASLES))
            self.assertIsNone(lookup.acquire(MEASLES))
            self.assertTrue(lookup.acquire(TB))
            self.assertTrue(lookup.acquire(ADULT))
            self.assertIsNone(lookup.acquire(SHINGLES))
        self.assertEqual(calls, [MEASLES, TB, ADULT])

    def test_default_command_records_acquired_evidence_in_the_readback_without_model_or_network(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            calls = []

            def download(url):
                calls.append(url)
                return pages()[url]

            def solve(_item, evidence, **_options):
                citation = next(p for p in evidence["passages"] if p["url"] == MEASLES)
                return {"status": "answered", "answer": "Isolate", "citations": [citation["id"]]}

            lookup = PublisherLookup(root / "practice-publisher-lookup", download=download)
            batch = root / "questions.json"
            batch.write_text(json.dumps([{
                "id": "s1", "question": "According to CDC, what protective isolation does its measles clinical overview describe?",
                "choices": [],
            }]))
            ledger = root / "attempt.sqlite"
            output = StringIO()
            with (
                patch("practice_evidence.output_root", return_value=root),
                patch("practice_publisher_lookup.PublisherLookup", return_value=lookup),
                patch("practice_solver.solve", side_effect=solve),
                patch("blind_practice.runtime_identity", return_value={}),
                redirect_stdout(output), redirect_stderr(StringIO()),
            ):
                self.assertEqual(blind_practice.main(["run", "--input", str(batch), "--db", str(ledger)]), 0)
            saved = json.loads(output.getvalue())
            self.assertEqual(saved, blind_practice.report(ledger))
            self.assertEqual(saved["items"][0]["status"], "answered")
            self.assertIn(MEASLES, {source["url"] for source in saved["items"][0]["publisher_evidence"]})
            visible = blind_practice.render_summary(saved)
            self.assertIn("Source: CDC.", visible)
            self.assertIn("available at no charge", visible)
            self.assertEqual(visible.count("Source: CDC."), 1)
            saved["items"][0].pop("publisher_notice")
            self.assertNotIn("Source: CDC.", blind_practice.render_summary(saved))
            self.assertEqual(calls, [MEASLES])
