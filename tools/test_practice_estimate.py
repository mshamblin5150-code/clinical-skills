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

    def test_unambiguous_full_option_text_keeps_the_exact_saved_choice(self):
        with patch("practice_estimate.local_completion", return_value=self.reply(
                '{"answer":"  green ","confidence":58,"qualification":"The second switch was used."}')) as model:
            assessment = estimate(self.item, self.packet, {"status": "no_match", "answer": None})
        self.assertEqual(assessment["answer"], "Green")
        self.assertEqual(model.call_count, 1)

    def test_structured_recovery_uses_the_model_returned_choice_and_confidence(self):
        malformed = self.reply('{"answer":"B"}')
        recovery = self.reply(
            '{"answer":"B","confidence":41,"qualification":"The panel marks the second switch."}'
        )
        with patch("practice_estimate.local_completion", side_effect=[malformed, malformed, recovery]) as model:
            assessment = estimate(self.item, self.packet, {"status": "no_match", "answer": None})
        self.assertEqual(assessment, {"answer": "Green", "confidence": 41, "qualification": "The panel marks the second switch."})
        schema = model.call_args.args[1]["response_format"]["json_schema"]["schema"]
        self.assertEqual(schema["properties"]["confidence"]["type"], "integer")
        self.assertIn("B", schema["properties"]["answer"]["enum"])

    def test_an_ambiguous_label_or_option_is_never_scored_as_a_choice(self):
        item = {**self.item, "choices": ["B", "Green"]}
        with patch("practice_estimate.local_completion", return_value=self.reply(
                '{"answer":"B","confidence":58,"qualification":"Unclear reference."}')):
            assessment = estimate(item, self.packet, {"status": "no_match", "answer": None})
        self.assertIn("unavailable", assessment)
        self.assertNotIn("answer", assessment)

    def test_indeterminate_choice_returns_the_models_conditional_finding(self):
        result = {"status": "missing_detail", "answer": None, "reason": "The switch is unknown."}
        with patch("practice_estimate.local_completion", return_value=self.reply(
            '{"answer":null,"confidence":84,"conditional_finding":"Amber for the first switch; green for the second.",'
            '"qualification":"The question does not establish which switch was used."}'
        )) as model:
            assessment = estimate(self.item, self.packet, result)
        self.assertEqual(assessment, {"conditional_finding": "Amber for the first switch; green for the second.",
                                      "confidence": 84,
                                      "qualification": "The question does not establish which switch was used."})
        self.assertEqual(model.call_count, 1)
        row = {**self.item, **result, "estimate": assessment}
        text = render_summary(dict(items=[row], answered=0, unresolved=1, pending=0, total=1, ledger="ledger"))
        self.assertIn("Conditional finding (unverified): Amber for the first switch; green for the second.", text)
        self.assertIn("confidence in conditional finding", text)
        self.assertIn("which switch was used", text)
        self.assertNotIn("Best guess", text)

    def test_indeterminate_qualification_can_carry_finding_and_limitation(self):
        expected = "Amber follows switch A, but the log lacks the selected switch."
        malformed = self.reply('{"answer":"B"}')
        for sentinel in (None, "INDETERMINATE"):
            with self.subTest(sentinel=sentinel):
                token = 'null' if sentinel is None else '"INDETERMINATE"'
                reply = self.reply(f'{{"answer":{token},"confidence":84,"qualification":"{expected}"}}')
                results = [reply] if sentinel is None else [malformed, malformed, reply]
                with patch("practice_estimate.local_completion", side_effect=results):
                    assessment = estimate(self.item, self.packet, {"status": "missing_detail", "answer": None})
                self.assertEqual(assessment, {"conditional_finding": expected, "confidence": 84})

    def test_short_answer_without_evidence_can_return_a_tentative_answer(self):
        item = {**self.item, "choices": []}
        bad = self.reply('{"answer":"…","confidence":0,"qualification":"..."}')
        good = self.reply('{"answer":"Amber","confidence":35,"qualification":"The lamp label is missing.\\n2. Another line."}')
        with patch("practice_estimate.local_completion", side_effect=[bad, good]) as model:
            assessment = estimate(item, self.packet, {"status": "missing_detail", "answer": None})
        self.assertEqual(assessment["answer"], "Amber")
        self.assertEqual(assessment["confidence"], 35)
        self.assertEqual(assessment["qualification"], "The lamp label is missing. 2. Another line.")
        prompt = model.call_args.args[1]["messages"][0]["content"]
        self.assertIn("Answer only the question asked", prompt)
        self.assertIn("do not add a diagnosis, treatment, or exclusion", prompt)

    def test_schema_compliant_gibberish_is_not_a_finding(self):
        malformed = self.reply('{"answer":"B"}')
        gibberish = self.reply('{"answer":"INDETERMINATE","confidence":0,"qualification":"We need'
                               + "…" * 50 + 'JSON' + "…" * 30 + '"}')
        with patch("practice_estimate.local_completion", side_effect=[malformed, malformed, gibberish]):
            value = estimate(self.item, self.packet, {"status": "missing_detail", "answer": None})
        self.assertIn("unavailable", value)
        self.assertNotIn("confidence", value)
        self.assertNotIn("conditional_finding", value)

    def test_invalid_percentage_never_becomes_confidence(self):
        with patch("practice_estimate.local_completion", return_value=self.reply(
                '{"answer":"C","confidence":101,"qualification":"Uncertain."}')) as model:
            value = estimate(self.item, self.packet, {"status": "no_match", "answer": None})
        self.assertIn("unavailable", value)
        self.assertNotIn("confidence", value)
        self.assertEqual(model.call_count, 3)
