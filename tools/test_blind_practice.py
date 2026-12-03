from contextlib import closing
import json
import sqlite3
from pathlib import Path
import tempfile
import unittest

from artifact_lock import ArtifactBusy, hold
import artifact_lock_test_support  # noqa: F401
import blind_practice as bp


class PracticeBatch(unittest.TestCase):
    def test_paste_preserves_item_boundaries(self):
        items = bp.parse_items("1. Select a marker.\nA) Circle\nB) Triangle\n2. Name the source.")
        self.assertEqual(items, [
            {"id": "1", "question": "Select a marker.", "choices": ["Circle", "Triangle"]},
            {"id": "2", "question": "Name the source.", "choices": []},
        ])

    def test_accepts_question_labels_and_equivalent_json_ids(self):
        text = bp.parse_items("Question 12: What is the source?\nQ13) Which marker?")
        structured = bp.parse_items('[{"id":12,"question":"What is the source?"},'
                                    '{"id":"13","question":"Which marker?"}]')
        self.assertEqual(text, structured)

    def test_no_key_or_duplicate_item_enters_batch(self):
        for raw in ['[{"id":"x","question":"Q","key":"A"}]', '1. First\n1. Duplicate']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                bp.parse_items(raw)

    def test_rejects_appended_keys_in_both_input_formats(self):
        for raw in ("1. Select one?\nA) One\nB) Two\nKey: B",
                    '[{"id":"1","question":"Which?\\nAnswer: B"}]'):
            with self.assertRaisesRegex(ValueError, "keys"):
                bp.parse_items(raw)

    def test_marked_choices_are_rejected_without_saving(self):
        with self.assertRaisesRegex(ValueError, "marked correct"):
            bp.parse_items("1. What color?\nA) Amber (correct)\nB) Blue")

    def test_interruption_resume_and_recheck(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.db"
            items = bp.parse_items("1. First\n2. Second")
            passage = dict(id="S1", title="Manual", section="Table 3", url="https://example.org/",
                           text="The marker is blue.", primary=True)
            def retrieve(q, src):
                return {"status": "primary_evidence", "passages": [passage]}
            def solve(item, evidence):
                if item["id"] == "2":
                    raise KeyboardInterrupt()
                return {"status": "answered", "answer": "blue", "reason": "Marker color",
                        "citations": ["S1"]}
            with self.assertRaises(KeyboardInterrupt):
                bp.run(path, items, None, (), retrieve, solve)
            result = bp.report(path)
            self.assertEqual((result["answered"], result["pending"]), (1, 1))
            def unresolved(item, evidence):
                self.assertEqual(item["id"], "2")
                return dict(status="missing_detail", answer=None, reason="Which setting?", citations=[])
            result = bp.run(path, items, None, (), retrieve, unresolved)
            self.assertEqual((result["answered"], result["unresolved"]), (1, 1))
            self.assertEqual(result["items"][0]["citations"][0]["section"], "Table 3")
            result = bp.run(path, items, None, ["1"], retrieve, solve, pending_only=True)
            self.assertEqual([r["attempts"] for r in result["items"]], [2, 1])
            with self.assertRaises(ValueError):
                bp.run(path, bp.parse_items("1. Different"), None, (), retrieve, solve)

    def test_unobserved_citation_cannot_be_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = bp.run(Path(tmp)/"run.db", bp.parse_items("1. Question"), None, (),
                            lambda q,s: {"status":"no_match","passages":[]},
                            lambda i,e: {"status":"answered","answer":"yes","reason":"r","citations":["X"]})
            self.assertEqual(result["answered"], 0)
            self.assertIsNone(result["items"][0]["answer"])

    def test_official_locator_stays_separate_in_saved_report_and_review(self):
        locator = {"id": "official", "title": "Official specimen guide", "section": "Intake",
                   "url": "https://example.org/specimen", "access": "Open Intake in the publisher's guide."}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "run.db"
            saved = bp.run(path, bp.parse_items("1. Where does the specimen go?"), None, (),
                           lambda q, s: {"status": "locator_only", "passages": [], "locators": [locator]},
                           lambda i, e: {"status": "locator_only", "answer": None, "reason": "No primary passage."})
            report = bp.report(path)
        self.assertEqual(saved, report)
        self.assertEqual(report["items"][0]["citations"], [])
        self.assertEqual(bp.review_queue(report)["check_sources"][0]["locators"], [locator])
        visible = bp.render_summary(report)
        self.assertIn("Official source locator · Official specimen guide, Intake — https://example.org/specimen", visible)
        self.assertIn(locator["access"], visible)

    def test_default_inference_does_not_receive_local_or_official_locator_metadata(self):
        primary = {"id": "observed", "title": "Official specimen guide", "section": "Intake",
                   "url": "https://example.org/specimen", "text": "Use the violet tray.", "primary": True}
        local = {"id": "catalog", "title": "Coverage registry", "section": "Intake", "url": "", "primary": False}
        packet = {"status": "primary_evidence", "passages": [local, primary], "locators": [{"id": "official"}]}
        def solve(item, evidence):
            self.assertEqual(evidence["passages"], [primary])
            self.assertNotIn("locators", evidence)
            return {"status": "answered", "answer": "Violet tray", "reason": primary["text"], "citations": ["observed"]}
        with tempfile.TemporaryDirectory() as tmp:
            saved = bp.run(Path(tmp) / "run.db", bp.parse_items("1. Where does the specimen go?"), None, (),
                           lambda q, s: packet, solve)
        row, = saved["items"]
        self.assertEqual(row["answer"], "Violet tray")
        self.assertEqual([p["id"] for p in row["retrieved"]], ["catalog", "observed"])
        self.assertEqual([p["id"] for p in row["citations"]], ["observed"])

    def test_replay_only_when_the_source_packet_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ledger.db"
            root = Path(tmp) / "sources"
            items = bp.parse_items("1. Alpha\n2. Beta")
            editions = {"Alpha": "one", "Beta": "one"}
            def retrieve(question, source_root):
                self.assertEqual(source_root, root.resolve())
                p = dict(id=question, primary=True, text=editions[question], url="https://example.org",
                         title="Manual", section=question)
                return {"status": "primary_evidence", "passages": [p]}
            def solve(item, packet):
                p = packet["passages"][0]
                return dict(status="answered", answer=p["text"], reason="Edition marker", citations=[p["id"]])
            bp.run(db, items, root, (), retrieve, solve)
            editions["Beta"] = "two"
            result = bp.run(db, items, None, (), retrieve, solve, changed=True)
            self.assertEqual([r["answer"] for r in result["items"]], ["one","two"])
            self.assertEqual([r["attempts"] for r in result["items"]], [1,2])
            with closing(sqlite3.connect(db)) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM attempts").fetchone()[0], 3)

    def test_followup_cannot_promote_a_decision_relying_on_a_different_document(self):
        anchor = dict(id="anchor", primary=True, url="https://example.org/guide?edition=1",
                      version="1", title="Guide", section="Overview", text="See the routing rule.")
        other = {**anchor, "id": "other", "url": "https://example.org/guide?edition=2"}
        fresh = {**anchor, "id": "fresh", "section": "Routing", "text": "Use the violet tray for marked specimens."}
        packet = {"status": "primary_evidence", "passages": [anchor, other]}
        def solve(item, evidence):
            if len(evidence["passages"]) == 2:
                return {"status": "insufficient_evidence", "metrics": {"stages": [{"governing_source": "anchor"}]}}
            return {"status": "answered", "answer": "Violet tray", "citations": ["other", "fresh"]}
        result = bp.decide({"id": "1", "question": "Where does the specimen go?", "choices": []},
                           packet, None, solve, lambda *_: [fresh])
        self.assertEqual((result["status"], result["lookup"]["status"]), ("insufficient_evidence", "still_unresolved"))

    def test_one_lookup_can_change_a_decision_only_with_a_new_citation(self):
        old = dict(id="old", primary=True, url="https://example.org/guide", title="Guide",
                   version="1", section="Overview", text="Routing is described below.")
        new = dict(old, id="new", section="Routing", text="Use the violet tray.")
        packet = {"status": "primary_evidence", "passages": [old]}
        for cited_id, initial in (("old", "insufficient_evidence"), ("new", "insufficient_evidence"),
                                  ("new", "missing_detail")):
            with self.subTest(cited_id=cited_id, initial=initial), tempfile.TemporaryDirectory() as tmp:
                calls = []
                def retrieve(question, source_root):
                    return packet
                def lookup(question, observed, source_root, source_id):
                    self.assertEqual(observed, packet)
                    self.assertEqual(source_id, "old")
                    calls.append("lookup")
                    return [new]
                def solve(item, evidence):
                    calls.append("solve")
                    if evidence["passages"] == [old]:
                        return {"status": initial, "citations": ["old"]}
                    self.assertEqual(evidence["passages"], [old, new])
                    return {"status": "answered", "answer": "Violet tray", "citations": [cited_id]}

                db = Path(tmp) / "ledger.db"
                items = bp.parse_items("1. Where does the specimen go?")
                row, = bp.run(db, items, None, (), retrieve, solve, lookup=lookup)["items"]
                recovered = initial == "insufficient_evidence" and cited_id == "new"
                self.assertEqual(row["status"], "answered" if recovered else initial)
                if initial == "missing_detail":
                    self.assertNotIn("lookup", row)
                else:
                    self.assertEqual(row["lookup"]["status"], "recovered" if recovered else "still_unresolved")
                self.assertEqual(row["evidence_digest"], bp.packet_digest(packet))
                bp.run(db, items, None, (), retrieve, solve, changed=True, lookup=lookup)
                self.assertEqual(calls, ["solve"] if initial == "missing_detail" else ["solve", "lookup", "solve"])

    def test_concurrent_writer_leaves_the_ledger_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ledger.db"
            with hold(db, "already processing"), self.assertRaises(ArtifactBusy):
                bp.run(db, bp.parse_items("1. One"), None, (), None, None)
            self.assertFalse(db.exists())

    def test_an_unrelated_database_cannot_be_adopted(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "elsewhere.db"
            with closing(sqlite3.connect(db)) as conn:
                conn.execute("CREATE TABLE notes(body TEXT)")
            db.chmod(0o600)
            before = db.read_bytes()
            with self.assertRaises(ValueError):
                bp.run(db, bp.parse_items("1. One"), None, (), None, None)
            self.assertEqual(db.read_bytes(), before)

    def test_interrupted_estimate_resumes_the_same_saved_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ledger.db"
            items = bp.parse_items("1. Which marker?")
            def retrieve(*_):
                return {"status": "no_match", "passages": []}
            def solve(*_):
                return dict(status="no_match", answer=None, reason="No passage.", citations=[])
            def interrupt(*_):
                raise KeyboardInterrupt
            with self.assertRaises(KeyboardInterrupt):
                bp.run(db, items, None, (), retrieve, solve, estimate=interrupt)
            self.assertTrue(bp.report(db)["items"][0]["estimate_pending"])
            result = bp.run(db, items, None, (), retrieve, lambda *_: self.fail("Repeated verification"),
                            estimate=lambda *_: {"answer": "blue", "confidence": 30, "qualification": "Guess."})
            row, = result["items"]
            self.assertEqual(row["attempts"], 1)
            self.assertNotIn("estimate_pending", row)

    def test_score_keeps_the_key_unopened_until_the_estimate_finishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ledger.db"
            key = Path(tmp) / "unopened-key.json"
            items = bp.parse_items("1. Which color?\nA. blue\nB. red")

            def retrieve(*_):
                return {"status": "no_match", "passages": []}

            def solve(*_):
                return dict(status="no_match", answer=None, reason="No passage.", citations=[])

            def interrupt(*_):
                raise KeyboardInterrupt

            with self.assertRaises(KeyboardInterrupt):
                bp.run(db, items, None, (), retrieve, solve, estimate=interrupt)
            self.assertEqual(bp.report(db)["pending"], 0)
            with self.assertRaisesRegex(ValueError, "Finish the first pass before opening the answer key"):
                bp.score(db, key)

            bp.run(db, items, None, (), retrieve, solve,
                   estimate=lambda *_: {"answer": "blue", "confidence": 30, "qualification": "Guess."})
            key.write_text('{"1":"blue"}', encoding="utf-8")
            self.assertEqual(bp.score(db, key)["first"]["correct_provisional_guesses"], 1)

    def test_saved_guess_is_scored_separately_and_never_counted_as_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ledger.db"
            key = Path(tmp) / "key.json"
            key.write_text('{"1":"blue"}')
            items = bp.parse_items("1. Which tile?\nA. blue\nB. red")
            bp.run(db, items, None, (), lambda *_: {"status": "no_match", "passages": []},
                   lambda *_: dict(status="no_match", answer=None, reason="No passage.", citations=[]),
                   estimate=lambda *_: dict(answer="blue", confidence=40, qualification="Assuming a cool color."))
            self.assertEqual(bp.report(db)["items"][0]["estimate"]["confidence"], 40)
            for counts in bp.score(db, key).values():
                self.assertEqual((counts["answered"], counts["correct"]), (0, 0))
                self.assertEqual((counts["provisional_guesses"], counts["correct_provisional_guesses"]), (1, 1))

    def test_conditional_finding_is_not_an_option_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "ledger.db"
            key = Path(tmp) / "key.json"
            key.write_text('{"1":null}', encoding="utf-8")
            items = bp.parse_items("1. Which tile?\nA. blue\nB. red")
            bp.run(db, items, None, (), lambda *_: {"status": "no_match", "passages": []},
                   lambda *_: dict(status="missing_detail", answer=None, reason="The switch is unknown.", citations=[]),
                   estimate=lambda *_: dict(conditional_finding="Blue if the first switch was used.",
                                            qualification="The switch is not named.", confidence=69))
            for counts in bp.score(db, key).values():
                self.assertEqual(counts["provisional_guesses"], 0)
                self.assertEqual(counts["correct_provisional_guesses"], 0)
                self.assertEqual(counts["abstained_on_unanswerable"], 1)

    def test_score_keeps_the_first_prediction_separate_from_a_recheck(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = root / "ledger.db"
            key = root / "key.json"
            key.write_text(json.dumps({"1": "blue"}), encoding="utf-8")
            items = bp.parse_items("1. Which marker?")
            def retrieve(q, s):
                return dict(status="primary_evidence", passages=[dict(id="w", primary=True, text="blue")])
            def solve(i, e):
                return dict(status="answered", answer="red", reason="test", citations=["w"])
            bp.run(db, items, None, (), retrieve, solve)
            bp.run(db, items, None, ["1"], retrieve, lambda i,e: dict(solve(i,e), answer="blue"))
            result = bp.score(db, key)
            self.assertEqual(result["first"]["correct"], 0)
            self.assertEqual(result["latest"]["correct"], 1)
            self.assertEqual(result["first"]["answered"], 1)
            self.assertNotIn("provisional_guesses", result["latest"])
