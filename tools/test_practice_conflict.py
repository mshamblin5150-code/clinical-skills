"""Check that multiple-choice guidance conflicts retain both governing rules."""

from __future__ import annotations

import unittest

from practice_solver import solve
from test_practice_solver import model_server


ITEM = {
    "id": "dispatch-conflict",
    "question": "Which one shipment schedule agrees with both manuals when the fixture flag is active?",
    "choices": ["Ship every day", "Ship every week"],
}
FIRST_RULE = "When the fixture flag is active, ship the parcel every day."
SECOND_RULE = "When the fixture flag is active, ship the parcel every week."
FIRST_SOURCE = {
    "id": "north", "title": "North Dispatch Manual", "section": "Active Flag",
    "url": "https://example.test/north", "primary": True, "text": FIRST_RULE,
}
SECOND_SOURCE = {
    "id": "south", "title": "South Dispatch Manual", "section": "Active Flag",
    "url": "https://example.test/south", "primary": True, "text": SECOND_RULE,
}


class MultipleChoiceConflictTests(unittest.TestCase):
    def test_conflict_names_both_authorities_and_retains_both_verbatim_rules(self):
        evidence = {"status": "primary_evidence", "passages": [FIRST_SOURCE, SECOND_SOURCE]}

        with model_server(["X", "C", "A", "A", "Y"]):
            result = solve(ITEM, evidence)

        self.assertEqual((result["status"], result["answer"]), ("conflicting_guidance", None))
        self.assertEqual(result["citations"], ["north", "south"])
        self.assertIn(FIRST_SOURCE["title"], result["reason"])
        self.assertIn(FIRST_RULE, result["reason"])
        self.assertIn(SECOND_SOURCE["title"], result["reason"])
        self.assertIn(SECOND_RULE, result["reason"])

    def test_two_sections_of_the_same_document_do_not_establish_an_authority_conflict(self):
        alternate_section = {**SECOND_SOURCE, "url": f"{FIRST_SOURCE['url']}#alternate"}
        evidence = {"status": "primary_evidence", "passages": [FIRST_SOURCE, alternate_section]}

        with model_server(["X", "C"]):
            result = solve(ITEM, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))

    def test_initial_abstention_can_recover_with_two_independent_checks(self):
        evidence = {"status": "primary_evidence", "passages": [FIRST_SOURCE, SECOND_SOURCE]}

        with model_server(["X", "C", "X", "A", "Y"]) as requests:
            result = solve(ITEM, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("conflicting_guidance", None, ["north", "south"]))
        stages = result["metrics"]["stages"]
        self.assertEqual(stages[2]["recovery"], "lexical_candidate")
        self.assertNotIn("Options:", requests[3][1]["messages"][1]["content"])

    def test_recovered_candidate_cannot_replace_pair_verification(self):
        evidence = {"status": "primary_evidence", "passages": [FIRST_SOURCE, SECOND_SOURCE]}

        with model_server(["X", "C", "X", "A", "N"]):
            result = solve(ITEM, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))

    def test_different_applicability_does_not_establish_a_conflict(self):
        inactive_rule = "When the fixture flag is inactive, ship the parcel every week."
        evidence = {"status": "primary_evidence", "passages": [FIRST_SOURCE, {
            **SECOND_SOURCE, "text": inactive_rule,
        }]}

        with model_server(["X", "C", "A", "A", "N"]):
            result = solve(ITEM, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))


if __name__ == "__main__":
    unittest.main()
