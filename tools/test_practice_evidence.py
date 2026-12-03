"""Exercise practice evidence retrieval with a disposable source corpus."""

from __future__ import annotations

import json
from datetime import date
from hashlib import sha256
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import practice_evidence

import guidelines_index
from guidelines_manifest_test_support import trusted_extraction_producer
from practice_age_rows import GRADE_HEADER
from practice_evidence import MAX_PASSAGE_CHARS, retrieve
from practice_evidence_snapshot import AB_INDEX, PUBLISHER, materialize


def record(path: str, **overrides: str | bool) -> dict[str, str | bool]:
    return {
        "path": path,
        "title": "Synthetic amber lung guidance",
        "section": "Initial pathway",
        "url": "https://example.org/amber-lung/initial",
        "primary": True,
        "topic": "amber lung",
        "version": "2030",
        "active": True,
        **overrides,
    }


class PracticeEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.corpus = self.root / "corpus"
        self.corpus.mkdir()
        snapshot = patch("practice_evidence_snapshot.snapshot_root", return_value=self.root / "snapshot")
        snapshot.start()
        self.addCleanup(snapshot.stop)
        output = patch("practice_evidence.output_root", return_value=self.root / "output")
        output.start()
        self.addCleanup(output.stop)

    def write_manifest(self, *rows: dict[str, str | bool]) -> None:
        (self.corpus / "manifest.json").write_text(json.dumps(rows), encoding="utf-8")

    def test_portable_reader_compares_resolved_root_and_file(self):
        from practice_evidence import _read

        alias = self.corpus / "nested"
        alias.mkdir()
        (self.corpus / "rule.txt").write_bytes(b"Authorized rule")
        with patch("os.supports_dir_fd", set()):
            self.assertEqual(_read(alias / "..", "rule.txt"), "Authorized rule")

    def test_followup_reads_one_document_edition_and_refuses_changed_bytes(self):
        overview = "Amber specimen clearance guide: amber specimen clearance describes the administrative path."
        gate = "For amber specimen clearance, the inspector must approve the release certificate first."
        path = self.corpus / "guide.txt"
        path.write_text(f"{overview}\n\n{gate}")
        competing = "Amber specimen clearance: bypass the authority.\n\nAmber specimen clearance: skip the certificate."
        (self.corpus / "other.txt").write_text(competing)
        (self.corpus / "other-query.txt").write_text(competing)
        (self.corpus / "other-port.txt").write_text(competing)
        original = record("guide.txt", topic="amber specimen clearance", url="https://example.org/guide?id=1")
        self.write_manifest(
            original,
            {**original, "path": "other.txt", "version": "2025"},
            {**original, "path": "other-query.txt", "url": "https://example.org/guide?id=2"},
            {**original, "path": "other-port.txt", "url": "https://example.org:8443/guide?id=1"},
        )
        question = "Which rule governs amber specimen clearance?"
        packet = retrieve(question, self.corpus)
        anchor = next(p for p in packet["passages"] if p["source_path"] == "guide.txt")
        self.assertEqual(anchor["text"], overview)
        result = practice_evidence.lookup_again(question, packet, self.corpus, anchor["id"])
        self.assertEqual([p["text"] for p in result], [gate])
        path.write_text(f"{overview}\n\n{gate} Changed independently.")
        self.assertEqual(practice_evidence.lookup_again(question, packet, self.corpus, anchor["id"]), [])

    def test_failed_governing_read_is_not_replaced_by_an_incidental_match(self):
        (self.corpus / "other.md").write_text("A negative test is reviewed on Monday.", encoding="utf-8")
        self.write_manifest(record("missing.md", topic="amber antigen confirmation"),
                            record("other.md", topic="weekly audit"))
        r = retrieve("What confirms a negative amber antigen test?", self.corpus)
        self.assertEqual(r["status"], "access_failure")
        self.assertIn("governing_source_unavailable", r["issues"])
        self.assertFalse(r["passages"])

    def test_returns_relevant_active_excerpt_with_its_source(self) -> None:
        (self.corpus / "current.txt").write_text(
            "Introduction for the registry.\n\nAmber lung workup starts with the labeled specimen.\n"
            "\nThe supply order belongs in the warehouse.", encoding="utf-8",
        )
        (self.corpus / "old.txt").write_text("Amber lung workup starts with a superseded specimen.", encoding="utf-8")
        self.write_manifest(record("old.txt", active=False, version="2020"), record("current.txt"))

        result = retrieve("Which specimen starts an amber lung workup?", self.corpus)

        self.assertEqual(result["status"], "primary_evidence")
        passage, = result["passages"]
        self.assertEqual(passage["text"], "Amber lung workup starts with the labeled specimen.")
        self.assertEqual(passage["source_path"], "current.txt")
        self.assertEqual(passage["section"], "Initial pathway")
        self.assertEqual(passage["version"], "2030")
        self.assertEqual(passage["url"], "https://example.org/amber-lung/initial")
        self.assertIs(passage["primary"], True)

    def test_clearance_query_keeps_the_complete_purpose_and_timing_sentence(self):
        background = "Background instructions are maintained at the regional office. " * 10
        rule = ("For occupied schools, use the amber specimen to document eradication of mildew "
                "approximately four weeks after cleaning is completed.")
        surveillance = "Inspect all cleaned buildings quarterly to detect recurrence."
        (self.corpus / "mildew.txt").write_text(f"{background}{rule} {surveillance}", encoding="utf-8")
        self.write_manifest(record("mildew.txt", title="Mildew guidance", topic="mildew cleaning"))

        result = retrieve("An occupied school completes cleaning for mildew. What should be scheduled to document eradication?",
                          self.corpus)

        passage, = result["passages"]
        self.assertIn(rule, passage["text"])
        self.assertLessEqual(len(passage["text"]), MAX_PASSAGE_CHARS)

    def test_absent_index_leaves_catalog_and_coverage_locators(self) -> None:
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(self.root / "absent.sqlite")}):
            result = retrieve("Who should receive osteoporosis screening for fracture prevention?")

        self.assertEqual(result["status"], "locator_only")
        self.assertIn("index_unavailable", result["issues"])
        self.assertTrue(any(
            passage["source_path"] == "reference/thresholds/osteoporosis-screening-and-fracture-prevention.md"
            for passage in result["passages"]
        ))
        self.assertTrue(all(not passage["primary"] for passage in result["passages"]))

    def test_default_lookup_keeps_distinct_heading_and_passage_when_common_words_dominate(self) -> None:
        local = self.root / "output" / "practice-sources"
        local.mkdir(parents=True)
        schedule = "https://www.cdc.gov/schedules"
        observed = date.today().isoformat()
        primary_text = "The metropen dose is given once per phase."
        (local / "schedule.txt").write_text(primary_text, encoding="utf-8")
        (local / "manifest.json").write_text(json.dumps([record(
            "schedule.txt", title="Schedule notes", section="Metropen special situations", topic="schedule",
            url=schedule, observed=observed, sha256=sha256(primary_text.encode()).hexdigest(),
        )]), encoding="utf-8")
        snapshot = self.root / "snapshot"
        snapshot.mkdir()
        rows = []
        for number in range(6):
            path = f"screening-{number}.txt"
            prose = (
                "The worker reports an earlier dose in the preceding phase while the current record "
                "suggests conflicting doses in the active phase. Standard monitoring confirms schedule "
                "dose and phase across each record. Incidental terminology: metropen."
            )
            (snapshot / path).write_text(prose, encoding="utf-8")
            rows.append(record(path, title=f"Phase monitoring {number}", section="Monitoring",
                               topic="worker dose phase record", url=f"https://www.fda.gov/guidance/{number}",
                               observed=observed, sha256=sha256(prose.encode()).hexdigest()))
        (snapshot / "manifest.json").write_text(json.dumps(rows), encoding="utf-8")
        question = ("The worker reports an earlier dose in the preceding phase. The current record has conflicting "
                    "dates for the active phase. What conclusion is supported for the metropen dose today?")

        packet = retrieve(question)
        requested_elsewhere = retrieve(question.replace("What conclusion", "According to FDA, what conclusion"))

        self.assertEqual(len(packet["passages"]), 4)
        self.assertTrue(any(p["url"] == schedule and p["text"] == primary_text for p in packet["passages"]))
        self.assertTrue(all(p["url"] != schedule for p in requested_elsewhere["passages"]))

    def test_external_locator_is_separate_from_passages_and_custom_corpus(self) -> None:
        reference = self.root / "reference"
        reference.mkdir()
        (reference / "blind-practice-locators.json").write_text(json.dumps([{
            "id": "amber-guide", "title": "Official amber specimen guidance", "section": "Intake recommendations",
            "url": "https://example.org/amber", "terms": ["amber specimen"],
            "access": "Open the guidance and find Intake recommendations.",
        }]))
        self.write_manifest()
        with patch("practice_evidence.REPO_ROOT", self.root):
            default = retrieve("What governs amber specimen intake?")
            custom = retrieve("What governs amber specimen intake?", self.corpus)
        self.assertEqual(default["passages"], [])
        self.assertEqual(default["locators"], [{"id": "amber-guide", "title": "Official amber specimen guidance",
            "section": "Intake recommendations", "url": "https://example.org/amber",
            "access": "Open the guidance and find Intake recommendations."}])
        self.assertNotIn("locators", custom)

    def test_default_private_primary_requires_current_exact_bytes(self) -> None:
        source_dir = self.root / "output" / "practice-sources"
        source_dir.mkdir(parents=True)
        text = "The amber specimen uses the violet tray during intake."
        passage = source_dir / "specimen.txt"
        passage.write_text(text)
        row = record("specimen.txt", topic="amber specimen intake", observed=date.today().isoformat(),
                     sha256=sha256(text.encode()).hexdigest())
        manifest = source_dir / "manifest.json"
        manifest.write_text(json.dumps([row]))
        self.write_manifest()
        question = "Which violet tray is used for amber specimen intake?"
        with patch("practice_evidence.output_root", return_value=source_dir.parent), patch("practice_evidence.REPO_ROOT", self.root):
            verified = retrieve(question)
            explicit = retrieve(question, self.corpus)
            passage.write_text(f"{text} Changed.")
            changed = retrieve(question)
            passage.write_text(text)
            manifest.write_text(json.dumps([{**row, "observed": "2000-01-01"}]))
            stale = retrieve(question)
        self.assertEqual(verified["status"], "primary_evidence")
        self.assertEqual(verified["passages"][0]["text"], text)
        self.assertEqual(verified["passages"][0]["freshness"], "authorized_local_observed")
        self.assertEqual(verified["passages"][0]["edition_observed"], row["observed"])
        self.assertEqual(explicit["passages"], [])
        for rejected in (changed, stale):
            self.assertEqual(rejected["passages"], [])
            self.assertIn("local_source_unverified", rejected["issues"])

    def test_named_authority_refuses_other_publishers_without_hiding_topical_cross_authority_sources(self) -> None:
        reference = self.root / "reference"
        reference.mkdir()
        (reference / "blind-practice-locators.json").write_text(json.dumps([{
            "id": "amber-guide", "title": "Standards Board guide", "section": "Intake recommendations",
            "url": "https://board.example.org/amber", "terms": ["amber specimen", "violet sample"],
            "access": "Open the publisher's Intake recommendations.", "authorities": ["Standards Board"],
        }]))
        private = self.root / "output" / "practice-sources"
        private.mkdir(parents=True)
        text = "Use the violet tray during the intake of a violet sample."
        (private / "specimen.txt").write_text(text)
        prior = record("specimen.txt", url="https://other.example.org/specimen", topic="violet sample intake",
                       observed=date.today().isoformat(), sha256=sha256(text.encode()).hexdigest())
        manifest = private / "manifest.json"
        manifest.write_text(json.dumps([prior]))
        with patch("practice_evidence.REPO_ROOT", self.root):
            named = retrieve("What does the Standards Board advise for amber specimen intake?")
            open_scope = retrieve("What does the guidance advise for amber specimen intake?")
            manifest.write_text(json.dumps([{**prior, "url": "https://board.example.org/amber#intake"}]))
            authoritative = retrieve("What does the Standards Board advise for amber specimen intake?")
        self.assertEqual(named["passages"], [])
        self.assertEqual(named["locators"][0]["url"], "https://board.example.org/amber")
        self.assertEqual(open_scope["passages"][0]["text"], text)
        self.assertEqual(authoritative["passages"][0]["text"], text)

    def test_named_authority_applies_without_topic_and_respects_historical_mentions(self):
        reference = self.root / "reference"
        reference.mkdir()
        names = [("standards", "Standards Board"), ("operations", "Operations Office")]
        (reference / "blind-practice-locators.json").write_text(json.dumps([
            {"id": host, "title": name, "section": "Example", "url": f"https://{host}.example.org/other",
             "terms": ["unrelated fixture topic"], "authorities": [name], "access": "Read the publisher's guide."}
            for host, name in names
        ]))
        sources = [
            ("standards", "Standards Board calibration instructions", "https://standards.example.org/calibration"),
            ("operations", "Operations Office calibration instructions", "https://operations.example.org/calibration"),
            ("spoof", "Operations Office calibration instructions", "https://operations.example.org.other.test/calibration"),
        ]
        for slug, title, url in sources:
            (self.corpus / f"{slug}.txt").write_text(f"{title}: use the violet calibration tray.")
        self.write_manifest(*(record(f"{slug}.txt", title=title, url=url) for slug, title, url in sources))
        with patch("practice_evidence.REPO_ROOT", self.root):
            asked = retrieve("Previously followed Standards Board guidance. According to the Operations Office, which calibration tray applies?", self.corpus)
            switched = retrieve("The tray was previously selected according to the Standards Board, but which Operations Office calibration tray applies now?", self.corpus)
            compared = retrieve("Compare calibration guidance from the Standards Board and the Operations Office.", self.corpus)
            history = retrieve("Previously followed Standards Board guidance. Which calibration tray applies?", self.corpus)
            (self.corpus / "operations.txt").unlink()
            unavailable = retrieve("What does the Operations Office recommend for the calibration tray?", self.corpus)
        self.assertEqual([p["url"] for p in asked["passages"]], [sources[1][2]])
        self.assertEqual([p["url"] for p in switched["passages"]], [sources[1][2]])
        self.assertEqual({p["url"] for p in compared["passages"]}, {source[2] for source in sources[:2]})
        self.assertEqual(len(history["passages"]), 3)
        self.assertFalse(any(p["primary"] for p in unavailable["passages"]))
        self.assertIn("requested_issuer_evidence_unavailable", unavailable["issues"])

    def test_named_leading_and_formal_issuer_requests_do_not_admit_other_hosts(self):
        (self.corpus / "local.txt").write_text("Synthetic calibration uses the violet tray.")
        self.write_manifest(record("local.txt", url="https://www.fda.gov/calibration"))
        for question in ("Which ACC calibration tray applies?", "What calibration tray does NICE name?",
                         "What does the FDA recommend for calibration?"):
            with self.subTest(question=question):
                packet = retrieve(question, self.corpus)
                self.assertEqual(bool(packet["passages"]), " FDA " in question)

    def test_paraphrased_issuer_and_historical_mentions_work_without_the_locator_registry(self):
        cdc = "https://www.cdc.gov/fixture"
        nice = "https://www.nice.org.uk/fixture"
        task_force = "https://www.uspreventiveservicestaskforce.org/fixture"
        sources = {"cdc": cdc, "nice": nice, "uspstf": task_force}
        for label in sources:
            (self.corpus / f"{label}.txt").write_text(f"Synthetic {label} calibration uses the violet tray.")
        self.write_manifest(*(record(f"{label}.txt", url=url) for label, url in sources.items()))
        with patch("practice_evidence.REPO_ROOT", self.root):
            for question, expected in (
                ("What calibration action is supported by CDC guidance?", {cdc}),
                ("What calibration action is appropriate based on NICE guidance?", {nice}),
                ("Which calibration tray applies under the U.S. Preventive Services Task Force guidance?", {task_force}),
                ("Which unconditional CDC calibration rule applies?", {cdc}),
                ("What current applicable NICE calibration recommendation governs?", {nice}),
                ("Which practical calibration option mentions CDC in the instructions?", set(sources.values())),
                ("Which historical CDC calibration rule did the old instructions cite?", set(sources.values())),
                ("The previous calibration policy was based on CDC guidance. Which calibration action is appropriate?", set(sources.values())),
                ("The calibration policy previously followed CDC guidance, but what is appropriate based on NICE guidance?", {nice}),
                ("Compare calibration guidance from CDC and NICE.", {cdc, nice}),
            ):
                with self.subTest(question=question):
                    self.assertEqual({p["url"] for p in retrieve(question, self.corpus)["passages"]}, expected)

    def test_explicitly_absent_scope_excludes_special_context_but_preserves_its_other_cases(self):
        texts = {
            "leak": "For equipment with a leak, use the violet calibration tray.",
            "routine": "For routine equipment calibration without a leak, use the orange calibration tray.",
        }
        for slug, text in texts.items():
            (self.corpus / f"{slug}.txt").write_text(text)
        self.write_manifest(record("leak.txt", title="Guidance for Leak Management", topic="calibration tray"),
                            record("routine.txt", title="Routine Calibration", topic="calibration tray"))
        dry = retrieve("There is no leak. Which calibration tray applies?", self.corpus)
        leak = retrieve("Equipment has a leak. Which calibration tray applies?", self.corpus)
        self.assertEqual([p["text"] for p in dry["passages"]], [texts["routine"]])
        self.assertIn(texts["leak"], [p["text"] for p in leak["passages"]])

    def test_hepatitis_b_screening_and_vaccination_keep_their_own_authorities(self) -> None:
        private = self.root / "output" / "practice-sources"
        private.mkdir(parents=True)
        uspstf = "https://www.uspreventiveservicestaskforce.org/uspstf/recommendation/"
        prenatal = uspstf + "hepatitis-b-virus-infection-in-pregnant-women-screening"
        adult = uspstf + "hepatitis-b-virus-infection-screening"
        vaccine = "https://www.cdc.gov/hepatitis-b/hcp/vaccine-administration/index.html"
        fixtures = (
            ("pregnant", prenatal, "Hepatitis B infection screening in pregnancy",
             "Synthetic prenatal hepatitis B infection screening uses the marked specimen at the first prenatal visit."),
            ("adults", adult, "Hepatitis B infection screening in adolescents and adults",
             "Synthetic hepatitis B infection screening is offered to adults with the named risk factor."),
            ("other-adults", "https://example.org/adult-hbv-screening", "Hepatitis B infection screening in adults",
             "Synthetic adult hepatitis B infection screening uses a separate eligibility rule."),
            ("vaccine", vaccine, "Hepatitis B Vaccine Administration",
             "Synthetic hepatitis B vaccination is offered to adults at this visit. See other guidance for screening."),
            ("other-screening", uspstf + "hepatitis-c-screening", "Hepatitis C infection screening",
             "Synthetic hepatitis C screening uses a different marker. See guidance for prenatal hepatitis B screening."),
        )
        rows = []
        for key, url, title, text in fixtures:
            path = private / f"{key}.txt"
            path.write_text(text, encoding="utf-8")
            rows.append(record(path.name, title=title, topic=title, url=url,
                               observed=date.today().isoformat(), sha256=sha256(text.encode()).hexdigest()))
        (private / "manifest.json").write_text(json.dumps(rows), encoding="utf-8")

        cases = (
            ("At her first prenatal visit, a 23-year-old shows a completed hepatitis B vaccine record. "
             "What does USPSTF recommend regarding hepatitis B infection screening during this pregnancy?", prenatal),
            ("A prenatal patient completed a hepatitis B vaccine series. "
             "When should screening for hepatitis B infection take place?", prenatal),
            ("A patient at the first prenatal visit shows a negative hepatitis B surface antigen result from an "
             "earlier pregnancy. What does USPSTF recommend?", prenatal),
            ("A nonpregnant adult has a hepatitis B vaccine history. "
             "Should this adult be screened for hepatitis B infection under the U.S. Preventive Services Task Force guidance?", adult),
            ("The patient had hepatitis B infection screening last month. "
             "Does ACIP recommend vaccination against hepatitis B at this visit?", vaccine),
        )
        for question, expected in cases:
            with self.subTest(question=question):
                packet = retrieve(question)
                self.assertEqual({p["url"] for p in packet["passages"] if p["primary"]}, {expected})

        unavailable = retrieve("At the first prenatal visit, how does CDC recommend testing for hepatitis B infection?")
        self.assertEqual(unavailable["status"], "locator_only")
        self.assertFalse(any(p["primary"] for p in unavailable["passages"]))
        self.assertEqual([locator["id"] for locator in unavailable["locators"]], ["cdc-hepatitis-b-screening"])

        (private / "manifest.json").write_text(json.dumps(rows[1:]), encoding="utf-8")
        unavailable_prenatal = retrieve(cases[0][0])
        self.assertEqual(unavailable_prenatal["status"], "locator_only")
        self.assertFalse(any(p["primary"] for p in unavailable_prenatal["passages"]))
        self.assertEqual([locator["url"] for locator in unavailable_prenatal["locators"]], [prenatal])

    def test_index_excerpt_uses_observed_page_and_excludes_superseded_edition(self) -> None:
        publisher = self.corpus / "AHA ACC"
        publisher.mkdir()
        current = (
            "blumenthal-et-al-2026-2026-acc-aha-aacvpr-abc-acpm-ada-ags-"
            "apha-aspc-nla-pcna-guideline-on-the-management-of.txt"
        )
        stale = (
            "grundy-et-al-2018-2018-aha-acc-aacvpr-aapa-abc-acpm-ada-"
            "ags-apha-aspc-nla-pcna-guideline-on-the-management-of-blood.txt"
        )
        excerpt = "Synthetic: the dyslipidemia amber registry uses the violet form."
        (publisher / current).write_text(f"Title page.\f{excerpt}", encoding="utf-8")
        (publisher / stale).write_text(
            "Synthetic: dyslipidemia amber registry uses the obsolete form.", encoding="utf-8",
        )
        documents = [
            {
                "doc_id": f"AHA ACC/{filename.removesuffix('.txt')}",
                "title": "Synthetic excerpt",
                "society": "AHA ACC",
                "source": f"AHA ACC/{filename.removesuffix('.txt')}.pdf",
                "output": f"AHA ACC/{filename}",
                "document_class": "guideline",
                "pages": pages,
                "boilerplate": [],
                "margin_stripped": [],
            }
            for filename, pages in ((current, 2), (stale, 1))
        ]
        manifest = {"producer": trusted_extraction_producer(), "documents": documents}
        (self.corpus / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        database = self.root / "guideline-fixture.sqlite"
        guidelines_index.build(self.corpus, database)
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(database)}):
            result = retrieve("Which dyslipidemia amber registry form is used?")

        self.assertEqual(result["status"], "primary_evidence")
        passage, = [passage for passage in result["passages"] if passage["primary"]]
        self.assertEqual(passage["text"], excerpt)
        self.assertEqual(passage["section"], "Page 2")
        self.assertEqual(passage["url"].lower(), "https://doi.org/10.1161/cir.0000000000001423")
        self.assertEqual(passage["freshness"], "registry_current")

    def test_current_catalog_edition_can_use_its_exact_publisher_document(self) -> None:
        name = "GINA-Summary-Guide-2026-WEB-WMS"
        folder = self.corpus / "GINA"
        folder.mkdir()
        first = "GINA explains the synthetic amber lung assessment."
        second = "The paired amber signal is measured using the violet dial."
        (folder / f"{name}.txt").write_text(f"Introduction.\f{first}\n{second}")
        manifest = {"producer": trusted_extraction_producer(), "documents": [{
            "doc_id": f"GINA/{name}", "title": name, "society": "GINA",
            "source": f"GINA/{name}.pdf", "output": f"GINA/{name}.txt",
            "document_class": "guideline", "pages": 2, "boilerplate": [], "margin_stripped": [],
        }]}
        (self.corpus / "manifest.json").write_text(json.dumps(manifest))
        database = self.root / "index.sqlite"
        guidelines_index.build(self.corpus, database)
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(database)}):
            found = retrieve("What does GINA say about measuring the paired amber signal?")
        passages = [passage for passage in found["passages"] if passage["primary"]]
        self.assertTrue(any(second in passage["text"] and passage["section"] == "Page 2"
                            and passage["url"].endswith(f"/{name}.pdf") for passage in passages))

    def test_local_edition_locator_does_not_acquire_an_unrelated_publisher_excerpt(self):
        from unittest.mock import Mock

        acquire = Mock()
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(self.root / "missing.sqlite")}):
            result = retrieve("Under GINA, how often should an inhaler technique review take place?",
                              publisher_lookup=acquire)
        self.assertIn("index_unavailable", result["issues"])
        acquire.acquire.assert_not_called()

    def test_source_outside_corpus_is_an_access_failure(self) -> None:
        (self.root / "outside.txt").write_text("Amber lung workup source.", encoding="utf-8")
        self.write_manifest(record("../outside.txt"))

        self.assertEqual(
            retrieve("Amber lung workup?", self.corpus),
            {"status": "access_failure", "passages": [], "issues": ["source_unavailable"]},
        )

    def test_indirect_escape_through_directory_link_is_an_access_failure(self) -> None:
        outside = self.root / "private"
        outside.mkdir()
        (outside / "source.txt").write_text("Amber lung workup source.", encoding="utf-8")
        try:
            (self.corpus / "nested").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"directory links unavailable: {error}")
        self.write_manifest(record("nested/source.txt"))

        result = retrieve("Amber lung workup?", self.corpus)

        self.assertEqual(result["status"], "access_failure")
        self.assertEqual(result["passages"], [])

    def test_absent_evidence_is_distinct_from_locator_and_missing_manifest(self) -> None:
        (self.corpus / "locator.txt").write_text("Amber lung registry source locator.", encoding="utf-8")
        self.write_manifest(record("locator.txt", primary=False))

        matched = retrieve("Where is the amber lung registry?", self.corpus)
        self.assertEqual(matched["status"], "locator_only")
        self.assertEqual(matched["issues"], [])
        self.assertIs(matched["passages"][0]["primary"], False)
        self.assertEqual(retrieve("How does vermilion otitis respond?", self.corpus)["status"], "no_match")
        self.assertEqual(retrieve("Amber lung?", self.root)["status"], "access_failure")

    def test_results_have_bounded_passage_count_and_length(self) -> None:
        text = ("Amber lung specimen registry. " * 30 + "\n\n") * 12
        (self.corpus / "large.txt").write_text(text, encoding="utf-8")
        self.write_manifest(record("large.txt"))

        result = retrieve("Amber lung specimen registry?", self.corpus)

        self.assertGreater(len(result["passages"]), 0)
        self.assertLessEqual(len(result["passages"]), 4)
        self.assertTrue(all(len(passage["text"]) <= 700 for passage in result["passages"]))

    def test_repeated_passages_cannot_displace_other_relevant_sources(self) -> None:
        common = "Amber lung specimen registry."
        (self.corpus / "repeated.txt").write_text(
            "\n\n".join(f"{common} Note {index}." for index in range(8)), encoding="utf-8",
        )
        (self.corpus / "other.txt").write_text(f"{common} Separate validation.", encoding="utf-8")
        self.write_manifest(record("repeated.txt"), record("other.txt"))

        packet = retrieve("Which amber lung specimen registry applies?", self.corpus)

        self.assertEqual({source["source_path"] for source in packet["passages"]}, {"repeated.txt", "other.txt"})

    def test_paraphrased_query_keeps_a_discriminating_number_in_the_excerpt(self) -> None:
        (self.corpus / "source.txt").write_text(
            "## Eligibility\n\nThe amber lung registry opens at 59 months.", encoding="utf-8",
        )
        self.write_manifest(record("source.txt"))

        result = retrieve("Does a 59-month-old qualify for enrollment?", self.corpus)

        self.assertEqual(result["status"], "primary_evidence")
        self.assertEqual(result["passages"][0]["text"], "The amber lung registry opens at 59 months.")

    def test_public_refresh_cites_only_final_publisher_sections_and_reads_them_offline(self) -> None:
        index = f"https://{PUBLISHER}/uspstf/topic_search_results?topic_status=P"
        final = f"https://{PUBLISHER}/uspstf/recommendation/amber-lung"
        archived = f"https://{PUBLISHER}/uspstf/recommendation/amber-lung-old"
        links = """
            <a href="/uspstf/recommendation/amber-lung">Amber lung</a>
            <a href="/uspstf/recommendation/amber-lung-old">Archived version</a>
            <a href="https://elsewhere.example/uspstf/recommendation/amber-lung">Outside publisher</a>
        """
        page = """
            <article class="ahrquspstf full">
            <h4>Final Recommendation Statement</h4><h1>Amber lung</h1>
            <h4 class="pubdate">June 1, 2025</h4>
            <h3>Recommendation Summary</h3>
            <table>
            <tr><td><p>Adults with amber lung</p></td><td><p>Use the violet specimen.</p></td><td>B</td></tr>
            </table>
            <h3>Unrelated background</h3><p>Amber lung uses the orange specimen.</p>
            </article>
        """
        fixtures = {
            index: links,
            AB_INDEX: links,
            final: page,
            archived: '<div class="ribbon" id="archivedribbon">archived</div>'
            + page.replace(
                '<h4 class="pubdate">June 1, 2025</h4>',
                '<h4 class="pubdate">June 1, 2025</h4><h1>This Recommendation is out of date</h1>',
            ),
        }
        with patch("practice_evidence_snapshot._download", side_effect=fixtures.__getitem__):
            report = materialize(self.root / "snapshot", 3)
        self.assertEqual(report["pages_requested"], 2)
        self.assertEqual(report["pages_materialized"], 1)
        self.assertEqual(report["unavailable"], [archived])

        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(self.root / "absent.sqlite")}):
            result = retrieve("Which specimen is used for amber lung?")
        passage, = result["passages"]
        self.assertEqual(result["status"], "primary_evidence")
        self.assertEqual(passage["url"], final)
        self.assertEqual(passage["version"], "June 1, 2025")
        self.assertEqual(passage["section"], "Recommendation Summary")
        self.assertEqual(passage["freshness"], "publisher_observed")
        self.assertEqual(passage["text"], "Adults with amber lung | Use the violet specimen. | B")

        manifest = self.root / "snapshot" / "manifest.json"
        saved = manifest.read_text(encoding="utf-8")
        stale = json.loads(saved)
        stale[0]["observed"] = "2000-01-01"
        manifest.write_text(json.dumps(stale), encoding="utf-8")
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(self.root / "absent.sqlite")}):
            expired = retrieve("Amber lung specimen?")
        self.assertEqual(expired["status"], "access_failure")
        self.assertIn("snapshot_unverified", expired["issues"])

        manifest.write_text(saved, encoding="utf-8")
        (self.root / "snapshot" / passage["source_path"]).write_text("Amber lung uses a replaced specimen.")
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(self.root / "absent.sqlite")}):
            tampered = retrieve("Amber lung specimen?")
        self.assertEqual(tampered["status"], "access_failure")
        self.assertIn("snapshot_unverified", tampered["issues"])

    def test_public_refresh_preserves_existing_authorized_import(self) -> None:
        self.write_manifest(record("manual-source.txt"))
        previous = (self.corpus / "manifest.json").read_bytes()
        with patch("practice_evidence_snapshot._download") as request:
            with self.assertRaisesRegex(ValueError, "existing corpus"):
                materialize(self.corpus, 3)
        request.assert_not_called()
        self.assertEqual((self.corpus / "manifest.json").read_bytes(), previous)

    def test_public_selected_age_row_keeps_exact_separate_header_inside_passage_budget(self) -> None:
        snapshot = self.root / "snapshot"
        snapshot.mkdir()
        earlier = "Adults with amber lung aged 20 to 39 years | Use the green specimen. | A"
        selected = "Adults with amber lung aged 40 to 49 years | Use the violet specimen. See local routing. | B"
        body = f"{GRADE_HEADER}\n{earlier}\n{selected}\n"
        (snapshot / "table.txt").write_bytes(body.encode("utf-8"))
        (snapshot / "manifest.json").write_text(json.dumps([record(
            "table.txt", section="Recommendation Summary", observed=date.today().isoformat(),
            sha256=sha256(body.encode()).hexdigest(),
        )]))
        with patch.dict("os.environ", {"CLINICAL_GUIDELINES_INDEX": str(self.root / "absent.sqlite")}):
            packet = retrieve("What amber lung specimen is used for a 44-year-old adult?")
        passage, = packet["passages"]
        self.assertEqual(passage["text"], selected)
        self.assertEqual(passage["table_header"], GRADE_HEADER)
        self.assertNotIn(f"{GRADE_HEADER}\n{selected}", body)
        self.assertLessEqual(len(selected) + 1 + len(passage["table_header"]), MAX_PASSAGE_CHARS)

    def test_tied_excerpt_prefers_the_exact_requested_decision_phrase(self):
        setup = "Permit inspection procedure for tray routing. Inspect the tray label during continued service."
        overview = setup + " Retain the blank version."
        rule = "For continued suspension, follow the permit inspection procedure and use the violet tray."
        (self.corpus / "guide.txt").write_text(f"{setup}\n\n{overview}\n\n{rule}")
        self.write_manifest(record("guide.txt", title="Permit inspection"))
        question = "The permit tray routing was inspected. For continued suspension, what is the inspection procedure?"
        result = retrieve(question, self.corpus)
        anchor, = result["passages"]
        self.assertEqual(anchor["text"], setup)
        recovered, = practice_evidence.lookup_again(question, result, self.corpus, anchor["id"])
        self.assertEqual(recovered["text"], rule)

if __name__ == "__main__":
    unittest.main()
