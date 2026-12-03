"""Regression checks for verified GINA routing and publisher identity."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import artifact_lock_test_support  # noqa: F401
import guidelines_catalog
import practice_evidence as evidence
import practice_gina_source as gina
from practice_publisher_lookup import PublisherLookup


class GinaRoutingTests(unittest.TestCase):
    def test_publisher_pdf_pin_matches_the_independently_audited_repo_document(self):
        source = evidence.REPO_ROOT / "reference/guidelines-catalog-audit.md"
        docs, _, _, problems = guidelines_catalog.parse_audit(source.read_text(encoding="utf-8"))
        self.assertFalse(problems)
        filename = gina.URL.rsplit("/", 1)[-1]
        self.assertEqual([d.sha256 for d in docs if d.society == "GINA" and d.filename == filename], [gina.PDF_SHA256])

    def test_paraphrased_spirometry_question_routes_to_exact_pdf_and_fails_closed(self):
        question = "After bronchodilator spirometry, does a change in adult FEV1 meet the reversibility criterion?"
        with TemporaryDirectory() as folder:
            requests = []

            def wrong_document(url):
                requests.append(url)
                return b"%PDF-wrong-edition"

            root = Path(folder)
            with (
                patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(root / "missing.sqlite")}),
                patch.object(evidence, "output_root", return_value=root),
            ):
                packet = evidence.retrieve(question, publisher_lookup=PublisherLookup(root / "cache", download=wrong_document))
            self.assertEqual(requests, ["https://ginasthma.org/wp-content/uploads/2026/07/GINA-Summary-Guide-2026-WEB-WMS.pdf"])
            self.assertFalse(any(p["primary"] for p in packet["passages"]))
            self.assertIn("approved_publisher_lookup_unavailable", packet["issues"])

    def test_captured_passage_is_replayed_offline_and_keeps_both_populations(self):
        pdf = b"synthetic publisher PDF"
        page = (
            "TABLE 1. Fixture scope for adults and children 1. A history of variable symptoms. "
            "Positive bronchodilator responsiveness test. "
            "Adults: use fixture adult criteria. Children: use fixture child criteria. "
            "• Excessive average daily variability. Other rule."
        )
        with TemporaryDirectory() as folder:
            root = Path(folder)
            calls = []

            def download(url):
                calls.append(url)
                return pdf

            with (
                patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(root / "missing.sqlite")}),
                patch.object(evidence, "output_root", return_value=root),
                patch.object(gina, "PDF_SHA256", sha256(pdf).hexdigest()),
                patch.object(gina, "_diagnostic_page", return_value=page),
            ):
                first = evidence.retrieve("Under GINA, how is bronchodilator responsiveness assessed on spirometry?",
                                          publisher_lookup=PublisherLookup(root / "practice-publisher-lookup", download=download))
                replay = evidence.retrieve("Does the FEV1 change on spirometry meet the bronchodilator responsiveness criterion?")
                unrelated = evidence.retrieve("Under CDC guidance, what is the first test for hepatitis C?")
            self.assertEqual(calls, [gina.URL])
            for packet in (first, replay):
                primary, = [p for p in packet["passages"] if p["primary"]]
                self.assertEqual((primary["url"], primary["section"]), (gina.URL, gina.SECTION))
                self.assertIn("Children: use fixture child criteria", primary["text"])
                self.assertNotIn("Other rule", primary["text"])
            self.assertFalse(any(p["url"] == gina.URL for p in unrelated["passages"]))
