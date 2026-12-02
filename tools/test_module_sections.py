"""Every command-bearing module in ``tools/`` is documented under a named section.

#743. ``CLAUDE.md`` gave a ``###`` section to most of the directory and named nine
command-bearing modules only in passing, or not at all. The obligation is now
derived and bound rather than remembered.

**Candidacy is derived; membership is declared.** That is ADR 0092 ruling 4's
arrangement, adopted here because the same thing defeats a purely mechanical
rule in both places. Candidacy is a property of the file -- a top-level
``__main__`` guard, which is what makes a module a command a person types rather
than a library another module imports. Membership cannot be derived, and three
measurements say so:

* **Title normalization reaches a minority of sections.** The house writes prose
  titles -- *Filled-vitals census*, *Word documents, both directions*, *Post-draft
  checks* -- so keying on a normalized heading finds only the sections whose title
  happens to be a module name.
* **"The section shows how to run it" has false negatives.** Several modules own a
  section that never prints a ``python tools/<name>.py`` line.
* **It also has false positives, and one is live.** ``Tracker scan`` shows a
  ``phi_scan`` invocation while ``PHI pre-commit hook`` is the section that
  documents it. A derived answer picks the wrong one.

So the map below is a person's ruling, one row per command, and the walk grades
whether the ruling is complete and whether every section it names exists.

**What this does not establish** is that a named section describes its module
*well*, or that it states the module's exit statuses, coverage boundary, or what a
clean run does not establish. Those are readings. This is a floor on the
obligation having been discharged at all, which is the failure #707 recorded
twice on its own thread.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"
TOOLS = REPO_ROOT / "tools"

MAIN_GUARD = re.compile(r'(?m)^if __name__ == ["\']__main__["\']')
SECTION = re.compile(r"(?m)^### (.+)$")

# One row per command module. The value is the ``###`` section that documents it.
# A module described inside a section that also documents its artifact keeps that
# section's name; the row is the ruling that the arrangement is deliberate.
DECLARED_SECTIONS = {
    "ci_event_scope": "Continuous integration",
    "recorded_image_match": "Recorded image match",
    "subagent_staging_hook": "Subagent staging hook",
    "subagent_write_hook": "Subagent write hook",
    "fixture_writer_hook": "Fixture writer hook",
    "uptodate_block": "Clinical go-ahead disclosure",
    "medatrax_posting": "Medatrax posted-reading writer",
    "medatrax_fill": "Checked patient and visit fields",
    "claude_output_access": "Claude output access",
    "refutation_apply": "Refutation apply",
    "frozen_grade": "Approved run status guard",
    "clinical_credentials": "Clinical credential settings",
    "title_page_credentials": "Course assignment artifact grading",
    "lms_attachments": "LMS attachment identity",
    "case_video": "Case video capture",
    "memory_index": "Memory index",
    "scanner_pipe_hook": "Scanner pipe guard",
    "backslash_pair_hook": "Backslash pair guard",
    "install_scanner_pipe_guard": "Scanner pipe guard",
    "adr_next": "ADR number allocation",
    "adr_supersession_population": "ADR supersession binding",
    "aar_scan": "After-action review",
    "anchor_scan": "Anchor scan",
    "artifact_repairs": "Artifact repair chain",
    "assignment_docx": "Course assignment artifact grading",
    "assignment_bar": "Course assignment artifact grading",
    "bar_signatures": "Course assignment artifact grading",
    "assignment_docx_render": "Course assignment artifact grading",
    "assignment_docx_scan": "Course assignment artifact grading",
    "course_assignment_scan": "Course assignment artifact grading",
    "apa7_coverage": "APA manual coverage",
    "block_scan": "Block scan",
    "blind_practice": "Blind practice evidence and ledger",
    "browser_tab_hook": "Browser tab hook",
    "case_study_render": "Render scan",
    "case_study_scan": "Case study house style",
    "change_list": "Draft revision change list",
    "cdc_percentile": "CDC BMI-for-age table",
    "checks_ledger": "Post-draft checks",
    "claim_ledger_census": "Claim ledger census",
    "closing_keyword_scan": "Closing keyword scan",
    "coding_freshness": "Coding freshness",
    "cpt_descriptor_agreement": "Procedure-code database",
    "cpt_mdm_sheet": "CPT E/M MDM sheet",
    "code_set_database_reader_check": "Code-set database reader pins",
    "command_tool_roster": "Tracker publish hook",
    "compaction_reminder": "Compaction reminder",
    "corpus_census": "Corpus census",
    "day_file_text": "Day-file text",
    "em_audit": "E/M audit check-off",
    "entry_copy": "Medatrax Entry copy",
    "encounter_openers": "Encounter openers and identity rows",
    "encounter_status": "Clinical manifest and office status",
    "review_manifest": "Clinical manifest and office status",
    "exam_scheme": "Examination scheme",
    "differential_scan": "Differential scan",
    "visit_times": "Filled-vitals census",
    "discussion_post_scan": "Discussion post grading",
    "discussion_post_render": "Discussion post grading",
    "discussion_reply_scan": "Discussion reply grading",
    "peer_critique_scan": "Peer critique grading",
    "deck_render": "Course assignment artifact grading",
    "deck_scan": "Course assignment artifact grading",
    "docx_read": "Word documents, both directions",
    "docx_word_probe": "Word documents, both directions",
    "docx_write": "Word documents, both directions",
    "filled_vitals_census": "Filled-vitals census",
    "file_digest": "Console codec",
    "form_sections": "Medatrax form sections",
    "guidelines_build": "Guideline text extraction",
    "guidelines_catalog": "Guideline catalog",
    "guidelines_currency": "Guideline edition currency",
    "guidelines_extract": "Guideline text extraction",
    "guidelines_index": "Guideline full-text index",
    "guidelines_recs": "Recommendation extraction",
    "guidelines_search": "Guideline full-text index",
    "grilling_stop_hook": "Grilling guard",
    "harvest_review": "PHI pre-commit hook",
    "heredoc_write_hook": "Heredoc write guard",
    "icd10_build": "ICD-10-CM code set",
    "icd10_lookup": "ICD-10-CM code set",
    "install_grilling_guard": "Grilling guard",
    "install_compaction_reminder": "Compaction reminder",
    "install_run_status_guard": "Approved run status guard",
    "name_index": "PHI pre-commit hook",
    "pdf_engine": "Console codec",
    "phi_scan": "PHI pre-commit hook",
    "post_text": "Peer critique grading",
    "post_html": "Discussion post grading",
    "practice_cdc_sources": "Blind practice evidence and ledger",
    "practice_evidence_snapshot": "Blind practice evidence and ledger",
    "practice_opencode": "Blind practice evidence and ledger",
    "practice_solver": "Blind practice evidence and ledger",
    "preapproval_answers": "Pre-approval answers record",
    "project_context": "Coursework project context",
    "procedure_codes_build": "Procedure-code database",
    "procedure_codes_lookup": "Procedure-code database",
    "python_floor": "Continuous integration",
    "maintainer_python": "Continuous integration",
    "reference_scan": "Reference scan",
    "reference_class_census": "Reference-class census",
    "refusal_scan": "Refusal scan",
    "render_scan": "Render scan",
    "research_ledger": "Research ledger",
    "run_status_stop_hook": "Approved run status guard",
    "scratch_census": "Scratch census",
    "scratch_work": "Scratch work",
    "skills_mirror": "Skills mirror",
    "specificity_scan": "Specificity scan",
    "spelling_scan": "Spelling scan",
    "split_census": "Split census",
    "subject_ledger": "Threshold subject ledger",
    "suite": "Suite run",
    "threshold_coverage": "Threshold coverage registry",
    "threshold_draft": "Threshold sheet drafting",
    "threshold_sheet": "Threshold sheets",
    "tracker_bodies": "Tracker bodies",
    "tracker_branch_scope": "Tracker branch scope",
    "tracker_coordinates": "Tracker coordinate accompaniment",
    "tracker_event_checks": "Tracker event checks",
    "tracker_measurements": "Tracker measurements",
    "tracker_filed_from": "Tracker Filed-from line",
    "tracker_freshness": "Tracker freshness",
    "tracker_merge_receipt": "Tracker merge receipt",
    "tracker_population": "Tracker population",
    "tracker_publish_hook": "Tracker publish hook",
    "tracker_publish_stub": "Tracker publish hook",
    "tracker_scan": "Tracker scan",
    "uspstf_interval_reach": "USPSTF interval reach",
    "uspstf_table": "USPSTF recommendation table",
    "uptodate_sheet": "UpToDate evidence store",
    "uptodate_store": "UpToDate evidence store",
    "outbound_search": "UpToDate evidence store",
    "voice_corpus": "The corpus a voice model is built from",
    "voice_model_identity": "Coursework voice-model identity",
    "voice_model_scan": "Voice model shape",
    "voice_read": "Coursework voice read",
}


def command_modules(root: Path | None = None) -> set[str]:
    """Every module in ``tools/`` that a person can run as a command."""

    directory = TOOLS if root is None else root
    return {
        path.stem
        for path in directory.glob("*.py")
        if not path.stem.startswith("test_")
        and MAIN_GUARD.search(path.read_text(encoding="utf-8"))
    }


def section_titles(text: str | None = None) -> set[str]:
    source = CLAUDE_MD.read_text(encoding="utf-8") if text is None else text
    return {match.group(1).strip() for match in SECTION.finditer(source)}


class EveryCommandModuleIsDeclared(unittest.TestCase):
    def test_every_command_module_has_a_declared_section(self):
        undeclared = sorted(command_modules() - set(DECLARED_SECTIONS))

        self.assertFalse(
            undeclared,
            "command-bearing modules with no declared CLAUDE.md section: "
            + ", ".join(undeclared)
            + ". Write the section, then add the row. A module described inside "
            "another section keeps that section's name, and the row is the ruling "
            "that the arrangement is deliberate.",
        )

    def test_no_declared_row_outlives_its_module(self):
        stale = sorted(set(DECLARED_SECTIONS) - command_modules())

        self.assertFalse(
            stale,
            "declared rows for modules that are not commands: " + ", ".join(stale),
        )

    def test_every_declared_section_exists(self):
        titles = section_titles()
        missing = sorted(
            {
                f"{module} -> {title}"
                for module, title in DECLARED_SECTIONS.items()
                if title not in titles
            }
        )

        self.assertFalse(missing, "declared sections absent from CLAUDE.md: " + ", ".join(missing))

    def test_the_derivation_is_live(self):
        """A walk that found nothing would pass all three assertions above."""

        modules = command_modules()

        self.assertGreater(len(modules), 40)
        self.assertIn("phi_scan", modules)
        self.assertNotIn("repo_root", modules)
        self.assertNotIn("console_codec", modules)


class TheDerivationIsNotSatisfiedByAMention(unittest.TestCase):
    """The three shapes that defeat a derived answer, pinned as cases."""

    def test_a_prose_titled_section_still_owns_its_module(self):
        self.assertEqual(DECLARED_SECTIONS["python_floor"], "Continuous integration")
        self.assertNotIn("python_floor", section_titles())

    def test_a_section_that_merely_shows_an_invocation_does_not_own_the_module(self):
        text = CLAUDE_MD.read_text(encoding="utf-8")
        tracker_scan = re.split(r"(?m)^### ", text)
        body = next(s for s in tracker_scan if s.startswith("Tracker scan\n"))

        self.assertIn("tools/phi_scan.py", body)
        self.assertEqual(DECLARED_SECTIONS["phi_scan"], "PHI pre-commit hook")

    def test_a_module_may_share_a_section_with_its_artifact(self):
        for module in ("icd10_lookup", "icd10_build"):
            with self.subTest(module=module):
                self.assertEqual(DECLARED_SECTIONS[module], "ICD-10-CM code set")


if __name__ == "__main__":
    unittest.main()
