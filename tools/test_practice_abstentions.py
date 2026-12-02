"""Check the cited reasons returned by multiple-choice abstentions."""

from __future__ import annotations

import unittest

from practice_solver import solve
from test_practice_solver import model_server


SOURCE = {"id": "inspection", "title": "Inspection rules", "section": "Summary",
          "url": "https://example.test/inspection", "primary": True}
ITEM = {"id": "inspection-decision", "choices": ["Proceed to inspection", "Skip inspection"]}


class PracticeAbstentionsTests(unittest.TestCase):
    def test_omitted_assessment_result_prevents_the_following_action(self):
        assessment = "First use a safety assessment when an active line has a risk factor."
        action = "Order a formal inspection if the safety assessment identifies increased risk."
        omission = "The log has no safety assessment result."
        question = f"An active line has a risk factor. {omission} Should a formal inspection be ordered?"
        evidence = {"status": "primary_evidence", "passages": [{**SOURCE, "text": f"{assessment} {action}"}]}

        with model_server(["A", "A", "N", "A", "Y", "A"]):
            result = solve({**ITEM, "question": question}, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["inspection"]))
        self.assertIn(omission, result["reason"])
        self.assertIn(action, result["reason"])

    def test_explicit_insufficiency_for_the_named_population_cites_the_exact_rule(self):
        rule = "The panel finds insufficient evidence to establish the benefits and harms of inspecting remote sites."
        question = "A remote site requests a firm inspection decision based solely on the panel statement. What does it support?"
        evidence = {"status": "primary_evidence", "passages": [{**SOURCE, "text": rule}]}

        with model_server(["X", "A"]):
            result = solve({**ITEM, "question": question}, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"], result["reason"]),
                         ("clinical_insufficient_evidence", None, ["inspection"], rule))

    def test_insufficiency_for_a_different_population_stays_uncited(self):
        rule = "The panel finds insufficient evidence to establish the benefits and harms of inspecting remote sites."
        question = "An urban site requests a firm inspection decision. What does the panel statement establish?"
        evidence = {"status": "primary_evidence", "passages": [{**SOURCE, "text": rule}]}

        with model_server(["X", "X", "I"]):
            result = solve({**ITEM, "question": question}, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))

    def test_missing_condition_explains_both_different_time_thresholds(self):
        routine = "For routine incidents, order an inspection once the last inspection is at least ten weeks old."
        urgent = "For urgent incidents, order an inspection once the last inspection is at least five weeks old."
        omission = "The log records an incident but does not describe its classification."
        question = f"The last inspection was seven weeks ago. {omission} Is a new inspection due?"
        evidence = {"status": "primary_evidence", "passages": [{**SOURCE, "text": f"{routine} {urgent}"}]}

        with model_server(["A", "X", "M", "B", "Y", "A", "A"]):
            result = solve({**ITEM, "question": question}, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["inspection"]))
        self.assertIn(omission, result["reason"])
        self.assertIn(urgent, result["reason"])
        self.assertIn(routine, result["reason"])
        self.assertIn("7 weeks is less than 10 weeks", result["reason"])

    def test_unverified_alternative_does_not_expand_the_explanation(self):
        indoor_rule = "For indoor incidents, order an inspection once the last inspection is at least ten weeks old."
        urgent = "For urgent incidents, order an inspection once the last inspection is at least five weeks old."
        question = "The incident was outdoors. The last inspection was seven weeks ago. The log does not describe its urgency. Is an inspection due?"
        evidence = {"status": "primary_evidence", "passages": [{**SOURCE, "text": f"{indoor_rule} {urgent}"}]}

        with model_server(["A", "X", "M", "B", "Y", "A", "X"]):
            result = solve({**ITEM, "question": question}, evidence)

        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["inspection"]))
        self.assertIn(urgent, result["reason"])
        self.assertNotIn(indoor_rule, result["reason"])
