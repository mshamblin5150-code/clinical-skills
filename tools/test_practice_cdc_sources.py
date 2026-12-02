"""Exercise approved publisher materialization through default practice lookup."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import artifact_lock_test_support  # noqa: F401
import practice_cdc_sources
from practice_evidence import retrieve


TETANUS = "https://www.cdc.gov/tetanus/hcp/clinical-guidance/index.html"
STREP = "https://www.cdc.gov/group-a-strep/hcp/clinical-guidance/strep-throat.html"
HEPB = "https://www.cdc.gov/hepatitis-b/hcp/vaccine-administration/index.html"
NEGATIVE_RULE = "Record the marked example result in the group A strep negative RADT fixture."
LATER_SECTION = "Do not include this unrelated resource paragraph."


def page(title: str, body: str) -> str:
    return (f'<main><h1>{title}</h1><time class="cdc-page-title-bar__item--date" '
            f'datetime="2026-01-15 05:00:00"></time><div id="content">{body}</div></main>')


def pages() -> dict[str, str]:
    return {
        TETANUS: page("Clinical Guidance for Wound Management to Prevent Tetanus", """
            <h2>Wound assessment and care</h2><h3>Assessment</h3><p>Fixture wound classification.</p>
            <h2>Tetanus vaccination status evaluation</h2>
            <h3>Vaccination not recommended</h3><p>Fixture exception.</p>
            <h3>Vaccination recommended</h3><h4>For all wounds</h4><p>Fixture all wounds.</p>
            <h4>For clean and minor wounds</h4><p>Fixture clean.</p>
            <h4>For dirty or major wounds</h4><p>Fixture dirty.</p>
            <h2>TIG assessment</h2><h3>TIG prophylaxis indications</h3>
            <h4>For clean and minor wounds</h4><p>Fixture TIG clean.</p>
            <h4>For dirty or major wounds</h4><p>Fixture TIG dirty.</p>
            <h3>Care</h3><p>Fixture TIG care.</p>
        """),
        STREP: page("Clinical Guidance for Group A Streptococcal Pharyngitis", f"""
            <h2>Diagnosis</h2><h3>Differential diagnosis</h3>
            <h4>Clinical examination only with viral symptoms</h4><p>Fixture viral findings.</p>
            <div class="cdc-callout"><h3 class="cdc-callout__heading">No viral symptoms? Tests are needed</h3>
            <div class="cdc-callout__body"><div class="cdc-callout__content">Fixture testing.</div></div></div>
            <h3>Testing and diagnosis</h3><h4>Positive RADT or culture</h4><p>Fixture positive test.</p>
            <h4>Negative RADT</h4><p>{NEGATIVE_RULE}</p>
            <h2>Treatment</h2><p>Fixture treatment.</p>
            <h2>Resources</h2><p>{LATER_SECTION}</p>
        """),
        HEPB: page("Hepatitis B Vaccine Administration", """
            <h2>Who should be vaccinated</h2><p>Fixture hepatitis B vaccination.</p>
        """),
    }


class ApprovedCDCReferenceTests(unittest.TestCase):
    def test_approved_passage_is_available_via_default_retrieval(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            evidence = root / "practice-sources"
            evidence.mkdir()
            retained = {"url": "https://example.test/unrelated", "section": "Approved unrelated", "active": False}
            (evidence / "manifest.json").write_text(json.dumps([retained]), encoding="utf-8")
            practice_cdc_sources.materialize(evidence, pages().__getitem__)
            manifest = json.loads((evidence / "manifest.json").read_text(encoding="utf-8"))
            self.assertIn(retained, manifest)
            capture = next(row for row in manifest if row["section"].endswith("Negative RADT"))
            self.assertNotIn(LATER_SECTION, (evidence / capture["path"]).read_text(encoding="utf-8"))
            with patch("practice_evidence.output_root", return_value=root):
                found = retrieve("What is the CDC group A strep negative RADT marked example result?")

        self.assertEqual(found["status"], "primary_evidence")
        self.assertTrue(any(p["url"] == STREP and p["primary"] and p["version"] == "2026-01-15"
                            and p["section"].endswith("Negative RADT") and NEGATIVE_RULE in p["text"]
                            for p in found["passages"]))

    def test_source_layout_change_preserves_the_previous_manifest(self):
        with tempfile.TemporaryDirectory() as stage:
            evidence = Path(stage)
            original = pages()
            practice_cdc_sources.materialize(evidence, original.__getitem__)
            manifest = evidence / "manifest.json"
            saved = manifest.read_bytes()
            changed = {**original, STREP: original[STREP].replace("Negative RADT", "Unrecognized heading")}

            with self.assertRaisesRegex(ValueError, "CDC section unavailable"):
                practice_cdc_sources.materialize(evidence, changed.__getitem__)

            self.assertEqual(manifest.read_bytes(), saved)

    def test_symlinked_destination_does_not_write_into_its_target(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            target = root / "other"
            target.mkdir()
            alias = root / "practice-sources"
            try:
                alias.symlink_to(target, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"Directory symlinks are unavailable: {error}")

            with self.assertRaisesRegex(ValueError, "symbolic link"):
                practice_cdc_sources.materialize(alias, pages().__getitem__)

            self.assertEqual(list(target.iterdir()), [])

    def test_install_preserves_manifest_when_merged_bytes_exceed_reader_budget(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            manifest = root / "manifest.json"
            saved = json.dumps([{"notes": "x" * 999_000}]).encode()
            manifest.write_bytes(saved)

            with self.assertRaisesRegex(ValueError, "permitted capacity"):
                practice_cdc_sources.materialize(root, pages().__getitem__)

            self.assertEqual(manifest.read_bytes(), saved)
