"""Answer an authorized batch of original practice questions using isolated local reads."""

from __future__ import annotations

import argparse
import hashlib
import http.client
from contextlib import closing
from datetime import datetime, timezone
from functools import partial
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from uuid import uuid4

from artifact_lock import hold
from console_codec import require_python_floor, use_utf8
from repo_root import ensure_outside_checkout, output_root
from practice_strength import overstates_witness


KEY_LINE = re.compile(
    r"(?im)^\s*(?:#{1,6}\s+)?(?:\*{1,2})?(?:answer\s+key\b|"
    r"(?:correct\s+(?:answer|option)(?:\s+is)?|key|answer|rationale)\s*(?:\*{1,2})?\s*[:=])"
)


ANNOTATED_CHOICE = re.compile(r"(?:\(correct(?: answer)?\)|\[correct(?: answer)?\]|[✓✔✅])\s*$", re.I)
SOURCE_GAPS = {"no_match", "locator_only", "access_failure", "insufficient_evidence"}
DECLARED_LIMITS = (
    "A saved ledger result covers the supplied batch and locally available evidence.",
    "Independent local agreement and an exact citation are checks on the decision, not a guarantee that it is clinically correct.",
    "Score compares saved answers to a separately supplied key by exact text and cannot adjudicate equivalent short answers.",
)


def parse_items(raw):
    raw = raw.strip()
    if KEY_LINE.search(raw):
        raise ValueError("Remove answer keys and rationales before blind intake.")
    if raw.startswith(("[", "{")):
        rows = json.loads(raw)
    else:
        rows = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            if match := re.fullmatch(r"(?:Q(?:uestion)?\s*)?(\d+)[.):]\s+(.+)", line, re.I):
                rows.append({"id": match[1], "question": match[2], "choices": []})
            elif not rows:
                raise ValueError("Start each question with a number and a period.")
            elif match := re.fullmatch(r"([A-Za-z])[.)]\s+(.+)", line):
                choices = rows[-1]["choices"]
                if ord(match[1].upper()) != ord("A") + len(choices):
                    raise ValueError("Use consecutive A, B, C labels for choices.")
                choices.append(match[2])
            elif rows[-1]["choices"]:
                rows[-1]["choices"][-1] += " " + line
            else:
                rows[-1]["question"] += " " + line
    if not isinstance(rows, list) or not rows:
        raise ValueError("Supply a nonempty question list.")
    seen = set()
    result = []
    for row in rows:
        if not isinstance(row, dict) or row.keys() - {"id", "question", "choices"}:
            raise ValueError("Each input row accepts only id, question and choices. Keep keys separate.")
        key = row.get("id")
        if type(key) is int and key >= 0:
            key = str(key)
        if not isinstance(key, str) or not re.fullmatch(r"[\w.-]{1,100}", key) or key in seen:
            raise ValueError("Each question needs a distinct stable ID.")
        seen.add(key)
        question = row.get("question")
        choices = row.get("choices", [])
        if not isinstance(question, str) or not question.strip() or len(question) > 8000:
            raise ValueError(f"Invalid or oversized question for {key}.")
        if (not isinstance(choices, list) or len(choices) == 1 or len(choices) > 12
                or any(not isinstance(c, str) or not c.strip() or len(c) > 1000 for c in choices)):
            raise ValueError(f"Invalid answer choices for {key}.")
        if any(KEY_LINE.search(text) for text in (question, *choices)):
            raise ValueError("Remove answer keys and rationales before blind intake.")
        if any(ANNOTATED_CHOICE.search(c) for c in choices):
            raise ValueError("Remove marked correct choices before blind intake.")
        choices = [c.strip() for c in choices]
        if len({c.casefold() for c in choices}) != len(choices):
            raise ValueError(f"Duplicate answer choices for {key}.")
        result.append({"id": key, "question": question.strip(), "choices": choices})
    return result


def ledger_path(path):
    path = path.expanduser().resolve()
    if path.is_relative_to(output_root().resolve()):
        return path
    return ensure_outside_checkout(path, detail="Practice records belong in private output.")


def report(path):
    path = ledger_path(path)
    if not path.is_file():
        raise ValueError("Practice ledger does not exist.")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("""
            SELECT item, result, (SELECT count(*) FROM attempts a WHERE a.id=q.id)
            FROM questions q LEFT JOIN attempts last ON last.seq=q.latest ORDER BY q.rowid
        """).fetchall()
    items = []
    for item, result, attempts in rows:
        saved = json.loads(result) if result else dict(status="pending", answer=None, citations=[])
        items.append({**json.loads(item), **saved, "attempts": attempts})
    answered = sum(i["status"] == "answered" for i in items)
    pending = sum(i["status"] == "pending" for i in items)
    return dict(ledger=str(path), total=len(items), answered=answered, pending=pending,
                unresolved=len(items)-answered-pending, items=items)


def score(path, key_file):
    saved = report(path)
    if saved["pending"] or not saved["total"] or any(item.get("estimate_pending") for item in saved["items"]):
        raise ValueError("Finish the first pass before opening the answer key.")
    keys = json.loads(key_file.read_text(encoding="utf-8-sig"))
    ids = {item["id"] for item in saved["items"]}
    if not isinstance(keys, dict) or keys.keys() != ids:
        raise ValueError("The key must contain exactly one entry per saved question ID.")
    for item in saved["items"]:
        expected = keys[item["id"]]
        if expected is not None and (
            not isinstance(expected, str) or not expected.strip()
            or (item["choices"] and expected not in item["choices"])
        ):
            raise ValueError("Use the full expected answer text or null for an unanswerable item.")
    path = ledger_path(path)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        first = db.execute("""
            SELECT a.id, a.result FROM attempts a
            JOIN (SELECT id,min(seq) AS seq FROM attempts GROUP BY id) f ON a.seq=f.seq
        """).fetchall()
    first_predictions = [{**json.loads(result), "id": key} for key, result in first]

    def metrics(items):
        answered = [i for i in items if i["status"] == "answered"]
        correct = sum(i["answer"] == keys[i["id"]] for i in answered)
        metrics = {"total": len(items), "answered": len(answered), "correct": correct,
                "wrong_answers": len(answered) - correct, "coverage": len(answered) / len(items),
                "accuracy_among_answered": correct / len(answered) if answered else None,
                "missed_answerable": sum(i["status"] != "answered" and keys[i["id"]] is not None for i in items),
                "abstained_on_unanswerable": sum(i["status"] != "answered" and keys[i["id"]] is None for i in items)}

        guesses = [i for i in items if i.get("estimate", {}).get("answer") and i["status"] != "answered"]
        if any("estimate" in i for i in items):
            metrics["provisional_guesses"] = len(guesses)
            metrics["correct_provisional_guesses"] = sum(i["estimate"]["answer"] == keys[i["id"]] for i in guesses)
        return metrics

    return {"first": metrics(first_predictions), "latest": metrics(saved["items"])}


def packet_digest(packet):
    observed = json.dumps(packet, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(observed.encode()).hexdigest()


def checked_result(item, packet, decision):
    passages = {p["id"]: p for p in packet["passages"] if p["primary"]}
    ids = decision.get("citations", [])
    result = {k: decision[k] for k in ("status", "answer", "reason", "metrics") if k in decision}
    missing = decision.get("decisive_missing_fact")
    if (result["status"] == "missing_detail" and item["choices"] and isinstance(missing, str)
            and 0 < len(missing) <= 450 and missing in item["question"]):
        result["decisive_missing_fact"] = missing
    if result["status"] == "answered" and (
        decision.get("id", item["id"]) != item["id"]
        or not isinstance(ids, list) or not ids or any(i not in passages for i in ids)
        or not result.get("answer") or (item["choices"] and result["answer"] not in item["choices"])
    ):
        result = dict(status="unverified_answer", reason="Answer or citation failed validation.")
    if result["status"] == "answered" and item["choices"] and overstates_witness(
        item["question"], result["answer"], result.get("reason", "")
    ):
        result["status"] = "strength_mismatch"
        result["reason"] = "The proposed option is stronger than the cited rule. Review its recommendation strength."
    if result["status"] != "answered":
        result["answer"] = None
        ids = [i for i in ids if i in passages] if isinstance(ids, list) else []
    result["citations"] = [{k: v for k, v in passages[i].items() if k != "text"} for i in ids]
    result["retrieved"] = [{k: p[k] for k in ("id", "title", "section", "url", "primary", "version") if k in p}
                           for p in packet["passages"]]
    acquired = [p for p in packet["passages"] if p.get("lookup_origin") == "approved_publisher_lookup"]
    if acquired:
        result["publisher_evidence"] = [{k: p[k] for k in ("id", "url", "section", "version", "edition_observed",
                                                            "document_digest", "source_path")} for p in acquired]
        from practice_cdc_sources import ATTRIBUTION, DOCUMENTS

        if any(citation.get("lookup_origin") == "approved_publisher_lookup" and citation["url"] in DOCUMENTS
               for citation in result["citations"]):
            result["publisher_notice"] = ATTRIBUTION
    if result["status"] in SOURCE_GAPS and packet.get("locators"):
        result["locators"] = packet["locators"]
    result["reviewed_at"] = datetime.now(timezone.utc).isoformat()
    result["evidence_digest"] = packet_digest(packet)
    result["retrieval_status"] = packet["status"]
    result["retrieval_issues"] = packet.get("issues", [])
    return result


def runtime_identity():
    from practice_solver import MODEL

    identity = {"model": MODEL, "files": {
        name: hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
        for name in ("blind_practice.py", "practice_evidence.py", "practice_solver.py", "practice_numbers.py",
                     "practice_estimate.py", "practice_age_rows.py", "practice_strength.py", "practice_scope.py", "practice_publisher_lookup.py",
                     "practice_cdc_sources.py", "practice_evidence_snapshot.py")
    }}
    port = int(os.environ.get("PRACTICE_SOLVER_PORT", "1234"))
    try:
        with closing(http.client.HTTPConnection("127.0.0.1", port, timeout=2)) as client:
            client.request("GET", "/api/v1/models")
            response = client.getresponse()
            if response.status == 200:
                metadata = json.loads(response.read(2_000_000))
                entries = [m for m in metadata.get("models", []) if m.get("key") == MODEL]
                if len(entries) == 1:
                    entry = entries[0]
                    identity["deployment"] = {k: entry.get(k) for k in (
                        "architecture", "format", "quantization", "selected_variant", "size_bytes")}
    except (OSError, ValueError, http.client.HTTPException):
        pass
    return identity


def inference_packet(packet, source_root):
    if source_root is not None:
        return packet
    return {**{k: v for k, v in packet.items() if k != "locators"},
            "passages": [p for p in packet["passages"] if p["primary"] or p.get("url")]}


def document_edition(passage):
    return passage["url"].partition("#")[0], passage.get("version")


def decide(item, packet, source_root, solve, lookup):
    result = checked_result(item, packet, solve(item, inference_packet(packet, source_root)))
    if lookup is None or result["status"] not in {
        "insufficient_evidence", "unsupported_citation", "verifier_disagreement",
        "distractor_conflict", "permutation_disagreement",
    }:
        return result

    primaries = {p["id"]: p for p in packet["passages"] if p["primary"]}
    stages = result.get("metrics", {}).get("stages", [])
    governing = (stage.get("governing_source") for stage in reversed(stages))
    source = next((key for key in governing if key in primaries), None)
    documents = {document_edition(p) for p in primaries.values()}
    if source is None and len(documents) == 1:
        source = next(iter(primaries))
    if source is None:
        return result

    scope = document_edition(primaries[source])
    new = [p for p in lookup(item["question"], packet, source_root, source) if document_edition(p) == scope]
    followup = {"source": source, "status": "no_new_passage" if primaries[source].get("document_digest")
                else "no_verified_document"}
    result["lookup"] = followup
    if not new:
        return result
    augmented = {**packet, "passages": [*packet["passages"], *new]}
    second = checked_result(item, augmented, solve(item, inference_packet(augmented, source_root)))
    followup.update(status="still_unresolved", decision_status=second["status"],
                    evidence_digest=second["evidence_digest"], retrieved_ids=[p["id"] for p in new],
                    metrics=second.get("metrics", {}))
    new_ids = set(followup["retrieved_ids"]) - primaries.keys()
    if second["status"] in {"answered", "missing_detail", "conflicting_guidance", "clinical_insufficient_evidence"} and any(
        citation["id"] in new_ids for citation in second["citations"]
    ) and all(document_edition(citation) == scope for citation in second["citations"]):
        followup.update(status="recovered", initial_status=result["status"], metrics=result.get("metrics", {}))
        result = second
        result["evidence_digest"] = packet_digest(packet)
        result["lookup"] = followup
    return result


def run(path, items, source_root, reopen, retrieve, solve, *, pending_only=False, changed=False, progress=None,
        runtime=None, lookup=None, estimate=None):
    path = ledger_path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with hold(path, "blind practice batch"):
        if not path.exists():
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        if os.name == "posix" and path.stat().st_mode & 0o077:
            raise ValueError("The existing practice ledger must be private (mode 0600).")
        with closing(sqlite3.connect(path)) as db:
            tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if tables and tables != {"questions", "attempts", "settings"}:
                raise ValueError("The destination is an existing database of another type.")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS questions (id TEXT PRIMARY KEY, item TEXT NOT NULL, latest INTEGER);
                CREATE TABLE IF NOT EXISTS attempts (seq INTEGER PRIMARY KEY, id TEXT NOT NULL, result TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS attempts_by_item ON attempts(id);
            """)
            existing = dict(db.execute("SELECT id,item FROM questions"))
            payload = {i["id"]: json.dumps(i, ensure_ascii=False) for i in items}
            if existing and payload != existing:
                raise ValueError("Question IDs or contents differ from this ledger. Use a new ledger.")
            if set(reopen) - payload.keys():
                raise ValueError("Unknown item ID requested for recheck.")
            if not existing:
                with db:
                    db.executemany("INSERT INTO questions(id,item) VALUES (?,?)", payload.items())
            previous = db.execute("SELECT value FROM settings WHERE name='sources'").fetchone()
            if source_root is None and previous and previous[0]:
                source_root = Path(previous[0])
            if source_root is not None:
                source_root = source_root.expanduser().resolve()
            with db:
                db.execute("INSERT OR REPLACE INTO settings(name,value) VALUES ('sources',?)",
                           (str(source_root) if source_root else "",))
            stored = report(path)["items"]
            for ordinal, row in enumerate(stored, 1):
                key = row["id"]
                unfinished = estimate is not None and row.get("estimate_pending") and key not in reopen
                if not unfinished and not changed and key not in reopen and (row["status"] == "answered" or
                                         (pending_only and row["status"] != "pending")):
                    continue
                item = json.loads(payload[key])
                packet = retrieve(item["question"], source_root)
                unchanged = row.get("evidence_digest") == packet_digest(packet) and row.get("runtime") == runtime
                if not unfinished and changed and key not in reopen and unchanged:
                    continue
                if unfinished and unchanged:
                    seq, raw = db.execute("SELECT a.seq,a.result FROM attempts a JOIN questions q ON q.latest=a.seq "
                                          "WHERE q.id=?", (key,)).fetchone()
                    result = json.loads(raw)
                else:
                    result = decide(item, packet, source_root, solve, lookup)
                    if runtime is not None:
                        result["runtime"] = runtime
                    if estimate is not None:
                        result["estimate_pending"] = True
                    with db:
                        attempt = db.execute("INSERT INTO attempts(id,result) VALUES (?,?)",
                                             (key, json.dumps(result, ensure_ascii=False)))
                        seq = attempt.lastrowid
                        db.execute("UPDATE questions SET latest=? WHERE id=?", (seq, key))
                if estimate is not None:
                    result["estimate"] = estimate(item, packet, result)
                    result.pop("estimate_pending", None)
                    with db:
                        db.execute("UPDATE attempts SET result=? WHERE seq=?", (json.dumps(result, ensure_ascii=False), seq))
                if progress is not None:
                    progress(ordinal, len(stored), key, result["status"])
    return report(path)


def review_queue(saved):
    groups: dict[str, list[dict]] = {"clarify": [], "check_sources": [], "adjudicate": [], "retry": []}
    for item in saved["items"]:
        status = item["status"]
        if status in {"answered", "pending"}:
            continue
        group = "adjudicate"
        if status == "missing_detail":
            group = "clarify"
        elif status in SOURCE_GAPS:
            group = "check_sources"
        elif status in {"local_model_error", "invalid_model_response"}:
            group = "retry"
        groups[group].append({k: item[k] for k in ("id", "question", "status", "reason", "retrieved", "locators") if k in item})
    return groups


def render_summary(result):
    lines = [f"{result['answered']} answered, {result['unresolved']} unresolved, "
             f"{result['pending']} pending of {result['total']}.", f"Saved at {result['ledger']}"]
    guesses = sum(bool(i.get("estimate", {}).get("answer")) for i in result["items"])
    if guesses:
        lines.append(f"{guesses} unresolved item(s) have an unverified best guess below.")
    for item in result["items"]:
        lines.extend(["", f"{item['id']}. {item['question']}",
                      str(item.get("answer") or item["status"].replace("_", " "))])
        if item.get("estimate_pending"):
            lines.append("The verification decision is saved. The model estimate is pending.")
        assessment = item.get("estimate", {})
        if assessment.get("answer"):
            lines.append("Best guess (unverified): " + assessment["answer"])
        conditional = assessment.get("conditional_finding")
        if conditional:
            lines.append("Conditional finding (unverified): " + conditional)
        if "confidence" in assessment:
            scope = " in conditional finding" if conditional else ""
            lines.append(f"GPT-OSS confidence{scope} (self-estimated, uncalibrated): {assessment['confidence']}%")
        if assessment.get("qualification"):
            label = "Missing fact or limitation" if conditional else "Guess rationale"
            lines.append(f"{label}: " + assessment["qualification"])
        if assessment.get("unavailable"):
            lines.append("Model estimate unavailable: " + assessment["unavailable"])
        if item.get("reason"):
            lines.append(item["reason"])
        lookup = item.get("lookup", {}).get("status")
        if lookup == "no_verified_document":
            lines.append("No verified local copy was available for a same-document lookup.")
        elif lookup == "no_new_passage":
            lines.append("The same-document lookup found no new verified passage.")
        elif lookup == "still_unresolved":
            lines.append("The same-document lookup did not establish a decision.")
        for citation in item.get("citations", []):
            lines.append(f"{citation['title']}, {citation['section']} — {citation['url']}")
        if item.get("publisher_notice"):
            lines.append(item["publisher_notice"])
        for locator in item.get("locators", []):
            lines.append(f"Official source locator · {locator['title']}, {locator['section']} — {locator['url']}")
            lines.append(locator["access"])
    return "\n".join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="Read one authorized practice batch from a file or standard input.")
    run_parser.add_argument("--input", default="-", help="Numbered text or blind JSON questions")
    run_parser.add_argument("--db", type=Path)
    run_parser.add_argument("--sources", type=Path)
    resume = sub.add_parser("resume")
    resume.add_argument("--db", required=True, type=Path)
    resume.add_argument("--sources", type=Path)
    resume.add_argument("--changed", action="store_true", help="Reopen items whose retrieved evidence changed.")
    resume.add_argument("--recheck", action="append", default=[])
    show = sub.add_parser("report")
    show.add_argument("--db", required=True, type=Path)
    review = sub.add_parser("review", help="Group unresolved items for clarification or independent adjudication")
    review.add_argument("--db", required=True, type=Path)
    scoring = sub.add_parser("score", help="Compare saved predictions to a separately supplied key")
    scoring.add_argument("--db", required=True, type=Path)
    scoring.add_argument("--key", required=True, type=Path)
    audit = sub.add_parser("history", help="Show saved attempts for a single question")
    audit.add_argument("--db", required=True, type=Path)
    audit.add_argument("--item", required=True)
    for command in (run_parser, resume):
        command.add_argument("--clarify", action="store_true",
                             help="Locate the governing condition for a missing scenario detail.")
    for command in (run_parser, resume, show):
        command.add_argument("--format", choices=("text", "json"), default="json")
    args = parser.parse_args(argv)
    try:
        if args.command == "report":
            result = report(args.db)
        elif args.command == "review":
            result = review_queue(report(args.db))
        elif args.command == "score":
            result = score(args.db, args.key)
        elif args.command == "history":
            path = ledger_path(args.db)
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as history_db:
                if not history_db.execute("SELECT 1 FROM questions WHERE id=?", (args.item,)).fetchone():
                    raise ValueError("Unknown practice item.")
                results = history_db.execute("SELECT result FROM attempts WHERE id=? ORDER BY seq", (args.item,))
                result = {"id": args.item, "attempts": [json.loads(r[0]) for r in results]}
        else:
            from practice_estimate import estimate
            from practice_evidence import lookup_again, retrieve
            from practice_publisher_lookup import CACHE_NAME, PublisherLookup
            from practice_solver import solve
            if args.command == "resume":
                items = [{k:r[k] for k in ("id","question","choices")} for r in report(args.db)["items"]]
            else:
                raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8-sig")
                items = parse_items(raw)
            db = args.db or output_root() / "blind-practice" / (uuid4().hex + ".sqlite")
            print(f"Practice ledger: {db.resolve()}", file=sys.stderr, flush=True)
            def progress(ordinal, total, key, status):
                print(f"[{ordinal}/{total}] {key} saved ({status})", file=sys.stderr, flush=True)

            decide = partial(solve, clarify_missing_detail=args.clarify)
            find_evidence = partial(retrieve, publisher_lookup=PublisherLookup(output_root() / CACHE_NAME))
            result = run(db, items, args.sources, getattr(args, "recheck", []), find_evidence, decide,
                         changed=getattr(args, "changed", False), progress=progress, runtime=runtime_identity(),
                         lookup=lookup_again, estimate=estimate)
        if getattr(args, "format", "json") == "text":
            print(render_summary(result))
        else:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (ValueError, OSError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    use_utf8()
    require_python_floor()
    raise SystemExit(main(sys.argv[1:]))
