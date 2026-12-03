"""Model estimates must stay distinct from supported decisions and scoring."""

import unittest
from unittest.mock import patch

from practice_estimate import estimate
from blind_practice import render_summary


class PracticeEstimateTests(unittest.TestCase):
    item = {"id": "s1", "question": "Which imaginary tile?", "choices": ["Amber", "Green"]}
    packet: dict = {"passages": []}

    @staticmethod
    def reply(content):
        return {"choices": [{"finish_reason": "stop", "message": {"content": content}}]}

    def test_guess_is_visible_without_becoming_a_verified_answer(self):
        result = {"status": "no_match", "answer": None, "reason": "No local passage."}
        with patch("practice_estimate.local_completion", return_value=self.reply(
                '{"answer":"B","confidence":58,"qualification":"Assuming the second switch was used."}')):
            assessment = estimate(self.item, self.packet, result)
        self.assertEqual(assessment["answer"], "Green")
        row = {**self.item, **result, "estimate": assessment}
        text = render_summary(dict(items=[row], answered=0, unresolved=1, pending=0, total=1, ledger="ledger"))
        for part in ["Best guess (unverified): Green", "58%", "Assuming the second switch", "No local passage."]:
            self.assertIn(part, text)
        self.assertIsNone(row["answer"])

    def test_confidence_refers_to_the_already_selected_answer(self):
        result = {"status": "answered", "answer": "Amber", "reason": "This is the recorded evidence."}
        with patch("practice_estimate.local_completion", return_value=self.reply('{"confidence":82}')) as model:
            assessment = estimate(self.item, self.packet, result)
        self.assertEqual(assessment, {"confidence": 82})
        self.assertIn("Amber", model.call_args.args[1]["messages"][1]["content"])

    def test_short_answer_without_evidence_can_return_a_tentative_answer(self):
        item = {**self.item, "choices": []}
        bad = self.reply('{"answer":"…","confidence":0,"qualification":"..."}')
        good = self.reply('{"answer":"Amber","confidence":35,"qualification":"The lamp label is missing.\\n2. Another line."}')
        with patch("practice_estimate.local_completion", side_effect=[bad, good]):
            assessment = estimate(item, self.packet, {"status": "missing_detail", "answer": None})
        self.assertEqual(assessment["answer"], "Amber")
        self.assertEqual(assessment["confidence"], 35)
        self.assertEqual(assessment["qualification"], "The lamp label is missing. 2. Another line.")

    def test_invalid_percentage_never_becomes_confidence(self):
        with patch("practice_estimate.local_completion", return_value=self.reply(
                '{"answer":"C","confidence":101,"qualification":"Uncertain."}')) as model:
            value = estimate(self.item, self.packet, {"status": "no_match", "answer": None})
        self.assertIn("unavailable", value)
        self.assertNotIn("confidence", value)
        self.assertEqual(model.call_count, 2)
