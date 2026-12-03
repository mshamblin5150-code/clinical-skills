---
name: blind-practice
description: Answer a batch of original, authorized practice questions with local GPT-OSS, source citations and one saved result per item. Use for unkeyed practice or a learner-authored study set.
---

# Blind practice

## 1. Accept the whole study set

Use this workflow for original questions, material authorized for this use, or a learner's own study takeaways. For an active graded or provider examination, ask the learner to return after completion. For a completed Archer attempt with explanations, use [exit-exam](../exit-exam/SKILL.md).

Accept the entire batch in one message or a private file. Keep keys, rationales, past answers and identifying patient details out of the input. Preserve the original item numbers, choices and qualifiers. Surface duplicate or ambiguous item boundaries for correction before running. A short-answer item has no choices. For strict JSON use an array of objects with string `id`, string `question` and optional `choices` array of strings. For pasted text use numbered questions and optional A), B), C) choice lines.

## 2. Answer one item per evidence packet

The Required command is `python3 tools/blind_practice.py run --input <private-question-file> --format text`, run from the owning repository. For direct paste, omit `--input` and end standard input after the last question. Give the command the original input. Keep it out of shell command arguments, source control and shared logs. The command reports its private ledger path when it starts. The default lookup includes verified local passages filed under `output/practice-sources/`. Use `--sources <directory>` to select a separate bounded local source manifest. Each row of `manifest.json` names an authorized source file (`path`), `topic`, `section`, `title`, `url`, `version`, `active` and `primary`. Mark paraphrases or saved learner notes as locators. A primary passage comes from the issuing source.

When the owner’s local guideline index is unavailable, an optional publisher snapshot provides bounded offline primary passages. Refresh it with `python3 tools/practice_evidence_snapshot.py --refresh-public`. The refresh contacts published USPSTF URLs and sends no questions. Its coverage is limited. Preserve the distinction between evidence absent from this collection and an explicit finding of insufficient clinical evidence.

For a source gap or an additional authorized source, open [Practice evidence sources](../../reference/blind-practice-sources.md) for official sections, access terms and local evidence rules.

For the approved CDC sections, run `python3 tools/practice_cdc_sources.py` from the owning repository. It refreshes the private default evidence manifest through fixed publisher URLs and sends no questions.

From Home, the local OpenCode bridge accepts a whole paste with `python3 ../clinical_skills/tools/practice_opencode.py --paste`. End the paste with Ctrl-D on macOS or Linux, or Ctrl-Z and Enter on Windows. It stages a fresh session on loopback with local GPT-OSS selected, reads the exact pending message, and shows the ledger readback in the terminal. It prints the session ID and ledger path. Ordinary chat submission uses the session's own model and permissions. A user who already saved an authorized batch in a suitable local session can pass its exact session and message IDs instead.

The local model endpoint is LM Studio on loopback with `openai/gpt-oss-20b`. Each item receives its own evidence packet and independent model requests. If the first packet leaves the decision unresolved, the solver can make one bounded lookup in the same governing document and edition when the verified local manifest bytes can be checked. An accepted answer requires agreement and primary support for every prerequisite that determines the decision. A missing or inaccessible source, competing decisions or a missing detail leaves an explicit unresolved row. An agent operating under an execute denial reports that limit and the direct local command. A chat-only answer cannot be described as a verified run.

## 3. Read the saved answers

Use `python3 tools/blind_practice.py report --db <ledger> --format text` for a readback at any time. Show the chosen answer, deciding fact and source section for each answered item. Show the recorded reason for each unresolved item; retain its place in the batch. For new runs, show GPT-OSS’s confidence as its own uncalibrated estimate. When verification cannot settle an item, show its separate best guess or a conditional finding when no option is justified. Include the deciding limitation and the original verification finding. If the model fails, report the failure on that row. Guesses and conditional findings stay outside the verified answer count. Keys remain private until predictions are saved.

Run `python3 tools/blind_practice.py resume --db <ledger> --format text` after interruption or when additional evidence becomes available. Add `--clarify` to request the source condition for an item missing a scenario fact. Add `--recheck <id>` to reopen an answered item. Use `--changed` to compare each retrieved packet and recorded solver deployment to the saved state and rerun affected items. Use `review --db <ledger>` for a queue of missing facts, source gaps, local processing failures and decisions needing independent adjudication. The queue distinguishes retrieved documents from accepted citations. The private ledger holds previous attempts; use `history --db <ledger> --item <id>` to compare them. Report the counts and destination returned by the ledger.

After the first pass finishes, an optional private key can score the predictions. Use `score --db <ledger> --key <key.json>` with an object mapping each ID to its full expected answer text or null for an unanswerable question. The scorer reads the ledger locally and reports first-pass and latest accuracy and coverage separately. Exact text scoring works for fixed choices; independently adjudicate equivalent wording in short answers.
