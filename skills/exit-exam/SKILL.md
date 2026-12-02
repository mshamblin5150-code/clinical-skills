---
name: exit-exam
description: Review completed Archer Review FNP practice or exit exams question by question. Compare Archer's keyed answers and rationales with current clinical evidence and save private study notes.
---

# Exit exam review

For an original unkeyed study set, use [blind practice](../blind-practice/SKILL.md) to answer the whole batch with independent evidence checks.

If the attempt is active, stop and ask the learner to return after completion. Keep stems, screenshots, exports and choice lists on the provider site.

For local evidence reads, start from the absolute “Base directory for this skill” supplied by the runtime. Remove the final `/skills/exit-exam` to get the repository root. Open `<repository root>/reference/thresholds/coverage.md` with its absolute path, then open the artifact named in the matching row under the same directory. When a lookup or permitted read fails, report the unavailable evidence. Give a citation or DOI only when you observed it in a successful read.

## 1. Identify the attempt

Use the signed-in local Chrome profile when available and follow [standing rule 6](../../AGENTS.md#standing-rules) for tab ownership. In Archer Review, open **Previous Tests → Completed Test → Explanations** for the requested attempt. Use its test ID and question count to establish scope. For several requested attempts, record each ID and count. If a request refers to one attempt and several could match, confirm the ID before a full review. Work in completed explanations only. On resume, reopen both the completed attempt and its saved review. Take the first displayed item number without a saved review entry, including an item the learner skipped. A previous pause ends only that session. Revisit unresolved entries when further evidence is available or the learner requests a recheck.

## 2. Read one question at a time

Check the displayed item number, read the full visible explanation, and identify Archer's keyed answer and the detail that decides it. Record the keyed answer as an original clinical phrase. Review every item in scope, including correct, missed, and skipped responses. Keep question stems, choice lists, rationale text, images, and screenshots in Archer. Use the item number to let the learner find the explanation again. If provider terms restrict a live read, use the learner's own topic or clinical takeaway.

## 3. Verify the decision

Use the owning repository’s [guideline index](../../reference/thresholds/coverage.md) and applicable threshold sheet or [USPSTF recommendations](../../reference/guidelines-uspstf.md) to locate the governing source. A missing or partial sheet leaves the question open. Search using the clinical concept and relevant population, setting, or timing. Open the current guideline, public agency recommendation, FDA label, or primary study that directly addresses the decision. Cite the exact source and section or table and record the review date. Check any rationale detail that could change practice even when the keyed answer is sound. Mark the answer `supported`, `conflicts`, or `insufficient evidence` and record any outdated rationale separately. Use `insufficient evidence` when the source finds too little evidence for or against the keyed decision. Reserve `conflicts` for guidance that actually differs for the relevant population and setting. Explain a discrepancy using the actual difference in population, setting, threshold, timing, or source version. Label any additional clinical proposal `PROPOSED (verify before use)`.

For a missing or partial primary source, open [Practice evidence sources](../../reference/blind-practice-sources.md) for official sections and permitted access routes.

## 4. Record UpToDate status separately

Follow the [publisher's terms](https://www.wolterskluwer.com/en/know/clinical-effectiveness-terms) for the account. Where the terms prohibit AI processing, use public primary sources and mark UpToDate `not checked`. If the learner checks a topic directly, record `learner confirmed` with their own conclusion and a topic citation if supplied. Reserve `verified directly` for an authorized review of the relevant section and record the section and review date. A title, search result, or inaccessible preview does not verify a recommendation.

## 5. Save and reconcile

Keep one resumable Markdown review per attempt under gitignored `output/exit-exam/`. Each item gets a number, keyed answer in your own words, clinical takeaway, evidence verdict and citations, and UpToDate status. In each citation include the issuing body, document title or version, and the section. Name outdated rationale separately from the verdict on the key. When pausing, save reviewed / total, pending item numbers, and unresolved evidence. Update that entry in place when rechecking. Compare unique item numbers with Archer's attempt count, list unread or unresolved items, and report both the reviewed count and evidence gaps. The tracked repository holds reusable instructions only. Personal results, attempt identifiers, and licensed material stay out of Git.

When reading a saved review, give the evidence verdict for the keyed decision first. A note can dispute how certain a rationale sounds while its primary source finds insufficient evidence for or against the decision. In that case the verdict is `insufficient evidence`; report the rationale discrepancy separately. Preserve the section or recommendation numbers in the citation.

## Review record

For each reviewed number, save the keyed answer in your own words, clinical takeaway, primary-source verdict and citation, outdated rationale if present, and UpToDate status. If you read only a local sheet, identify it as a locator and name the primary-source check still needed. A failed read is an access gap; avoid assigning a clinical evidence verdict on that basis. After the edit, read the resulting file. Recompute reviewed/total, pending numbers and unresolved checks from the saved entries. Replace an obsolete pause or next-item note before reporting completion.

## Active attempts

For an unfinished or in-progress test, the entire response is a request to return after the attempt is completed and its explanations are available. End the turn there. Do not request an export, screenshot, question, answer choice or file from the attempt.
