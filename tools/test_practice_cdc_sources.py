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
TB = "https://www.cdc.gov/tb-healthcare-settings/hcp/screening-testing/baseline-testing.html"
ADULT = "https://www.cdc.gov/vaccines/hcp/imz-schedules/adult-notes.html"
SHINGLES = "https://www.cdc.gov/shingles/hcp/vaccine-considerations/index.html"
HCV = "https://www.cdc.gov/hepatitis-c/hcp/diagnosis-testing/index.html"
STROKE = "https://www.cdc.gov/stroke/signs-symptoms/index.html"
LYME = "https://www.cdc.gov/lyme/hcp/diagnosis-testing/index.html"
COVID = "https://www.cdc.gov/covid/hcp/clinical-care/outpatient-treatment.html"
FLU = "https://www.cdc.gov/flu/hcp/antivirals/summary-clinicians.html"
CHLAMYDIA = "https://www.cdc.gov/std/treatment-guidelines/chlamydia.htm"
MEASLES = "https://www.cdc.gov/measles/hcp/clinical-overview/index.html"
OUTPATIENT = "https://www.cdc.gov/antibiotic-use/hcp/clinical-care/adult-outpatient.html"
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
        TB: page("Baseline Tuberculosis Screening and Testing for Health Care Personnel", """
            <h2>TB Screening and Testing for Health Care Personnel</h2><p>Fixture intake baseline.</p>
            <h2>Health Care Personnel Baseline Individual TB Risk Assessment</h2><p>Fixture risk assessment.</p>
            <h2>Baseline TB Blood Test for Health Care Personnel</h2>
            <p>TB blood testing is the preferred test after BCG in this fixture.</p>
            <h2>Screening Health Care Personnel with a Prior Positive TB Test Result</h2><p>Fixture prior positive.</p>
        """),
        ADULT: page("Adult Immunization Schedule Notes", f"""
            <h2>Notes</h2>
            <h3>Tetanus, diphtheria, and pertussis (Tdap) vaccination</h3>
            <h2 class="accordion-header"><button>Routine vaccination</button></h2>
            <ul><li>Fixture Tdap routine booster with a prior Tdap from the eligible age.</li></ul>
            <h2 class="accordion-header"><button>Special situations</button></h2>
            <ul><li>Fixture Tdap pregnancy and wound sections.</li></ul>
            <h3>Varicella vaccination</h3>
            <h2 class="accordion-header"><button>Special situations</button></h2>
            <ul><li>Fixture varicella pregnancy.</li></ul>
            <h3>Unrelated vaccination</h3>
            <h2 class="accordion-header"><button>Routine vaccination</button></h2>
            <p>{LATER_SECTION}</p>
        """),
        SHINGLES: page("Shingles Vaccine Recommendations", """
            <h2>Routine recommendations</h2>
            <h3>People 50 years old and older</h3><p>Fixture standard age.</p>
            <h3>If more than 6 months elapsed since first dose&lrm;</h3>
            <div class="dfe-callout__body"><div class="callout-desc">Fixture delayed shingles dose.</div></div>
            <h3>Immunocompromised adults 19 years and older</h3><p>Fixture other age and risk.</p>
        """),
        HCV: page("Clinical Screening and Diagnosis for Hepatitis C", """
            <h2>Who to test and screen</h2>
            <h3>Universal screening</h3><p>Fixture one-time universal screening.</p>
            <h3>Routine periodic testing</h3><p>Fixture ongoing risk periodic screening.</p>
            <h2>Recommended tests</h2><p>Fixture HCV antibody followed by HCV RNA.</p>
            <h3>HCV antibody tests</h3><h4>Nonreactive/negative HCV antibody results</h4>
            <p>Fixture with negative antibody and recent exposure.</p>
            <h4>Reactive/positive HCV antibody results</h4><p>Fixture reactive antibody followed by RNA.</p>
            <h3>NAT testing for HCV RNA detection</h3><h4>Negative HCV RNA results</h4>
            <p>Fixture negative HCV RNA.</p>
            <h4>Positive HCV RNA results</h4><p>Fixture positive HCV RNA.</p>
        """),
        STROKE: page("Signs and Symptoms of Stroke", """
            <h2>Signs and symptoms</h2><h3>What are the signs of stroke in men and women?</h3>
            <p>Fixture warning signs.</p>
            <h2>When to seek emergency help</h2><h3>B.E. F.A.S.T to identify stroke</h3>
            <p>Fixture emergency action.</p>
            <h3>What should I do to treat a transient ischemic attack ("mini-stroke")?</h3>
            <p>Fixture transient symptom emergency action.</p>
        """),
        LYME: page("Clinical Testing and Diagnosis for Lyme Disease", """
            <h2>Considerations</h2><p>Fixture clinical evaluation.</p>
            <h2>Recommended tests</h2><p>Fixture two-step serology.</p>
        """),
        COVID: page("COVID-19 Treatment Clinical Care for Outpatients", """
            <h2>Who qualifies for treatment</h2><p>Fixture treatment eligibility.</p>
            <h3>Risk Factor</h3><p>Fixture risk factors.</p>
            <h2>Treatment options for COVID-19</h2>
            <h3>Oral ritonavir-boosted nirmatrelvir (Paxlovid)</h3><p>Fixture oral treatment timing.</p>
            <h3>Intravenous remdesivir (Veklury)</h3><p>Fixture intravenous treatment timing.</p>
        """),
        FLU: page("Influenza Antiviral Medications: Summary for Clinicians", """
            <h2>Priority Groups for Antiviral Treatment of Influenza</h2><p>Fixture priority groups.</p>
            <h3>Antiviral Drug Options</h3><p>Fixture medication options.</p>
            <h2>Treatment Considerations for Patients Hospitalized with Suspected or Confirmed Influenza</h2>
            <p>Fixture hospital treatment.</p>
        """),
        CHLAMYDIA: """<main><div class="syndicate"><h1 id="content">Chlamydial Infections</h1>
            <h2>Chlamydial Infection Among Adolescents and Adults</h2>
            <h3>Other Management Considerations</h3><p>Fixture chlamydia counseling.</p>
            <h3>Follow-Up</h3><p>Fixture clinical follow-up and retesting.</p>
            <h3>Special Considerations</h3><h4>Pregnancy</h4><p>Fixture pregnancy follow-up.</p>
            <div class="card"><div class="card-header">Fixture Pregnancy Schedule</div>
            <div class="card-body"><p>Fixture special timing.</p></div></div>
            <h4>HIV Infection</h4><p>Fixture other population.</p>
            </div></main><span id="last-reviewed-date">July 22, 2021</span>""",
        MEASLES: page("Clinical Overview of Measles", """
            <h2>Key points</h2><p>Fixture reporting.</p>
            <h2>Clinical features</h2><p>Fixture recognition.</p>
            <h2>Patient management</h2><h3>Isolation</h3><p>Fixture protective isolation.</p>
            <h3>Antibiotics</h3><p>Fixture treatment scope.</p>
            <h2>Cause</h2><p>Unselected laboratory context.</p>
        """),
        OUTPATIENT: page("Outpatient Clinical Care for Adults", """
            <h2>Adult outpatient treatment recommendations</h2>
            <table><caption>Adult Treatment Recommendations</caption>
            <tr><th>Condition</th><th>Epidemiology</th><th>Diagnosis</th><th>Management</th></tr>
            <tr><td>Acute rhinosinusitis<span>1</span></td><td>Fixture epidemiology.</td>
            <td><p>Fixture rhinosinusitis criteria.</p></td><td><ul><li>Fixture rhinosinusitis management.</li></ul></td></tr>
            <tr><td>Acute uncomplicated bronchitis<span>2</span></td><td>Fixture epidemiology.</td>
            <td><p>Fixture bronchitis criteria.</p></td><td><p>Fixture bronchitis management.</p></td></tr></table>
        """),
    }


class ApprovedCDCReferenceTests(unittest.TestCase):
    def test_broad_gap_materialization_keeps_table_conditions_and_legacy_sections_separate(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            captures = practice_cdc_sources.materialize(root, pages().__getitem__)
            table = next(row for row in captures if row["url"] == OUTPATIENT
                         and row["section"].endswith("Acute rhinosinusitis — Diagnosis"))
            self.assertEqual((root / table["path"]).read_text(encoding="utf-8"), f'{table["section"]}\nFixture rhinosinusitis criteria.\n')
            pregnancy = next(row for row in captures if row["url"] == CHLAMYDIA and row["section"].endswith("Pregnancy"))
            body = (root / pregnancy["path"]).read_text(encoding="utf-8")
            self.assertEqual(pregnancy["version"], "2021-07-22")
            self.assertIn("Fixture Pregnancy Schedule\nFixture special timing.", body)
            self.assertNotIn("Fixture other population.", body)
            self.assertEqual({row["section"] for row in captures if row["url"] == MEASLES},
                             {"Key points", "Clinical features", "Patient management — Isolation", "Patient management — Antibiotics"})

    def test_adult_outpatient_column_reordering_preserves_previous_manifest(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            original = pages()
            practice_cdc_sources.materialize(root, original.__getitem__)
            manifest = root / "manifest.json"
            saved = manifest.read_bytes()
            changed = {**original, OUTPATIENT: original[OUTPATIENT].replace(
                "<th>Diagnosis</th><th>Management</th>", "<th>Management</th><th>Diagnosis</th>"
            )}
            with self.assertRaisesRegex(ValueError, "table columns could not be verified"):
                practice_cdc_sources.materialize(root, changed.__getitem__)
            self.assertEqual(manifest.read_bytes(), saved)

    def test_cdc_hepatitis_c_install_retains_the_distinct_reactive_antibody_recommendation(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            captures = practice_cdc_sources.materialize(root, pages().__getitem__)
            antibody = next(
                p for p in captures if p["url"] == HCV and p["section"].endswith("Reactive/positive HCV antibody results")
            )
            captured = (root / antibody["path"]).read_text(encoding="utf-8")

        self.assertIn("Fixture reactive antibody followed by RNA.", captured)
        self.assertNotIn("Fixture positive HCV RNA.", captured)

    def test_delayed_shingles_dose_in_callout_has_its_own_publisher_section(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            captures = practice_cdc_sources.materialize(root, pages().__getitem__)
            late = next(p for p in captures if p["url"] == SHINGLES and p["section"].endswith("since first dose"))
            captured = (root / late["path"]).read_text(encoding="utf-8")

        self.assertIn("Fixture delayed shingles dose.", captured)
        self.assertNotIn("Fixture other age and risk.", captured)

    def test_schedule_keeps_identically_named_accordion_sections_separate(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            captures = practice_cdc_sources.materialize(root, pages().__getitem__)
            routine = next(p for p in captures if p["url"] == ADULT and p["section"].endswith("Routine vaccination"))
            captured = (root / routine["path"]).read_text(encoding="utf-8")

        self.assertIn("Fixture Tdap routine booster", captured)
        self.assertNotIn("Fixture Tdap pregnancy", captured)
        self.assertNotIn(LATER_SECTION, captured)

    def test_bcg_lookup_has_occupational_publisher_provenance(self):
        with tempfile.TemporaryDirectory() as stage:
            root = Path(stage)
            practice_cdc_sources.materialize(root / "practice-sources", pages().__getitem__)
            with patch("practice_evidence.output_root", return_value=root):
                found = retrieve("Which CDC occupational TB blood test is preferred after BCG?")

        self.assertTrue(any(p["url"] == TB and p["primary"]
                            and p["section"] == "Baseline TB Blood Test for Health Care Personnel"
                            and "preferred test after BCG in this fixture" in p["text"]
                            for p in found["passages"]))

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
