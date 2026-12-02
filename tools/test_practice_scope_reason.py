"""Check the visible explanation for a missing applicable source."""

from unittest import TestCase
from unittest.mock import patch

from practice_solver import Decision, solve


class ScopeReason(TestCase):
    def test_source_scope_is_attributed_and_not_treated_as_an_answer(self):
        passage = dict(id="r", title="Shared bicycle repairs", section="Coverage",
                       text="Repairs cost two credits. This program does not cover private bicycles.",
                       primary=True, url="https://example.org/manual")
        packet = dict(status="primary_evidence", passages=[passage])
        item = dict(id="case", question="What does the bicycle program cover for a private bicycle?", choices=[])
        with patch("practice_solver.solve_open", return_value=Decision(
            "insufficient_evidence", None, "Insufficient evidence.", (), ()
        )):
            result = solve(item, packet)
        self.assertIsNone(result["answer"])
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertIn("does not cover private bicycles", result["reason"])
        self.assertEqual(result["citations"], ["r"])

    def test_unrelated_passage_cannot_be_cited_as_a_governing_rule(self):
        p = dict(id="s", title="Dining policy", section="Hours", primary=True,
                 text="Breakfast is served at dawn.", url="https://example.org/dining")
        with patch("practice_solver.solve_open", return_value=Decision(
            "insufficient_evidence", None, "Insufficient evidence.", (), ()
        )):
            result = solve(dict(id="q", question="What is the Moonbeam scanner interval?", choices=[]),
                           dict(status="primary_evidence", passages=[p]))
        self.assertIn("Moonbeam scanner", result["reason"])
        self.assertIn("Dining policy", result["reason"])
        self.assertEqual(result["citations"], [])

    def test_shared_issuer_name_does_not_justify_an_unrelated_scope_citation(self):
        p = dict(id="s", title="Central Council Travel Approval", section="Scope", primary=True,
                 text="This rule does not cover overseas lodging.", url="https://example.org/travel")
        with patch("practice_solver.solve_open", return_value=Decision(
            "insufficient_evidence", None, "Insufficient evidence.", (), ()
        )):
            result = solve(dict(id="q", question="Which Central Council scanner interval applies?", choices=[]),
                           dict(status="primary_evidence", passages=[p]))
        self.assertEqual(result["citations"], [])
        self.assertNotIn("overseas lodging", result["reason"])
