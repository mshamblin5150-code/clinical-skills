"""Exercise the solver against a local stand-in for LM Studio."""

from __future__ import annotations

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Thread
import unittest
from unittest.mock import patch

import artifact_lock_test_support  # noqa: F401
from practice_age_rows import GRADE_HEADER
from practice_solver import parse_packet, solve as solve_current


ITEM = {
    "id": "fictional-1",
    "question": "Which marker is assigned when the fixture flag is active?",
    "choices": ["Amber", "Green"],
}
RULE = "When the fixture flag is active, the simulator assigns the amber marker."
PRIMARY_PASSAGE = {"id": "protocol", "text": RULE, "title": "Test protocol", "section": "Table 3",
                   "url": "https://example.test/protocol", "primary": True, "version": "v4"}
CONFIRMED = ("A", "A", "Y", "A", "B", "N", "Z")
EVIDENCE = {
    "status": "primary_evidence",
    "passages": [PRIMARY_PASSAGE],
}


def proposal(*, answer="c1", status="answered", span="w1"):
    return {"status": status, "answer": answer, "support_a": span, "support_b": ""}


def solve(item, evidence):
    return solve_current(item, evidence, use_microtasks=False)


@contextmanager
def model_server(replies, model="openai/gpt-oss-20b"):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            pass

        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path, request))
            override = replies[len(requests) - 1]
            content = override if isinstance(override, str) else json.dumps(override)
            body = json.dumps({"model": model, "choices": [
                {"finish_reason": "stop", "message": {"content": content}},
            ]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with patch.dict("os.environ", {"PRACTICE_SOLVER_PORT": str(server.server_port)}):
                yield requests
        finally:
            server.shutdown()
            thread.join()


class PracticeSolverTests(unittest.TestCase):
    def test_explicit_absence_vetoes_wrong_context_in_both_formats(self):
        rule = "For fixtures with a leak, skip testing and use the violet tray."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        for choices in ([], ["Skip testing", "Test routinely"]):
            item = {**ITEM, "question": "The fixture has no leak. For routine operation, should it be tested?", "choices": choices}
            with self.subTest(choices=choices), model_server([]) as requests:
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["answer"], result["citations"]), ("insufficient_evidence", None, []))
            self.assertEqual(requests, [])
    def test_an_outside_age_rule_cannot_prove_a_negative_answer_in_either_format(self):
        row = "Summary | Children aged 8 to 18 years: Use the violet marker. Grade: B"
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": row}]}
        question = "A child attends a seven-year visit. Which decision applies to the violet marker?"
        for choices in ([], ["Avoid all violet markers", "Use violet markers"]):
            with self.subTest(choices=choices), model_server([]) as requests:
                result = solve_current({**ITEM, "question": question, "choices": choices}, packet)
            self.assertEqual((result["status"], result["answer"], result["citations"]), ("insufficient_evidence", None, []))
            self.assertEqual(requests, [])

    def test_genuine_in_age_negative_is_eligible_in_both_formats(self):
        row = "For children age 7 or younger, do not use violet markers."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": row}]}
        question = "A child attends a seven-year visit. Which decision applies to the violet marker?"
        for choices, replies in (
            ([], ["Avoid violet markers.", "Do not use violet markers.", "Y", "A"]),
            (["Avoid violet markers", "Use violet markers"], ["A", "A", "Y", "A", "B", "N", "Z"]),
        ):
            with self.subTest(choices=choices), model_server(replies):
                result = solve_current({**ITEM, "question": question, "choices": choices}, packet)
            self.assertEqual((result["status"], result["citations"]), ("answered", ["protocol"]))
            self.assertEqual(result["reason"], row)

    def test_issuer_prefixed_title_survives_subject_narrowing_for_a_named_issuer(self):
        annual = "When an amber marker fixture is active, the Association recommends an annual inspection."
        biennial = "When an amber marker fixture is active, the Board recommends a biennial inspection."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "association", "text": annual,
             "title": "Amber Marker Inspections: Association Schedule", "url": "https://association.example/amber"},
            {**PRIMARY_PASSAGE, "id": "board", "text": biennial,
             "title": "Board Amber Marker: Inspection Schedule", "url": "https://board.example/amber"},
            {**PRIMARY_PASSAGE, "id": "unrelated", "title": "Green Fixtures: Inspection Schedule"},
        ]}
        item = {**ITEM, "question": "An amber marker fixture is active. Which interval is recommended specifically by the Board?",
                "choices": ["Annual inspection", "Biennial inspection"]}
        with model_server(["B", "A", "Y", "B", "A", "N", "Y"]) as requests:
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("answered", "Biennial inspection", ["board"]))
        payload = requests[0][1]["messages"][1]["content"]
        self.assertIn("Board Amber Marker: Inspection Schedule", payload)
        self.assertNotIn(RULE, payload)

    def test_explicit_joint_authority_schedule_preserves_proven_conflict(self):
        first = "For active amber marker fixtures, the association recommends annual inspection."
        second = "For active amber marker fixtures, the board recommends biennial inspection."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "association", "text": first,
             "title": "Amber Marker Inspections", "url": "https://association.example/amber"},
            {**PRIMARY_PASSAGE, "id": "board", "text": second,
             "title": "Board Amber Marker: Inspection Schedule", "url": "https://board.example/amber"},
        ]}
        item = {**ITEM, "question": "An amber marker is active. Which inspection interval is consistent with both published schedules?"}
        with model_server(["X", "C", "A", "A", "Y"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["citations"]), ("conflicting_guidance", ["association", "board"]))
        self.assertIn(first, result["reason"])
        self.assertIn(second, result["reason"])

    def test_word_boundaries_and_short_subtype_stop_a_wrong_subject_in_both_formats(self):
        marker_c = "When an amber C permit remains active, send it to the violet tray."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "B", "url": "https://example.test/amber-b",
             "title": "Amber B Permit: Routing", "text": "Send amber B permits to the yellow tray."},
            {**PRIMARY_PASSAGE, "id": "C", "url": "https://example.test/amber-c",
             "title": "Amber C Permit: Routing", "text": marker_c},
        ]}
        question = "The amber C permit is active; an amber BC permit is also recorded. Which tray should we use?"
        for choices, replies in (
            (["Violet tray", "Yellow tray"], ["A", "A", "Y", "A", "B", "N", "Z"]),
            ([], ["Violet tray.", "The violet tray.", "Y", "A"]),
        ):
            with self.subTest(choices=choices), model_server(replies) as requests:
                result = solve_current({**ITEM, "question": question, "choices": choices}, packet)
            self.assertEqual((result["status"], result["citations"]), ("answered", ["C"]))
            self.assertIn("Amber C Permit: Routing", requests[0][1]["messages"][1]["content"])
            self.assertNotIn("yellow tray.", requests[0][1]["messages"][1]["content"])

    def test_explicit_comparison_keeps_both_retrieved_subjects(self):
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "B", "title": "Amber B Permit: Routing"},
            {**PRIMARY_PASSAGE, "id": "C", "title": "Amber C Permit: Routing",
             "url": "https://example.test/amber-c"},
        ]}
        with model_server(["X", "X"]) as requests:
            solve_current({**ITEM, "question": "Compare routing for amber B permits versus amber C permits."}, packet)
        self.assertIn('"B"', requests[0][1]["messages"][1]["content"])

    def test_named_subject_without_governing_passage_anchors_bounded_lookup_in_both_formats(self):
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "B", "url": "https://example.test/amber-b",
             "title": "Amber B Permit: Routing", "text": "Send amber B permits to the yellow tray."},
            {**PRIMARY_PASSAGE, "id": "C", "url": "https://example.test/amber-c",
             "title": "Amber C Permit: Routing", "text": "The routing guide contains a tray index."},
        ]}
        for choices, replies in (([], ["UNSUPPORTED", "UNSUPPORTED"]), (["Violet tray", "Yellow tray"], ["X", "X"])):
            with self.subTest(choices=choices), model_server(replies):
                result = solve_current({**ITEM, "question": "Where does the amber C permit go?", "choices": choices}, packet)
            self.assertEqual((result["status"], result["citations"]), ("insufficient_evidence", []))
            self.assertEqual(result["metrics"]["stages"][0]["governing_source"], "C")
            self.assertNotIn("Amber B", result["reason"])

    def test_inconclusive_selected_document_does_not_cite_an_unrelated_scope(self):
        scope = "This guide does not cover copper lamp storage."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "title": "Copper lamp storage guide", "text": "The storage chart is maintained separately."},
            {**PRIMARY_PASSAGE, "id": "shipping", "title": "Copper lamp shipping guide", "text": scope,
             "url": "https://example.test/shipping"},
        ]}
        item = {**ITEM, "question": "Which copper lamp storage tray is allowed?"}
        with model_server(["A", "X", "X"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["citations"]), ("insufficient_evidence", []))
        self.assertIn("Copper lamp storage guide", result["reason"])
        self.assertNotIn("shipping", result["reason"])
        self.assertNotIn(scope, result["reason"])

    def test_inconclusive_selected_document_can_still_report_proven_cross_document_conflict(self):
        other_rule = "When the fixture flag is active, the simulator assigns the green marker."
        packet = {**EVIDENCE, "passages": [
            PRIMARY_PASSAGE,
            {**PRIMARY_PASSAGE, "id": "other", "text": other_rule, "url": "https://example.test/other"},
        ]}
        with model_server(["A", "X", "C", "A", "A", "Y"]):
            result = solve_current(ITEM, packet)
        self.assertEqual((result["status"], result["citations"]), ("conflicting_guidance", ["protocol", "other"]))
        self.assertIn(RULE, result["reason"])
        self.assertIn(other_rule, result["reason"])

    def test_ordinary_selector_preserves_prior_prompt_and_checks_same_document_sibling(self):
        overview = "The intake form has a field named fixture flag."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "overview", "text": overview, "section": "Summary"},
            PRIMARY_PASSAGE,
            {**PRIMARY_PASSAGE, "id": "old", "text": "When the fixture flag is active, use green.", "version": "v3"},
        ]}
        with model_server(["A", "X", "A", "Y", "A", "B", "N", "Z"]) as requests:
            result = solve_current(ITEM, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("answered", "Amber", ["protocol"]))
        self.assertIn("Select the source passage that governs this question. Use X if none has an applicable rule.",
                      requests[0][1]["messages"][0]["content"])
        echoed = requests[2][1]["messages"][1]["content"]
        self.assertIn(RULE, echoed)
        self.assertNotIn("use green", echoed)

    def test_post_treatment_check_can_use_the_same_edition_rule_for_its_purpose(self):
        routine = "Buildings treated for mildew should be inspected quarterly to detect recurrence."
        specific = "For occupied schools, inspect at four weeks to document eradication after treatment."
        older = "For occupied schools, inspect at one week to document eradication after treatment."
        evidence = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "text": routine, "section": "Routine follow-up"},
            {**PRIMARY_PASSAGE, "id": "specific", "text": specific, "section": "Occupied schools"},
            {**PRIMARY_PASSAGE, "id": "older", "text": older, "version": "v3"},
        ]}
        item = {**ITEM, "question": ("An occupied school has completed treatment for mildew. When should it schedule "
                                       "an inspection specifically to document eradication?"),
                "choices": ["At four weeks", "Quarterly", "At one week"]}

        def reader(task, fields, labels, port, timeout):
            if "Sources" in fields:
                return "A"
            if sentences := fields.get("Source sentences"):
                self.assertNotIn(older, repr(sentences))
                return next((label for label, entry in sentences.items() if specific in repr(entry)), "A")
            if "Proposed answer" in fields:
                return "N"
            if options := fields.get("Options"):
                answer = "At four weeks" if specific in repr(fields) else "Quarterly"
                return next(label for label, text in options.items() if text == answer)
            return "Y"

        with patch("practice_solver.single_letter", side_effect=reader):
            result = solve_current(item, evidence)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("answered", "At four weeks", ["specific"]))
        self.assertEqual(result["reason"], specific)

    def test_missing_eligibility_result_is_grounded_in_the_governing_rule_in_both_formats(self):
        overview = "Intake includes a visual inspection, with or without a calibration record."
        rule = "Issue a permit only if the documented inspection result meets the acceptance criterion."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "id": "overview", "text": overview, "section": "Methods overview"},
            {**PRIMARY_PASSAGE, "id": "governing", "text": rule, "section": "Eligibility"},
            {**PRIMARY_PASSAGE, "id": "other-edition", "text": "Issue every permit without a result.",
             "version": "separate edition"},
        ]}
        for question in ("The inspection was ordered but the result is missing. What firm permit disposition is supported already?",
                         "The inspection result hasn’t come back. What permit action should we take?"):
            for choices in ([], ["Issue the permit regardless of the result", "Decline the permit"]):
                with self.subTest(choices=choices, question=question), model_server(["A", "B", "M"]) as requests:
                    result = solve_current({**ITEM, "question": question, "choices": choices}, packet)
                self.assertEqual((result["status"], result["answer"], result["citations"]),
                                 ("missing_detail", None, ["governing"]))
                self.assertIn(rule, result["reason"])
                self.assertNotIn(overview, result["reason"])
                self.assertEqual(len(requests), 3)
                self.assertNotIn("without a result", json.dumps(requests[1]))

    def test_range_straddling_different_age_rules_asks_for_age_and_attests_both(self):
        before = "For applicants ages 50 to 74, use the standard review queue."
        after = "For applicants age 75 and older, use the expedited review queue."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": f"{before} {after}"}]}
        item = {**ITEM, "question": "The intake estimates age somewhere from 72 to 78. Which review queue applies?",
                "choices": ["Standard review queue", "Expedited review queue"]}
        with model_server(["A", "D"]) as requests:
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["protocol"]))
        self.assertIn("confirmed age", result["reason"])
        self.assertIn(before, result["reason"])
        self.assertIn(after, result["reason"])
        self.assertEqual(len(requests), 2)

    def test_explicit_input_dispute_precedes_concrete_choice_and_survives_batch_validation(self):
        from blind_practice import checked_result

        statement = "The lot belongs either to the first site or the second; the records have not been reconciled."
        question = statement + " Which site's threshold applies?"
        item = {**ITEM, "question": question, "choices": ["First site's threshold", "Second site's threshold"]}
        with patch("practice_solver.single_letter", return_value="D") as reader:
            result = solve_current(item, EVIDENCE)
        self.assertEqual(reader.call_count, 1)
        self.assertEqual(result["status"], "missing_detail")
        self.assertIsNone(result["answer"])
        self.assertEqual(checked_result(item, EVIDENCE, result)["decisive_missing_fact"], statement)

    def test_measurement_lost_from_record_cannot_be_inferred_from_its_absolute_change(self):
        gap = "The baseline reading was lost from the record."
        item = {**ITEM, "question": "A valve gains 240 mL during a calibrated test. " + gap
                + " Did the valve meet the relative change criterion?",
                "choices": ["Its gain exceeded 12 percent", "Its gain fell below 12 percent"]}
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE,
                  "text": "A valve response requires a gain of ≥12 percent from baseline and ≥200 mL."}]}
        with patch("practice_solver.single_letter", return_value="D"):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result.get("decisive_missing_fact")),
                         ("missing_detail", None, gap))

    def test_uncertain_reader_checks_both_possible_populations_before_releasing_a_choice(self):
        gap = "The tags have not been reconciled."
        item = {**ITEM, "question": "A gauge records 12 units and belongs to a red or blue valve. "
                + gap + " Did it exceed its flag threshold?",
                "choices": ["It exceeded its threshold", "It fell below its threshold"]}
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE,
                  "text": "Red valves flag above 10 units. Blue valves flag above 13 units."}]}
        with model_server(["X", "D"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result.get("decisive_missing_fact")),
                         ("missing_detail", None, gap))

    def test_irrelevant_or_resolved_dispute_allows_the_supported_choice(self):
        item = {**ITEM, "question": "The log omits whether the box was red or blue. Inspection now confirms "
                "that the fixture flag is active. Which marker is assigned?"}
        with patch("practice_solver.single_letter", side_effect=["G", *CONFIRMED]):
            result = solve_current(item, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("answered", "Amber"))
        self.assertNotIn("decisive_missing_fact", result)

    def test_disputed_scenario_facts_run_the_same_governing_eligibility_proof(self):
        rule = "Use the audited queue only if the clearance result is positive."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        for statement in (
            "The clearance result is unverified.",
            "The report does not establish whether the clearance result is positive.",
            "Two notes disagree on whether the clearance result was positive.",
        ):
            item = {**ITEM, "question": f"{statement} Which queue can be selected now?",
                    "choices": ["Audited queue", "Standard queue"]}
            with self.subTest(statement=statement), model_server(["A", "A", "M"]) as requests:
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["answer"], result["citations"]),
                             ("missing_detail", None, ["protocol"]))
            self.assertIn(statement, result["reason"])
            self.assertIn(rule, result["reason"])
            self.assertEqual(len(requests), 3)

    def test_disputed_fact_can_be_irrelevant_under_an_applicable_rule(self):
        rule = "Use the standard queue for every application regardless of clearance result."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        item = {**ITEM, "question": "Two notes disagree on whether clearance was approved. Which queue is required?",
                "choices": ["The standard queue", "The audited queue"]}
        with model_server(["A", "A", "G", "B", "Y", "A", "N", "Y"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("answered", "The standard queue", ["protocol"]))
        self.assertEqual(result["reason"], rule)

    def test_choice_cannot_turn_one_allowed_branch_into_a_rule_for_both(self):
        rule = "Use the standard queue after the inspection is complete."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        item = {**ITEM, "question": "Two notes disagree on whether inspection is complete. Which queue is certain?",
                "choices": ["The standard queue regardless of whether inspection is complete", "Do not queue"]}
        replies = iter(["A", "A", "G", "Y", "B", "A", "N", "Y"])

        def reader(task, fields, labels, port, timeout):
            if "Disputed scenario fact" in fields:
                return "N"
            return next(replies)

        with patch("practice_solver.single_letter", side_effect=reader):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))
        self.assertIn("Two notes disagree on whether inspection is complete.", result["reason"])

    def test_source_access_failure_reports_the_disputed_fact_without_citing_a_rule(self):
        item = {**ITEM, "question": "The clearance result is unverified. Which queue applies?"}
        with model_server([]) as requests:
            result = solve_current(item, {"status": "access_failure", "passages": []})
        self.assertEqual((result["status"], result["answer"], result["citations"]), ("access_failure", None, []))
        self.assertIn("The clearance result is unverified.", result["reason"])
        self.assertEqual(requests, [])

    def test_disputed_branches_cannot_be_released_by_agreement_alone(self):
        cases = (
            ("Two notes disagree on whether the inspection is underway or complete. Which decision is definite?",
             "Use the standard queue for completed inspections.",
             "There is no distinction between an underway inspection and a completed inspection", False),
            ("The inspection is unverified. Which decision is definite?",
             "Use the standard queue after inspection.",
             "The inspection is verified", True),
            ("The application stage is unverified. Which decision is definite?",
             "The office receives applications in two programs.",
             "The ordinary processing period definitely applies", False),
        )
        for question, rule, unsupported, conditional in cases:
            packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
            item = {**ITEM, "question": question, "choices": ["A different action", unsupported]}
            replies = ["A", "A", "G", *(["Y"] if conditional else []), "B", "Y", "A", "N", "Y"]
            with self.subTest(question=question), patch("practice_solver.single_letter", side_effect=replies):
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["answer"], result["citations"]),
                             ("insufficient_evidence", None, []))

    def test_disputed_branches_can_agree_when_the_rule_names_both(self):
        rule = "Use the standard queue for underway and completed inspections."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        choice = "There is no distinction between an underway inspection and a completed inspection"
        item = {**ITEM, "question": "Two notes disagree on whether the inspection is underway or complete. Which queue is certain?",
                "choices": ["A different action", choice]}
        with model_server(["A", "A", "G", "B", "Y", "A", "N", "Y"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("answered", choice, ["protocol"]))

    def test_waiting_for_verification_does_not_claim_the_fact_is_verified(self):
        rule = "Do not issue a permit until the inspection is verified."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        choice = "Withhold the permit until the inspection is verified"
        item = {**ITEM, "question": "The inspection is unverified. What hold does the rule require?",
                "choices": ["Issue the permit", choice]}
        with model_server(["A", "A", "G", "Y", "B", "Y", "A", "N", "Y"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"]), ("answered", choice))

    def test_omitted_quantity_with_a_governing_threshold_requires_a_stated_veto(self):
        rule = "Use the audited review for active permits with at least 12 documented usage units."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        statement = "The import omits the amount and duration of use."
        item = {**ITEM, "question": f"The permit is active. {statement} Which review is supported?",
                "choices": ["Audited review", "Ordinary review"]}
        for replies in (["A", "X", "M", "A", "Y", "X", "X"], ["X", "A", "Y", "A"]):
            with self.subTest(replies=replies), model_server(replies):
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["answer"], result["citations"]),
                             ("missing_detail", None, ["protocol"]))
            self.assertIn(statement, result["reason"])
            self.assertIn(rule, result["reason"])

    def test_quantitative_omission_does_not_cite_an_unrelated_threshold(self):
        rule = "Store a tank for at least 12 days in the equipment area."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        item = {**ITEM, "question": "The permit report omits the amount of use. Which permit review is supported?",
                "choices": ["Audited review", "Ordinary review"]}
        with model_server(["X", "X", "X"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))

    def test_known_quantity_can_establish_the_answer(self):
        rule = "Use the audited review for active permits with at least 12 documented usage units."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        item = {**ITEM, "question": "The permit is active and has 15 documented usage units. Which review is supported?",
                "choices": ["Audited review", "Ordinary review"]}
        with model_server(CONFIRMED):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("answered", "Audited review", ["protocol"]))

    def test_an_explicitly_conflicting_scope_still_vetoes_an_omitted_quantity(self):
        rule = "Use the audited review for active permits with at least 12 documented usage units."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        item = {**ITEM, "question": "The permit is inactive. The import omits the amount of use. Which review is supported?",
                "choices": ["Audited review", "Ordinary review"]}
        with model_server(["A", "X", "M", "A", "Y", "X", "A"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))

    def test_verbose_overview_cannot_crowd_out_a_sibling_eligibility_passage(self):
        rule = "Use the audited queue only if the clearance result is positive."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "text": " ".join(f"Overview item {i}." for i in range(27))},
            {**PRIMARY_PASSAGE, "id": "governing", "text": rule},
        ]}
        item = {**ITEM, "question": "The clearance result hasn’t come back. Which queue applies?"}
        with model_server(["A", "B", "M"]) as requests:
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["citations"]), ("missing_detail", ["governing"]))
        self.assertIn(rule, requests[1][1]["messages"][1]["content"])

    def test_age_coverage_cannot_borrow_a_rule_from_a_different_edition(self):
        before = "For applicants ages 70 to 74, use the standard review queue."
        after = "For applicants age 75 and older, use the expedited review queue."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "text": before},
            {**PRIMARY_PASSAGE, "id": "past", "version": "v3", "text": after},
        ]}
        for choices in ([], ["Standard review queue", "Expedited review queue"]):
            item = {**ITEM, "question": "Age from 74 to 75. Which queue?", "choices": choices}
            with self.subTest(choices=choices), model_server(["A"]) as requests:
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["citations"]), ("insufficient_evidence", ["protocol"]))
            self.assertNotIn(after, result["reason"])
            self.assertEqual(len(requests), 1)

    def test_acceptance_attests_both_age_coverage_and_eligibility_in_each_format(self):
        age_rule_text = "For applicants age under 75, use the standard review queue."
        extra = "Use the standard review queue for applicants with valid intake clearance."
        packet = {**EVIDENCE, "passages": [
            {**PRIMARY_PASSAGE, "text": age_rule_text},
            {**PRIMARY_PASSAGE, "id": "clearance", "section": "Eligibility", "text": extra},
        ]}
        for choices, replies in (
            (["Standard review queue", "Expedited review queue"], ["A", "B", "G", "Y", "B", "A", "N", "Y"]),
            ([], ["A", "B", "G", "Standard review queue", "Use the standard review queue.", "Y", "A"]),
        ):
            item = {**ITEM, "question": "Age from 72 to 74. Intake clearance is valid; the desk number is missing. Which queue?",
                    "choices": choices}
            with self.subTest(choices=choices), model_server(replies) as requests:
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["citations"]), ("answered", ["protocol", "clearance"]))
            self.assertEqual(result["reason"], f"{age_rule_text}\n{extra}")
            if choices:
                critic = requests[-2][1]["messages"][1]["content"]
                self.assertIn("Other sources: " + json.dumps({"A": age_rule_text}), critic)

    def test_descriptive_excerpt_cannot_establish_a_missing_prerequisite(self):
        overview = "The intake form lists the green stamp and the violet tray."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": overview}]}
        for choices, replies in (([], ["MISSING", "MISSING"]), (["Violet", "Amber"], ["X", "M"])):
            item = {**ITEM, "question": "A specimen has a green stamp. Which tray applies?", "choices": choices}
            with self.subTest(choices=choices), model_server(replies) as requests:
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["citations"]), ("insufficient_evidence", []))
            self.assertEqual(len(requests), 2)

    def test_short_answer_range_and_unknown_age_both_stop_on_distinct_policies(self):
        before = "For applicants age under 75, use the standard review queue."
        after = "For applicants age 75 and older, use the expedited review queue."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": f"{before} {after}"}]}
        for question in ("Age from 74 to 75. Which queue?", "The applicant's confirmed age is unknown. Which queue?"):
            with self.subTest(question=question), model_server(["A", "D"]):
                result = solve_current({**ITEM, "question": question, "choices": []}, packet)
            self.assertEqual((result["status"], result["answer"]), ("missing_detail", None))
            self.assertTrue(result["reason"].endswith(f"{before}\n{after}"))

    def test_range_wholly_in_one_group_keeps_normal_answer_verification(self):
        before = "For applicants age under 75, use the standard review queue."
        after = "For applicants age 75 and older, use the expedited review queue."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": f"{before} {after}"}]}
        for bounds, answer, rule, replies in (
            ("72 to 74", "Standard review queue", before, ["A", "Y", "B", "A", "N", "Y"]),
            ("75 to 78", "Expedited review queue", after, ["A", "Y", "A", "B", "N", "Z"]),
        ):
            item = {**ITEM, "question": f"Age from {bounds}. Which queue?",
                    "choices": ["Standard review queue", "Expedited review queue"]}
            with self.subTest(bounds=bounds), model_server(replies):
                result = solve_current(item, packet)
            self.assertEqual((result["status"], result["answer"], result["reason"]), ("answered", answer, rule))

    def test_same_recommendation_across_age_groups_does_not_manufacture_a_split(self):
        before = "For applicants ages 50 to 74, use the standard review queue."
        after = "For applicants age 75 and older, use the standard review queue."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": f"{before} {after}"}]}
        item = {**ITEM, "question": "Age from 74 to 75. Which queue?", "choices": []}
        with model_server(["A", "Use the standard review queue.", "The standard review queue.", "Y", "A"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["reason"]),
                         ("answered", "Use the standard review queue.", f"{before}\n{after}"))

    def test_closed_elapsed_threshold_can_establish_that_an_action_is_not_due(self):
        rule = "For eligible operators, renew the permit once the latest inspection is at least ten years old."
        item = {**ITEM, "question": "An eligible operator had the latest inspection seven years ago. Is renewal required today?",
                "choices": ["Perform renewal now", "No renewal due today"]}
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        with model_server(["A", "A", "N", "Y", "A", "B", "N", "Z"]) as requests:
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["reason"], result["citations"]),
                         ("answered", "No renewal due today", rule, ["protocol"]))
        self.assertTrue(any("7 years is less than 10 years" in request["messages"][1]["content"]
                            for _, request in requests))

    def test_prior_action_option_does_not_overstate_general_rule_for_unknown_history(self):
        rule = "Issue an appropriate operator permit for applicants with unknown permit history."
        item = {**ITEM, "question": "The applicant's prior permit history is unknown. What applies today?",
                "choices": ["Renew the permit", "Wait indefinitely"]}
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        with model_server(CONFIRMED):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("unsupported_option", None, ["protocol"]))
        self.assertIn(rule, result["reason"])
        self.assertIn("Renew the permit", result["reason"])

    def test_production_open_answer_attests_a_paraphrase_to_the_exact_witness(self):
        item = {**ITEM, "choices": []}
        with model_server(["Use the amber marker.", "Assign amber.", "Y", "A"]) as requests:
            result = solve_current(item, EVIDENCE)
        self.assertEqual((result["status"], result["answer"], result["reason"], result["citations"]),
                         ("answered", "Use the amber marker.", RULE, ["protocol"]))
        blind = requests[1][1]["messages"][1]["content"]
        self.assertNotIn("Use the amber marker.", blind)
        self.assertEqual(result["metrics"]["stages"][-1]["span_ids"], ["w1"])

    def test_production_open_answer_rejects_nonequivalent_or_ungrounded_candidates(self):
        for replies, status in ((["Amber", "Green", "N"], "verifier_disagreement"),
                                (["Amber", "Amber", "Y", "X"], "unsupported_citation")):
            with self.subTest(status=status), model_server(replies):
                result = solve_current({**ITEM, "choices": []}, EVIDENCE)
            self.assertEqual((result["status"], result["answer"], result["citations"]), (status, None, []))

    def test_production_open_answer_stops_on_missing_or_unrelated_evidence(self):
        for replies, status, citations in ((["MISSING", "MISSING", "A", "Y"], "missing_detail", ["protocol"]),
                                           (["MISSING", "MISSING", "A", "N"], "insufficient_evidence", []),
                                           (["UNSUPPORTED", "UNSUPPORTED", "X"], "insufficient_evidence", [])):
            with self.subTest(status=status), model_server(replies):
                result = solve_current({**ITEM, "choices": []}, EVIDENCE)
            self.assertEqual((result["status"], result["answer"], result["citations"]), (status, None, citations))

    def test_production_open_conflict_reports_both_exact_witnesses(self):
        counter = "When the fixture flag is active, the simulator assigns the green marker."
        packet = {**EVIDENCE, "passages": [PRIMARY_PASSAGE, {**PRIMARY_PASSAGE, "id": "counter", "text": counter}]}
        with model_server(["CONFLICT", "CONFLICT", "A", "B"]):
            result = solve_current({**ITEM, "choices": []}, packet)
        self.assertEqual((result["status"], result["answer"], result["reason"], result["citations"]),
                         ("conflicting_guidance", None, f"{RULE}\n{counter}", ["protocol", "counter"]))
        self.assertEqual(result["metrics"]["stages"][-1]["span_ids"], ["w1", "w2"])

    def test_multiple_choice_uses_a_blind_single_letter_evidence_path(self):
        with model_server(CONFIRMED) as requests:
            result = solve_current(ITEM, EVIDENCE)

        self.assertEqual((result["status"], result["answer"], result["reason"], result["citations"]),
                         ("answered", "Amber", RULE, ["protocol"]))
        slots = [request["messages"][1]["content"] for _, request in requests]
        self.assertNotIn("Amber", slots[0])
        self.assertNotIn("Amber", slots[1])
        self.assertNotIn("Proposed answer", slots[4])
        self.assertIn('"A": "Green"', slots[4])
        self.assertIn("Proposed answer: Amber", slots[5])
        self.assertNotIn("Proposed answer", slots[6])
        self.assertIn('"Z": "Amber"', slots[6])
        self.assertEqual(result["metrics"]["stages"][-1]["status"], "confirmed")
        self.assertTrue(all("response_format" not in request for _, request in requests))

    def test_canonical_choice_order_is_invariant_to_paste_order_and_other_items(self):
        original = {**ITEM, "choices": ["Amber.", "Green"]}
        reversed_item = {**original, "choices": ["Green", "Amber."]}
        other = {**ITEM, "id": "other", "question": "Which marker did the earlier test pick?"}
        with model_server(CONFIRMED) as standalone:
            baseline = solve_current(original, EVIDENCE)
        with model_server(CONFIRMED + ("X", "X") + CONFIRMED) as batch:
            first = solve_current(reversed_item, EVIDENCE)
            solve_current(other, EVIDENCE)
            last = solve_current(original, EVIDENCE)
        self.assertEqual(standalone, batch[:len(CONFIRMED)])
        self.assertEqual(standalone, batch[-len(CONFIRMED):])
        self.assertEqual([value["answer"] for value in (baseline, first, last)], ["Amber."] * 3)
        self.assertEqual(reversed_item["choices"], ["Green", "Amber."])

    def test_permutation_disagreement_overrides_proposal_blind_reader_and_critic(self):
        for reply in ("Y", "X"):
            with self.subTest(reply=reply), model_server(CONFIRMED[:-1] + (reply,)):
                result = solve_current(ITEM, EVIDENCE)
            self.assertEqual((result["status"], result["answer"]), ("permutation_disagreement", None))
            self.assertEqual(result["metrics"]["stages"][-1]["stage"], "permutation_verifier")
            self.assertEqual(result["metrics"]["stages"][-1]["status"], "permutation_disagreement")

    def test_position_dependent_options_stop_before_contacting_model(self):
        fixtures = [
            {**ITEM, "choices": ["Amber", "Green", "All of the above"]},
            {**ITEM, "choices": ["None of the above", "Amber", "Green"]},
            {**ITEM, "choices": ["Amber", "Green", "Both A and B"]},
            {**ITEM, "choices": ["Amber", "Green", "The first two choices"]},
            {**ITEM, "question": "If option A was never used, which marker applies?"},
            {**ITEM, "choices": ["A) Amber", "B) Green"]},
        ]
        for item in fixtures:
            with self.subTest(item=item), model_server([]) as requests:
                result = solve_current(item, EVIDENCE)
            self.assertEqual((result["status"], result["answer"]), ("position_dependent_choices", None))
            self.assertEqual(requests, [])

    def test_multiple_choice_stops_when_independent_gate_finds_an_exception(self):
        with model_server(["A", "A", "Y", "A", "B", "Y", "N"]):
            result = solve_current(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("distractor_conflict", None))

    def test_critic_veto_can_confirm_an_exact_missing_prerequisite(self):
        ambiguous = {**ITEM, "question": "Which marker does the fixture assign?"}
        with model_server(["A", "A", "Y", "A", "B", "Y", "Y"]):
            result = solve_current(ambiguous, EVIDENCE, clarify_missing_detail=True)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["protocol"]))
        self.assertTrue(result["reason"].endswith(RULE))

    def test_multiple_choice_rejects_visible_explanation_around_letter(self):
        with model_server(["Based on the rule, A"] * 2) as requests:
            result = solve_current(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("invalid_model_response", None))
        self.assertEqual(len(requests), 2)

    def test_retries_malformed_source_once_then_uses_existing_answer_gates(self):
        with model_server(("Based on the rule, A", *CONFIRMED)):
            result = solve_current(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("answered", "Amber"))

    def test_omitted_dimension_requires_the_cutoff_in_the_displayed_quote(self):
        question = "A gauge reads 14 percent higher. The absolute change in milliliters is not reported. Does the gauge meet the criterion?"
        caption = "Units aged ≥18 years require measurements before and after activation."
        rule = "Qualifying gauges increase by 200 mL or more."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": caption + "\n\n" + rule}]}
        with model_server(["A", "A", "U", "A", "Y", "A"]):
            result = solve_current({**ITEM, "question": question}, packet)
        self.assertEqual(result["status"], "missing_detail")
        self.assertTrue(result["reason"].endswith(rule), result["reason"])

    def test_procedure_without_measurement_cutoff_cannot_explain_the_stop(self):
        question = "A gauge reads 14 percent higher. The volume gain in mL is not reported. Does it meet the criterion?"
        caption = "Units aged ≥18 years require measurements before and after activation."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": caption}]}
        with model_server(["A", "A", "U"]):
            result = solve_current({**ITEM, "question": question}, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]), ("insufficient_evidence", None, []))

    def test_multiple_choice_classifies_a_missing_fact_after_witness_lookup_fails(self):
        with model_server(["A", "X", "M", "A", "Y"]) as requests:
            result = solve_current(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("missing_detail", None))
        self.assertEqual((result["reason"], result["citations"]), (RULE, ["protocol"]))
        self.assertEqual(len(requests), 5)

    def test_unreported_joint_prerequisites_have_a_witness_on_default_route(self):
        rule = "Operators with a license and five years of completed training use the senior queue."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        unknown = {**ITEM, "question": "The operator has given no details about licensing or training. Which queue is used?"}
        with model_server(["A", "X", "M", "A", "Y"]) as requests:
            result = solve_current(unknown, packet)
        self.assertEqual((result["status"], result["answer"], result["reason"], result["citations"]),
                         ("missing_detail", None, rule, ["protocol"]))
        self.assertIn("one or more values required together", requests[-1][1]["messages"][0]["content"])

    def test_missing_measurement_uses_the_selected_numeric_row_after_reader_abstains(self):
        omitted = "The log omits the volume change in mL."
        item = {**ITEM, "question": f"The gauge increased by 14 percent. {omitted} Does it meet the criterion?"}
        rule = "Bench units: gauge increases by ≥12 percent and by ≥200 mL."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        with model_server(["G", "A", "A", "X", "Y", "A"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]), ("missing_detail", None, ["protocol"]))
        self.assertIn(omitted, result["reason"])
        self.assertIn(rule, result["reason"])

    def test_irrelevant_missing_quantity_does_not_gain_a_numeric_citation(self):
        omitted = "The log omits the volume of the shipping carton."
        item = {**ITEM, "question": f"{omitted} Which calibration is required?"}
        rule = "Bench units: gauge increases by ≥12 percent and by ≥200 mL."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        with model_server(["G", "A", "A", "X", "N", "X"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]), ("insufficient_evidence", None, []))

    def test_explicit_omission_reports_the_actual_missing_detail_and_exact_rule(self):
        omitted = "The log omits the average daily output and number of production days."
        item = {**ITEM, "question": f"A line is running. {omitted} Which queue handles its output?"}
        rule = "Move a running line to senior review when its total production exceeds 200 pieces."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        with model_server(["G", "A", "X", "M", "A", "Y", "A"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["protocol"]))
        self.assertIn(omitted, result["reason"])
        self.assertTrue(result["reason"].endswith(rule))

    def test_explicit_omission_cannot_rescue_an_inapplicable_rule(self):
        item = {**ITEM, "question": "The line is shut down. The log omits its daily output. Which queue applies?"}
        rule = "Use the senior queue for a running line after its total production exceeds 200 pieces."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": rule}]}
        with model_server(["G", "A", "X", "M", "A", "Y", "X"]):
            result = solve_current(item, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("insufficient_evidence", None, []))

    def test_unproven_missing_classification_turns_into_insufficient_evidence(self):
        for witness_steps in (["X"], ["A", "N"]):
            with self.subTest(witness_steps=witness_steps), model_server(["A", "X", "M", *witness_steps]):
                result = solve_current(ITEM, EVIDENCE)
            self.assertEqual((result["status"], result["answer"], result["citations"]),
                             ("insufficient_evidence", None, []))

    def test_conditional_witness_with_an_unknown_prerequisite_stops_before_either_reader(self):
        ambiguous = {**ITEM, "question": "Which marker does the fixture assign?"}
        with model_server(["A", "A", "U", "Y"]) as requests:
            result = solve_current(ambiguous, EVIDENCE, clarify_missing_detail=True)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["protocol"]))
        self.assertTrue(result["reason"].endswith(RULE))
        self.assertEqual(result["metrics"]["stages"][-1]["stage"], "missing_fact_verifier")
        self.assertEqual(len(requests), 4)

    def test_conditional_witness_with_a_contradicted_prerequisite_stops_safely(self):
        with model_server(["A", "A", "N"]) as requests:
            result = solve_current(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("insufficient_evidence", None))
        self.assertEqual(len(requests), 3)

    def test_numeric_comparison_facts_expand_all_reader_contexts(self):
        context = f"{RULE} The fixture limit is 28 centimeters."
        packet = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": context}]}
        comparisons = ["30 centimeters is above 28 centimeters."]
        with (model_server(CONFIRMED) as requests,
              patch("practice_solver.comparisons", return_value=comparisons)):
            result = solve_current(ITEM, packet)
        self.assertEqual(result["status"], "answered")
        for _, request in requests[2:]:
            content = request["messages"][1]["content"]
            self.assertIn(context, content)
            self.assertIn(comparisons[0], content)

    def test_population_rows_in_a_plain_text_table_are_distinct_verbatim_witnesses(self):
        adult = "Adults: the increase must be at least 18 units."
        child = "Children: use at least 11 percent of the predicted value."
        text = f"Change after the fixture challenge\n{adult}\n{child}"
        packet = parse_packet(ITEM, {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": text}]})
        self.assertEqual([quote for _, quote in packet.spans.values()], text.splitlines())

    def test_table_row_witness_retains_multiple_sentences_and_final_cell(self):
        header = "Population | Recommendation | Grade"
        first = "Registered operators | Sort the sample at intake. See the routing note for exceptions. | Amber"
        other = "Visiting operators | Sort the sample at the remote desk. Attempt to record access. | Green"
        text = f"{header}\n| --- | --- | --- |\n{first}\n{other}"
        evidence = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": text}]}
        packet = parse_packet(ITEM, evidence)
        self.assertEqual(list(packet.spans.values()), [("protocol", first), ("protocol", other)])

        with model_server(["A", "A", "A", "B", "N", "Z"]) as requests:
            result = solve_current(ITEM, evidence)
        self.assertEqual((result["status"], result["answer"], result["reason"]), ("answered", "Amber", first))
        for _, request in requests[2:]:
            self.assertIn(header, request["messages"][1]["content"])
            self.assertIn(first, request["messages"][1]["content"])

    def test_verified_age_row_elides_only_the_model_witness_selector(self):
        row = "Operators aged 40 to 49 years | Use the intake protocol. See the exceptions handbook. | A"
        item = {**ITEM, "question": "Which grade is in the row for a 45-year-old operator?", "choices": ["Grade A", "Grade B"]}
        evidence = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": row, "table_header": GRADE_HEADER}]}
        with model_server(["A", "Y", "A", "B", "N", "Z"]) as requests:
            result = solve_current(item, evidence)
        self.assertEqual((result["status"], result["answer"], result["reason"], result["citations"]),
                         ("answered", "Grade A", row, ["protocol"]))
        self.assertEqual(result["metrics"]["stages"][1]["status"], "verified_age_row")
        self.assertEqual(result["metrics"]["stages"][-1]["status"], "confirmed")
        for _, request in requests[1:]:
            content = request["messages"][1]["content"]
            self.assertIn(f"Table header: {GRADE_HEADER}", content)
            self.assertIn(row, content)

    def test_proven_age_does_not_bypass_other_population_requirements(self):
        row = "Operators aged 40 to 49 years with a valid license | Use intake protocol. | A"
        item = {**ITEM, "question": "Which grade applies to a 45-year-old operator without a license?", "choices": ["Grade A", "Grade B"]}
        evidence = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": row, "table_header": GRADE_HEADER}]}
        with model_server(["A", "N"]) as requests:
            result = solve_current(item, evidence)
        self.assertEqual((result["status"], result["answer"], result["citations"]), ("insufficient_evidence", None, []))
        self.assertEqual(len(requests), 2)

    def test_missing_mismatched_or_ambiguous_age_row_stops_without_answering(self):
        first = "Operators aged 40 to 49 years | Use the intake protocol. | A"
        overlap = "Operators aged 41 to 47 years | Use the fallback protocol. | B"
        cases = [("A 51-year-old operator?", first, []), ("An operator whose age is unstated?", first, ["A"]),
                 ("A 45-year-old operator?", f"{first}\n{overlap}", ["A"])]
        for question, text, replies in cases:
            item = {**ITEM, "question": question, "choices": ["Grade A", "Grade B"]}
            evidence = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": text, "table_header": GRADE_HEADER}]}
            with self.subTest(question=question), model_server(replies) as requests:
                result = solve_current(item, evidence)
            self.assertEqual((result["status"], result["answer"], result["citations"]), ("insufficient_evidence", None, []))
            self.assertEqual(len(requests), len(replies))

    def test_oversized_table_row_is_never_split_into_a_witness(self):
        text = "Population | Recommendation | Grade\nRegistry staff | " + ("Long condition. " * 50) + "| Amber"
        evidence = {**EVIDENCE, "passages": [{**PRIMARY_PASSAGE, "text": text}]}
        with model_server([]) as requests:
            result = solve_current(ITEM, evidence)
        self.assertEqual((result["status"], result["answer"]), ("locator_only", None))
        self.assertEqual(requests, [])

    def test_opt_in_clarification_links_to_the_exact_missing_condition(self):
        ambiguous = {**ITEM, "question": "Which marker does the fixture assign?"}
        with model_server(["A", "X", "M", "A", "Y"]) as requests:
            result = solve_current(ambiguous, EVIDENCE, clarify_missing_detail=True)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("missing_detail", None, ["protocol"]))
        self.assertTrue(result["reason"].endswith(RULE))
        self.assertEqual(result["metrics"]["stages"][-1]["stage"], "missing_fact_verifier")
        self.assertEqual(len(requests), 5)

    def test_unverified_clarification_cannot_claim_a_missing_fact(self):
        ambiguous = {**ITEM, "question": "Which marker does the fixture assign?"}
        for invalid_witness in ("X", "W", "The missing condition is blue."):
            with self.subTest(witness=invalid_witness), model_server(["A", "X", "M", invalid_witness]):
                result = solve_current(ambiguous, EVIDENCE, clarify_missing_detail=True)
            self.assertEqual((result["status"], result["answer"], result["citations"]),
                             ("insufficient_evidence", None, []))

    def test_answers_with_confirmed_primary_source_support(self):
        with model_server([proposal(), proposal(), proposal()]) as requests:
            result = solve(ITEM, EVIDENCE)

        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["answer"], "Amber")
        self.assertEqual(result["reason"], RULE)
        self.assertEqual(result["citations"], ["protocol"])
        self.assertEqual(result["metrics"]["source_versions"], {"protocol": "v4"})
        self.assertEqual(len(requests), 3)
        self.assertTrue(all(path == "/v1/chat/completions" for path, _ in requests))
        self.assertTrue(all(request["model"] == "openai/gpt-oss-20b" for _, request in requests))

    def test_retrieval_failures_keep_their_names_without_contacting_model(self):
        for status in ("locator_only", "access_failure", "no_match"):
            with self.subTest(status=status), patch.dict("os.environ", {"PRACTICE_SOLVER_PORT": "invalid"}):
                result = solve(ITEM, {"status": status, "passages": []})
                self.assertEqual((result["status"], result["answer"]), (status, None))
                self.assertEqual(result["metrics"]["stages"], [])

    def test_rejects_the_right_id_with_a_fabricated_witness(self):
        with model_server([proposal(span="w99")]):
            result = solve(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("unsupported_citation", None, []))

    def test_a_locator_cannot_be_cited_alongside_a_primary_witness(self):
        locator = {**PRIMARY_PASSAGE, "id": "locator", "primary": False}
        packet = {**EVIDENCE, "passages": [PRIMARY_PASSAGE, locator]}
        with model_server([{**proposal(), "support_b": "w2"}]):
            result = solve(ITEM, packet)
        self.assertEqual((result["status"], result["answer"], result["citations"]),
                         ("unsupported_citation", None, []))

    def test_abstention_can_leave_both_witnesses_empty(self):
        with model_server([proposal(answer="", status="missing_detail", span="")]) as requests:
            result = solve(ITEM, EVIDENCE)
        schema = requests[0][1]["response_format"]["json_schema"]["schema"]
        self.assertIn("", schema["properties"]["support_a"]["enum"])
        self.assertEqual((result["status"], result["answer"], result["citations"]), ("missing_detail", None, []))

    def test_blind_disagreement_stops_without_passing_the_candidate_to_the_reader(self):
        with model_server([proposal(), proposal(answer="c2")]) as requests:
            result = solve(ITEM, EVIDENCE)
        blind_payload = json.loads(requests[1][1]["messages"][1]["content"])
        self.assertNotIn("proposed_answer", blind_payload)
        self.assertEqual([choice["id"] for choice in blind_payload["choices"]], ["c2", "c1"])
        self.assertEqual((result["status"], result["answer"]), ("verifier_disagreement", None))

    def test_critic_can_veto_a_consensus(self):
        with model_server([proposal(), proposal(), proposal(answer="c2")]) as requests:
            result = solve(ITEM, EVIDENCE)
        critic_payload = json.loads(requests[2][1]["messages"][1]["content"])
        self.assertEqual(critic_payload["proposed_answer"], "c1")
        self.assertEqual((result["status"], result["answer"]), ("distractor_conflict", None))

    def test_insufficiency_conflict_and_missing_detail_are_distinct(self):
        for status in ("clinical_insufficient_evidence", "conflicting_guidance", "missing_detail"):
            with self.subTest(status=status), model_server([proposal(answer="", status=status)]):
                result = solve(ITEM, EVIDENCE)
                self.assertEqual((result["status"], result["answer"]), (status, None))

    def test_short_answer_without_options_uses_same_verification(self):
        with model_server([proposal(answer="Amber marker"), proposal(answer="amber marker."),
                           proposal(answer="Amber  marker")]):
            result = solve({**ITEM, "choices": []}, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("answered", "Amber marker"))

    def test_model_response_identity_cannot_silently_change(self):
        with model_server([proposal()], model="alternate-model") as requests:
            result = solve(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("local_model_error", None))
        self.assertEqual(len(requests), 1)

    def test_only_one_retry_is_allowed_for_malformed_structure(self):
        with model_server([{"reason": "partial"}, {"reason": "still partial"}]) as requests:
            result = solve(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("invalid_model_response", None))
        self.assertEqual(len(requests), 2)
        self.assertEqual(result["metrics"]["stages"][0]["attempts"], 2)

    def test_standalone_decision_line_can_recover_a_malformed_stage(self):
        with model_server([{"bad": "schema"}, "DECISION answered|c1|w1|", proposal(), proposal()]) as requests:
            result = solve(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("answered", "Amber"))
        self.assertNotIn("response_format", requests[1][1])

    def test_discussion_containing_a_decision_line_is_not_accepted(self):
        with model_server([{"bad": "schema"}, "I am considering:\nDECISION answered|c1|w1|"]):
            result = solve(ITEM, EVIDENCE)
        self.assertEqual((result["status"], result["answer"]), ("invalid_model_response", None))
