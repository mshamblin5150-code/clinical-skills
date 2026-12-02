See [AGENTS.md](AGENTS.md) for the skill index and the standing rules that bind every skill in this repo.

## Agent skills

Configuration for the maintainer's engineering skills. **None of this is required to use the clinical skills** — consumers read [AGENTS.md](AGENTS.md) and need nothing else, with no plugin to install.

### Pinned engineering skills

pstack and the Matt Pocock skills are installed whole, as Claude Code plugins, from the pinned
marketplace at [docs/agents/engineering-plugins](docs/agents/engineering-plugins/.claude-plugin/marketplace.json).
Each plugin entry names its release and one exact upstream commit (`sha`). pstack is the Claude Code
package that `cursor/plugins` publishes: every skill, both agents, the guide and its Claude Code
harness notes. Install at user scope, so consumers of the clinical skills are never offered them:

```bash
claude plugin marketplace add ./docs/agents/engineering-plugins --scope user
claude plugin install pstack@clinical-skills-engineering --scope user
claude plugin install mattpocock-skills@clinical-skills-engineering --scope user
```

pstack's skills are written for Cursor; its `docs/harness/claude-code.md`, inside the installed
plugin, maps their tool, agent and model names to Claude Code. Run `/pstack:setup-pstack` once to
write `~/.claude/rules/pstack-models.md`.

[docs/agents/agent-skills-lock.json](docs/agents/agent-skills-lock.json) pins, by the same commits,
every skill installed loose rather than through a plugin, including the Pocock skills its plugin
does not publish and pstack's Benny automation skills. Install one from a checkout of its source:

```bash
git init <dir> && git -C <dir> fetch --depth 1 <repository> <commit> && git -C <dir> checkout FETCH_HEAD
cp -R <dir>/<path> ~/.claude/skills/<name>
```

Where the installed name differs from the upstream directory name, set the `name:` line of the
copied `SKILL.md` to the installed name. To move to a newer release, change the version and commit
in both files together, run `claude plugin validate docs/agents/engineering-plugins`, and confirm
every lock path still holds a `SKILL.md` at the new commit.

### Maintainer harness checkpoints

Use the existing Matt Pocock implementation and review workflow, with relevant
P-Stack verification principles. These checkpoints apply to repository maintenance,
not to clinical-skill consumers, and add no tracker, approval stage, or Required command.

**Before a slice**, put its originating request or issue, observable completion
condition, smallest relevant verification, and exclusions in the existing ticket
or work record. Read the current requirements and applicable repository rules;
search for existing behavior before adding another implementation. Establish the
relevant baseline when execution is authorized. Record a blocked observation as
unverified, not as a passing check.

**During the existing independent Spec and Standards reviews**, keep their findings
separate and flag invented gates, unrelated cleanup, or expanded scope. A mandatory
demand traces to the requirement, an applicable rule, or a demonstrated defect or
risk; optional improvements stay optional. Follow the repository's existing
review, tracker-sweep, and publication rules rather than adding another review stage.

**At completion**, record the evidence for the actual result, remaining limits,
and next slice or completed task. Distinguish implemented, verified, published,
and merged. A failed product behavior and a failed observation tool are different
findings: diagnose which occurred and retain the uncertainty. Repair a confirmed
tool defect when authorized, or record the blocker; keep correct requirements intact.

Expand the harness only for a demonstrated failure or recurring cost the existing
workflow cannot adequately address. Reuse an existing check, navigation pointer,
or tool first; choose the smallest improvement and evaluate it on representative
work when authorized. Keep decision trails proportionate to the task.

Existing clinical, product, security/data, publication, execution, and cleanup
holds remain binding. These checkpoints neither authorize a held test or CI run
nor weaken a consumer grader, PHI safeguard, or repository hook. Preserve the
standing one-writer isolation and evidence rules.

### Subagents

Fixture isolation code word: zovquemtirax

**Spawning subagents is allowed in this repo, without asking first.** Fan out for anything that means reading widely — sweeping the corpus, checking a claim across many files, reviewing a diff along several axes at once. `/code-review` runs its two axes in parallel subagents and is the normal way to review work here.

Two constraints that are not about permission:

- **A subagent must not paste PHI back.** Everything under `scratch/` and `output/` is a patient record. A subagent reading them reports counts, file paths and findings — never note text, names or dates. `tools/corpus_census.py` is the worked example: it reads the corpus and can only emit integers.
- **Take a subagent's result as a claim, not a fact.** Its conclusions get checked the same as anyone's, and figures it reports get re-derived before they are written into a skill file. This is [ADR 0001](docs/adr/0001-fixture-asserts-on-named-findings.md)'s reasoning applied to agents: a report by the pass that produced it is a baseline, not a verification.

### Fixture writer hook

Fixture generation follows [the isolated-writer and per-run proof procedure](fixtures/README.md#isolate-output-then-check-the-completed-run).
`tools/fixture_writer_hook.py` reads the Claude `PreToolUse` JSON on standard input for
`Agent` and `Task` spawns. A spawn naming the fixture-run folder must select `fixture-writer`;
the command emits a denial decision otherwise. It exits 0 after emitting the host response,
including when that response refuses a spawn. The launch guard's complete boundary belongs to
`fixture_writer_hook.DECLARED_LIMITS`.

### Subagent staging hook

`tools/subagent_staging_hook.py` reads Claude `Agent` and `Task` launch prompts before dispatch,
enforcing [ADR 0375](docs/adr/0375-a-subagent-launch-hook-refuses-a-patient-work-brief-that-names-temp-or-no-existing-staging-folder.md).
It refuses recognized temp/scratchpad locations and run briefs without an existing staging folder
under a registered checkout. Relative paths use the payload's working directory. It emits a denial
without repeating brief text, exits 0, and reads malformed payloads through the shared ADR 0392
reader. The measured Workflow bypass and complete boundary belong to
`subagent_staging_hook.DECLARED_LIMITS`.

### Extractor coverage

**This section keeps its stable, widely cited heading even though the name is now narrower than its contents:** the publication-time rule below governs re-derivation as well as extraction.

**A matcher never gets to turn a partial read into a clean whole.** Any figure that a ruling, verdict or routing decision rests on names its measured population and the matcher used. A figure reported only for context does not trigger this clause. When the matcher extracts or counts members of a fixture set — or of any other bounded population — it derives the population independently of the extraction, reports the denominator and unread remainder on every run, and refuses to present an incomplete read as clean. A deliberately partial report may keep its ordinary status only when its contract names the bound beside the result; silence never means full coverage.

**ADR 0230 gives measured partial reads one public seam.** Every opting-in command prints the exact line `unread remainder N` through `run_grader.format_unread_remainder`, exits 2 when `N` is nonzero, and still exits 1 when a finding is established on the same run. Its candidate population is wider than its strict reader, grades nothing, is zero on committed correct inputs, and fires a planted control; where no such candidate count is admissible, the limit stays declared instead.

**A load-bearing figure is re-derived at publication against the thing measured, not against the draft's copy of it**, whenever that thing can have moved since the reading or can contain the record being written. An opted-in `**Measured at:** <full commit SHA>` declaration is graded at the tracker and staged-ADR publication seams; the complete ceilings of that grade belong to `tracker_measurements.DECLARED_LIMITS` and are not copied here.

**Coverage is a floor, not proof that the extractor recognizes every form.** A rule that cannot recognize a member cannot count it as unread, and a numerator and denominator built from the same matcher can agree while both omit it. So the tool states that ceiling beside the implementation, tests against real committed members rather than only hand-written examples, and is fed at least one zero-match or partial-match mutant before its coverage claim is believed. The population, the extraction, and the liveness case are three independent pieces of evidence.

**A measurement settles a claim only when the instrument discriminates between that claim and its negation.** Before a figure is allowed to settle a claim, state what the instrument would have printed if the claim were false. If it would print the same thing, the measurement settles nothing, however reliably the instrument runs or how often the command is repeated. This is distinct from liveness: liveness is a property of the instrument, while discrimination is a property of the pairing of instrument and claim. The population, extraction, liveness case, and discrimination are independent pieces of evidence. Tracker sweeps apply the narrower trigger and vocabulary in the [sweep-specific discriminator rule](docs/agents/issue-tracker.md#discriminating-measurements-in-sweep-verdicts).

**Do not make a catalog of known fixture formats the control.** Preserved run records cannot be normalized to serve a matcher, and a prose list of their known variations goes stale when the next tool asks a new question. The executable coverage belongs with each extractor and its tests; fixture prose may explain why the record is heterogeneous, but it does not certify what a tool read. `filled_vitals_census.key_coverage`, `differential_scan.survey`, and `test_console_codec.py::EveryToolTakesIt` are the working precedents. This is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137)'s option 4, adopted after the ticket's own two-format account was re-measured as several independent forms and its proposed-item split proved three-valued rather than two.

### Issue tracker

GitHub issues on `mshamblin5150-code/clinical-skills`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

**Search before you file** — `gh issue list --state all --search "..."`, on the command or file or symbol rather than your own framing. #20 and #21 are one bug filed 25 minutes apart by two sessions that never saw each other, both labeled correctly: labeling makes a ticket findable once it exists, and only searching stops the second copy being written.

**Finishing a ticket means sweeping the tracker, and that is authorized without asking.** A merged PR is half of finishing; the work found things, and those belong on the tracker before the session ends. Update the tickets your findings move and file the ones they raise — **changing a ruling needs the clinician, recording what you found does not.** The reason is #59's own defect one level up: a finding left in a merged diff is discoverable only by reading that diff, so the next session re-derives it or does not. The shape most often missed is **a claim in an open ticket your work proved wrong** — #130 said #69 and #97 had no recoverable anchor and both had one, in the fixture prose that filed them.

**The sweep is every open ticket, one at a time, each getting a verdict — not the ones whose titles look related.** Ruled 2026-08-15, because the session settling #63 swept 9 of 39 by relevance and both findings that mattered were outside its selection: a latent defect in the code it had just merged, found in #137, and a figure stale in ten places across four files, found in #94 and #96. Neither ticket has anything to do with what that session was working on. **A relevance filter selects on what you already understand, which is the wrong instrument for finding what you missed.** Expect "untouched" — 26 of 38 were — and fan the reading out across subagents. See `docs/agents/issue-tracker.md` for what a sweep looks for and what not to file.

**A sweep is current at two checkpoints, or it publishes nothing.** Before reading any ticket, run:

```bash
python tools/tracker_freshness.py
```

The **Tracker freshness** section below owns what this gate reads and what its
statuses distinguish. If it stops, bring the branch forward by rebasing or
merging, resolve any conflict, rerun the work's checks, and repeat the command
until it reports `FRESH`. It never changes the branch itself.

**Immediately before posting** any sweep finding, run the gate again:

```bash
python tools/tracker_freshness.py
```

`main` can advance while an exhaustive sweep is being read. A second failure invalidates the pending verdicts until the branch is brought forward and the affected evidence is checked again. This is [#320](https://github.com/mshamblin5150-code/clinical-skills/issues/320)'s ruling: a clean tree and correct commands do not make claims about an old base current.

### Triage labels

The repository's complete label vocabulary and the axes its labels occupy live in `docs/agents/triage-labels.md`.

**Label every issue at creation time** — `gh issue create --label "..."`. An unlabeled ticket is one nobody can find. And a ticket with a decision still open gets `grilling`, **never** `ready-for-agent`: that label promises an unattended agent can build the thing without guessing, and #8 carried it while being unbuildable as written.

### Domain docs

Single-context — `CONTEXT.md` and `docs/adr/` at the repo root, created lazily by `/domain-modeling` rather than scaffolded upfront. See `docs/agents/domain.md`.

### Glossary sense collisions

`tools/test_glossary_collisions.py` derives the candidate population from the
term headings in `CONTEXT.md`. The human verdicts and their reasons live only in
`test_glossary_collisions.DECLARED_CANDIDATES`; the complete boundary lives in
`test_glossary_collisions.DECLARED_LIMITS`. This is an inventory, never a gate:
a new fire is unruled until a person classifies it.

### The scratch root

Everything under `scratch/` is a patient record and none of it is recoverable. **A top-level entry
there is accounted for when a tracked file names it as `scratch/<name>` or the resolver's
`repo_root.SCRATCH_NAMES` list registers it**. Code uses `repo_root.scratch_path(root, name)`;
an unlisted name fails to resolve. A session's working material goes under `scratch/sessions/<key>/` rather than
loose at the top. See `docs/agents/scratch.md`,
[ADR 0033](docs/adr/0033-the-scratch-baseline-is-a-count-because-the-set-is-phi-and-the-repo-is-public.md)
and [ADR 0059](docs/adr/0059-the-scratch-census-walks-every-checkout-that-owns-a-scratch-root-and-the-worktree-half-is-held-at-zero.md),
**which supersedes ADR 0033's ruling 3.**

**There is one scratch root per checkout that has one, not one per repository**, and that is ADR
0059 ruling 1 — a worktree can own its own, and most of this repository's scratch material has
lived in worktree roots rather than in the one `repo_root.scratch_root()` resolves to. So the rule
above is maintained **per root, in every registered checkout**: the owning checkout keeps a
grandfathered integer baseline, and every other checkout has a zero ratchet from day one. A commit
grades only the owning root and the committing root; every peer root reports and is never graded.
Before draining a failing gating root, bring the branch up to date with main and run again.
Move a still-refused entry under the owning checkout's Ticket directory, never delete it.
The census also parses the local `origin/main` resolver list without importing or fetching it:
entries only main accounts for are exempt in both gating roots. Rebase; do not move those entries.
An absent or unparseable list is reported and leaves branch accounting in force.
[ADR 0338](docs/adr/0338-a-scratch-path-code-resolves-is-accounted-by-the-resolver-list-and-an-entry-main-accounts-is-never-drained.md)
supersedes ADR 0033's document-only accounting rule.

Before removing a worktree, run `python tools/scratch_census.py --worktrees` first and remove none
it holds back.

**The ratchet's baseline is an integer and can never be a list.** Recording *which* entries are
unaccounted for means committing `scratch/` filenames into a public repo, and a filename there may
itself carry PHI — so the swap hole in a bare count is declared rather than closed, and hashing was
priced and refused. That is the whole subject of the ADR; do not re-propose the list.

**A report is not a delete list, and no work list may schedule the `rm`.** [#417](https://github.com/mshamblin5150-code/clinical-skills/issues/417)'s
ruling 10 caught two raw captures behind tracked reference sheets by *opening* them rather than by
reading their filenames, two files away from being swept. Disposing of an unaccounted entry is the
clinician's word, per file. The cheap remedy for one that deserves to stay is to **cite it** — **but
only where the name is safe to publish**, which is ADR 0059 ruling 8 and is not a caution. Citation
writes the filename into a tracked file in a **public** repo, and the paragraph above is that a
filename there may itself carry PHI, so for exactly that class the remedy is standing rule 1 broken
by the remedy. A name that is not safe has no cheap remedy and stays in the baseline until the
clinician rules on it. `docs/agents/scratch.md` carries the full qualifier; this sentence used to
carry none, which is [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s two
copies of one rule found by the sweep of the very branch that ruled it.

### ADR number allocation

Claim a number by writing its record in the invoking checkout:

```bash
python tools/adr_next.py "a record is corrected in place"
```

The command reads `git worktree list --porcelain`, then reads every registered worktree's on-disk `docs/adr/` directory. It reports the number of worktrees enumerated and names every unreadable directory before printing the new path. Exit 0 means the file was written; exit 2 covers every no-write result, including an absent title, a failed worktree enumeration, an absent local `docs/adr/`, an existing destination, or an operating-system write error. Its boundaries are the module-level `DECLARED_LIMITS` in `tools/adr_next.py`; do not copy that moving list into prose.

## Maintainer tooling

### Encounter openers and identity rows

`python tools/encounter_openers.py` owns the `record`, `answer`, and `identity` commands under
ADR 0427 build 1. The private JSON contract and consumer steps live in
[Encounter openers](skills/_shared/reference/encounter-openers.md). It imports the shared
`NOTE_DELIMITER`, reads records through `run_record_reader.read_tool_record`, checks source
coverage and literal shorthand-name presence, and appends identity rows atomically under the
artifact lock. Its complete boundary belongs to `encounter_openers.DECLARED_LIMITS`.

### Clinical manifest and office status

ADR 0427 build 2 uses `tools/encounter_status.py` to retain office status and fingerprint its
selected evidence, and `tools/review_manifest.py` to build the manifest and later render the
Review sheet after a visibly separate freshness command. The shared consumer route and inputs
live in [Clinical status, manifest, and Review sheet](skills/_shared/reference/clinical-manifest.md).
The commands' complete boundaries belong to `encounter_status.DECLARED_LIMITS` and
`review_manifest.DECLARED_LIMITS`. Both write bookkeeping through `run_record_reader`'s locked
transaction. New clinical approvals bind the manifest and receipt while their `note_sources`
retain the independent note population for standalone resolution and posted-reading note-byte
fingerprints. Unmarked historical approvals retain their raw-note identity. Entry-copy grammar,
coding remarks, delegated answers, coverage and UpToDate disclosure keep their existing checks;
the reply and prepare window includes notes, selected worksheets, manifest and receipt.

`docx_write.py --layout plain` and its own-line `[[PAGE_BREAK]]` marker provide the Review-sheet
layout under the existing output guards. Its installed-Word calibration joins the existing
padding, wrapping and assignment measurements rather than replacing them.

### Checked patient and visit fields

`python tools/medatrax_fill.py` validates approved field blocks for both clinical skills against
the opener record, shared visit-time check, profile choices and reference picklists. Course uses
the profile under ADR 0380 ruling 2; Interaction Level uses the reference scale under ADR 0433
ruling 2 without enforcing the saved default. `approval_record.current_clinical_approval` requires
the current manifest/receipt identity before entry. The checked ordered list uses the shared locked
transaction; generated scripts read that retained list under the compound build lock. Consumer
steps live in [Checked Medatrax fields](skills/_shared/reference/medatrax-fill.md). The complete
boundary belongs to `medatrax_fill.DECLARED_LIMITS`.

### Clinical go-ahead disclosure

`approval_record.prepare` retains the paired clinical completion grade before the ask. Its
`coverage` lines are shown unchanged in chat; `approve` compares that grade and the shown lines
through `reader_remarks`' shared receipt seam. Clinical coverage, UpToDate and reply checks share
one transcript read with separate time boundaries. Unreadable coverage transcripts are recorded
incomplete with a reason; readable transcripts missing a required line refuse.

The same receipt carries coding remarks from the run's `agreement-reader/read.json` and
`specificity-reader/read.json`, including check-generated medicine-column grounds. Clinical
approval shares its transcript observation with the numbered remark check and keeps coursework
project context separate. `reader_remarks.replace_coding_record` preserves earlier remarks in
a replacement reader record; malformed prior evidence refuses the replacement. The shared
[reader-remarks route](skills/_shared/reference/sourcing.md#reader-remarks-at-the-go-ahead)
owns the consumer steps, and `reader_remarks.DECLARED_LIMITS` owns the collection ceiling.

`python tools/uptodate_block.py --run <run-directory> --notes <final-note-paths>` prints the private
UpToDate block shown unchanged at either clinical go-ahead. `--batch` selects numbered notes.
`approval_record.approve` derives it again and compares the last shown block before the matched
reply, after the notes and outcome logs last changed. Unreadable transcripts record incomplete
coverage. `outbound_search.py failed-pull` records decision and instrument; its `pull` command
accepts `--sheet`, `--row`, `--difference`, and `--sheet-kept`. Every passed search needs an outcome.
The complete boundaries belong to `uptodate_block.DECLARED_LIMITS` and `outbound_search.DECLARED_LIMITS`.

### Medatrax posted-reading writer

`python tools/medatrax_posting.py write --run <directory> --submission <key> --batch --input <readback.json>`
formats copied portal readings, computes the fingerprint and complete read count, validates through
the shared posted-reading checks, and atomically saves the record. `check` with the same run,
submission and note selection checks without writing, before the after-action extract. A standalone
note uses `--notes <final-output-note>` instead of `--batch`. The input contract lives in
[Medatrax readback](skills/_shared/reference/medatrax-readback.md). Exit 2 refuses unreadable or invalid
evidence without printing private values. The complete boundary belongs to `medatrax_posting.DECLARED_LIMITS`.
`run_record_reader.read_tool_record` distinguishes missing tool-written records from unreadable
bytes or schema; the caller supplies the decoder. All tool-written run bookkeeping, including
the AAR extract, baseline and memory measurement and the posted reading, uses that route. A present
decode or shape fault leaves dependent checks `not graded`, counts the record once in the shared
unread remainder, and exits 2 unless an independent content finding requires exit 1. Missing records
retain their old meanings. No damaged record is repaired or replaced by this read.

The freeze and adoption's final update hold one exclusive lock through the read and atomic
replacement; bounded contention names the holder and leaves the record untouched. A clean grader
whose freeze refuses still prints its grade and the safe refusal, then exits 2. A touched run with
unreadable approval bookkeeping requires a keyed `Run status: <run> — stopped - <reason>`; it cannot
be called complete. The mixed project context retains control-character findings before machine
decode and shape coverage failures. This posture establishes no new retrospective content check,
so it adds no completion-check start row. The direct-read AST test re-derives only its declared
source-shape floor; aliases, intermediate variables and indirect I/O remain outside that floor.

The shared boundary belongs to `run_record_reader.DECLARED_LIMITS`; the posted-record syntax belongs
to `discussion_artifact.DECLARED_LIMITS`, approval joins to `approval_record.DECLARED_LIMITS`, and
retained bar signatures to `bar_signatures.DECLARED_LIMITS`.

`run_record_reader.read_handwritten_record` is the separately named ADR 0395 boundary for
agent-authored run records. Its checked text and JSON accessors refuse content damage before
business parsing. Mixed record decoders and canonical writer callbacks use
`check_handwritten_text` on the text they already own. Each caller catches a damaged record
locally, withholds its dependent comparisons, and continues independent records and artifact
checks. Content damage is a finding (exit 1), contributes no tool-record unread remainder, and
retains that precedence when a separate machine record is unreadable. The one approval-compared
start belongs to `run_record_reader:handwritten-damage`; a known older item retains its previous
reader behavior, an unknown keyed item is current, and writers force refusal. Existing context
control refusals and retained frozen grades keep their original boundaries. Manual Medatrax
readings remain a supported mixed-content route even when a producer can write the same target.
The AAR round's handwritten reversal-candidates input uses the same per-item boundary;
extraction and rebuild force its check under the existing allocation transaction before publication.
The direct-read floor in `test_handwritten_record_routes.py` scans non-test tools and declares
the source shapes it recognizes, including the explicit computed candidate-path constructor;
its exceptions distinguish source, deliverable, digest-only
and machine ownership. The complete policy boundary stays in `run_record_reader.DECLARED_LIMITS`.

`run_record_reader.update_tool_record` owns mutable run-record transactions: the exclusive bounded
lock covers the strict existing read, the caller's history-dependent change, and atomic replacement
from a same-directory temporary file. `RecordUpdate(None, result)` explicitly performs no write.
Append-only kinds validate and append under that lock. Compound producers retain their canonical
allocation or parent lock across sibling operations; per-file replacement does not promise a
cross-file transaction. A persistence failure keeps its safe refusal even if best-effort sibling
rollback also fails. Each writer owns its lock posture in `DECLARED_LIMITS`; the writer-route test
states its recognized direct-write floor and the ownership of excluded producers.

`run_record_reader.outbound_text_damage` also owns the outbound character policy shared by
the builders and reference-sheet reader. The five text builders check their raw written text
before parsing or normalization; refusals name only a line and Unicode code point.
`deck_scan` checks stored slide and speaker-note text before its text transformations.
Completion rebuilds use the approval cutoffs in `reference/completion-check-starts.tsv`;
ordinary builder calls always check. The boundary belongs to
`run_record_reader.OUTBOUND_DECLARED_LIMITS` and `deck_scan.DECLARED_LIMITS`.

This section documents command implementations for maintainers. Consumer requirements belong
to [AGENTS.md](AGENTS.md) and each skill; commands marked Required there remain consumer dependencies.

### Subagent write hook

`tools/subagent_write_hook.py` reads a Claude subagent's brief from its transcript at
each modeled file write and fences the write to the brief's staging folder under
[ADR 0439](docs/adr/0439-a-patient-work-subagent-writes-only-inside-the-staging-folder-its-brief-names.md).
An unreadable brief refuses recognized private or temporary targets and warns on other
writes. Refusals tell the subagent to report them in its result. The measured harness
contract and complete reading boundary belong to `subagent_write_hook.DECLARED_LIMITS`.

### Heredoc write guard

`tools/heredoc_write_hook.py` is a `PreToolUse` hook for the tools modeled by
`command_reader.COMMAND_TOOLS`. It refuses Bash heredoc writes into a checkout's `scratch/`
or `output/` and points the writer to standing rule 6. Its complete reading boundary belongs
to `heredoc_write_hook.DECLARED_LIMITS`.

### Backslash pair guard

`tools/backslash_pair_hook.py` is a standalone `PreToolUse` hook for Bash and
Monitor under ADR 0368 and ADR 0392. Its complete reading boundary, probe,
measurement, and unreadable-payload posture belong to
`backslash_pair_hook.DECLARED_LIMITS`.

### Scanner pipe guard

`tools/scanner_pipe_hook.py` refuses a piped scanner status before Claude Code's
Bash or Monitor command runs. ADR 0299 records the contract. Its complete reading
boundary belongs to `scanner_pipe_hook.DECLARED_LIMITS`.
`python tools/install_scanner_pipe_guard.py` installs the Codex branch established
by the live probe recorded in `docs/agents/scanner-pipe-codex-probe.md`. A rerun
refreshes its registration in place and the command refuses arguments, as
*Grilling guard* describes.

### ADR supersession binding

`tools/test_adr_supersession.py` owns the `## Supersedes` and dated marker
grammars and binds declarations to markers in both directions under
`python tools/suite.py`. Its cutoff binds the whole log; it refuses no commit
and has no hook. `tools/adr_supersession_population.py` derives the citation-pair
population and checks the committed historical classification in
`docs/adr/supersession-classification-1518.json`. Use `--revision` with the
report's immutable revision to bind its source bytes; `--historical-coverage`
checks current pair coverage through its last ADR. The complete boundaries
belong to `adr_supersession_population.DECLARED_LIMITS` and
`test_adr_supersession.DECLARED_LIMITS`. The binding module derives its unsure
and unattributed-legacy unread remainders from that report.
[ADR 0280](docs/adr/0280-an-overturned-ruling-carries-a-dated-supersession-marker-written-by-the-record-that-overturns-it.md)
records the rule; #1518 applies it to the historical log.

### Claim ledger census

`tools/claim_ledger_census.py` counts the claim ledgers the run certifiers actually load:
`runs/*/claims.md` beneath every registered checkout's `scratch/` root. It imports
`research_ledger`'s record parser and substantive-refutation predicate. Its report gives the
checkout and root denominators, ledgers with a `DATE:` header, records by `STATUS`, sourced records
without a substantive refutation, and separate counts for snapshots beside a ledger and runs with
claim files but no ledger.

```bash
python tools/claim_ledger_census.py
```

The report has no `--show` and prints only fixed labels and integers, never a claim, filename, or
path. Exit 0 means the census completed. With a valid invocation, exit 2 means the registered
checkout population could not be enumerated or a registered scratch root could not be read. An
argument also exits 2 with usage.
Neither of those counts changes status. A nonzero run-without-ledger count needs a reader; the precise
boundary is `claim_ledger_census.DECLARED_LIMITS`, not a claim that those files were graded. A
separate clone and material outside registered checkouts remain outside the population.

### Worksheet grammar

`tools/worksheet_grammar.py` owns the `icd10-cpt` worksheet grammar imported by `anchor_scan`, `specificity_scan`, `refusal_scan`, and `differential_scan`: entry, code, field, and line-scoped `NOT FOR ENTRY` shapes, entry classification, contiguous-indented pairing, and every `icd10-cpt` step-4 block phrase. New output puts `NOT FOR ENTRY` on the code's own physical line; classification still searches the bounded entry header so preserved worksheets whose official descriptor wrapped before that line-scoped marker remain readable. A recognized detail separated from its nearest entry by a blank or unindented line is an orphaned detail line. The shared block grammar reads bare delimited, Markdown-prefixed delimited, and plain Markdown headings in any case. The three worksheet graders print the keyword-heading candidate denominator, readable non-template block headings, generic Differential section labels, and unread remainder. The generic label has its own visible count because committed worksheets use `### Differential` immediately before the full block title; it does not claim to be the `icd10-cpt` step-4 block. The shared module has no command line; it therefore has no console-codec call.

### Refutation apply

`refutation_apply.py` applies saved refuter returns and retains the original ledger before a
changing write. Its coverage boundary is `refutation_apply.DECLARED_LIMITS`.

### Console codec

**Correction, 2026-10-19:** `maintainer_python.py` is a direct command; its command path calls
`use_utf8()` then `require_python_floor()` before comparing the local interpreter with the CI pin.

**Correction, 2026-10-12:** `refutation_apply.py` is a direct command whose command path calls
`use_utf8()` then `require_python_floor()`.

`tools/console_codec.py` holds two ordered lines of policy: **every command path puts stdin, stdout and stderr on UTF-8 with `errors="replace"`, then refuses an interpreter below the consumer floor before doing other work.** Ordinary tools import and call both directly; the grader family imports `run_grader`, whose `run()` owns both calls once for every member.

It is *not* the directory's first shared module, and #150's *"there is no shared module in `tools/` today to put one in"* is false as written — `guidelines_search` imports `guidelines_index`, `icd10_lookup` imports `icd10_build`, `harvest_review` imports `phi_scan`, `filled_vitals_census` imports `corpus_census`. What it is first at is being **infrastructure rather than a tool another tool happens to need**. This paragraph originally said "the only shared module in `tools/`" and was caught in review, which is the #137 shape again: the generalization was made from the four files the work had open.

```python
from console_codec import require_python_floor, use_utf8

if __name__ == "__main__":
    use_utf8()
    require_python_floor()
    raise SystemExit(main(sys.argv[1:]))
```

`file_digest.py` now has a direct command that calls both console helpers. It prints the
raw-byte SHA-256, tries a Git Bash drive path in its Windows spelling, and refuses unreadable
files with exit 2 and a plain message. Coursework skills use this command for fingerprints.

**The defect it exists for is an exit status, not a mangled character** — [#150](https://github.com/mshamblin5150-code/clinical-skills/issues/150). On Windows the default stdout codec is cp1252, and guideline text is full of characters it has no code point for: the greater-or-equal sign a threshold is written with, an en dash, a typographic quote, a mu. The `print` raised `UnicodeEncodeError`, the traceback escaped `main`, and the process exited **1** — which `guidelines_search.py`'s own contract reads as *a genuine zero*. So the one failure those statuses exist to make visible was reachable by accident, and **the queries likeliest to hit it were the clinical-threshold ones**, because a cut point is written with exactly the character that dies. Output was partial and looked complete: the `== query` header printed, some hits printed, then it stopped mid-list.

**`errors="replace"` carries as much of the fix as the encoding does.** A console that genuinely will not move off its codec still has to print a legible line with a `?` in it rather than raise, because the thing being protected is the exit status and not the glyph.

**Called from the command path, never at import, and that is the shape rather than a habit.** Reconfiguring `sys.stdout` and refusing a process are both command decisions; importing either `console_codec` or `run_grader` changes no stream and exits nothing. Ordinary tools call `use_utf8()` and then `require_python_floor()` under `__main__`; grader members delegate `main()` to `run_grader.run()`, which owns the same order before parsing, loading or printing. `tools/test_console_codec.py` parses both shapes and asserts that the direct tools call both helpers and the shared runner owns them for its members. The check is an AST walk and not a substring search, because the first version was a substring search and `console_codec.py` passed it on the usage example in its own docstring: a module with no command line at all, graded as having one. That is `spelling_scan`'s mention-versus-use distinction arriving uninvited.

**`subject_ledger.py` is the most recent — written on #689's branch and calling `use_utf8` from its direct command path. `render_scan.py` was the one before it — written on #714's branch and delegating its command path to `run_grader`. `discussion_post_render.py` was the one before it — written on #676's branch and calling `use_utf8` from its direct command path. `docx_word_probe.py` was the one before it — written on #424's branch and calling `use_utf8` from its direct command path. `discussion_reply_scan.py` was the one before it — written on #399's branch and delegating its command path to `run_grader`. `voice_corpus.py` was the one before it — written on #388's branch against a base that already carried this rule. `guidelines_build.py` was the one before it — written on #383's branch on the same terms, and **it is the first to have arrived without naming itself here**: it carries a command line and calls the line correctly, so `test_console_codec.py` stayed green while this sentence went stale on `main`, which is that check asserting a floor working exactly as documented one paragraph above. It was caught by #388's branch running the freshness gate mid-session and reading the merge rather than trusting it, and **git could not have caught it** — #383 never touched this sentence, so there was nothing to conflict with, which is [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180)'s *byte-identical* trap arriving in its quieter form: not two branches writing the same figure, but one branch writing none. `tracker_freshness.py` was the one before that — written on #320's branch on the same terms. `tracker_merge_receipt.py` and `tracker_branch_scope.py` were the two before it — written on one #290 branch on the same terms. `closing_keyword_scan.py` was the one before them — written on #183's branch on the same terms. It read 30, and `refusal_scan.py` was the one before it — written on #131's branch against a base that already carried this rule. It read 29, and `cdc_percentile.py` was the one before it — written on #123's branch against a base that already carried this rule. It read 28, and `case_study_scan.py` was the one before it — written on #277's branch against a base that already carried this rule. It read 27, and `name_index.py` was the one before it, written on #141's branch on the same terms. It read 26, and `tracker_bodies.py` was the one before it, written on #130's branch on the same terms. It read 25, and `tracker_scan.py` and `checks_ledger.py` were the two before it — written on separate branches, on the same day, against a base that already carried this rule, so neither could arrive the way the sixteenth and seventeenth did. It read 23, and `reference_scan.py` was the one before them, on the same terms. It read 22, and `research_ledger.py` was the one before that. It read 21, and `docx_read.py` and `docx_write.py` were the two before it, on one branch against a base that already carried the rule too. It read 19, and it read 17, and #83 added two at once — `guidelines_recs.py` and `threshold_sheet.py`, on one branch, so neither could arrive the way the fifteenth and sixteenth did.** **Those two branches are why the sentence above passed through 25 rather than 24, and the way that was nearly missed is worth more than the number.** Each branch moved 23 to 24 and named its own tool as the most recent. The *naming* halves differed, so git conflicted and a person had to look; the two `**24**`s were **byte-identical**, so git merged that one silently and the count was wrong in a tree neither branch had ever produced. [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180)'s subject, and [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s *the merge is the unguarded moment* arriving on a **figure** rather than on an import — where no suite can catch it, because `test_console_codec.py` asserts a floor. It was caught only because the neighbor sentence forced the look, which is the argument for keeping the pair in one paragraph and is the second time this exact sentence has recorded it.

**Correction, 2026-09-05:** #901 supersedes the first sentence of the preceding paragraph and the
2026-09-02 correction: `uptodate_store.py` and `uptodate_sheet.py` are now the most recent direct
commands, and both call `use_utf8` from that path. `aar_scan.py` preceded them. The remaining order
in that paragraph is historical.

**Correction, 2026-09-08:** `case_study_render.py` is now the most recent direct command and calls
`use_utf8` from that path. The preceding order remains historical.

**Correction, 2026-10-11:** `post_text.py` is a direct command; its command path calls
`use_utf8()` and then `require_python_floor()` before building a plain Canvas comment.

**Correction, 2026-10-11:** `voice_read.py` now has a direct quote-check command; its command path
calls `use_utf8()` and then `require_python_floor()` before parsing or reading inputs.

**Correction, 2026-09-08:** `post_html.py` is now the most recent direct command and calls
`use_utf8` from that path. The preceding order remains historical.

**Correction, 2026-09-10:** `suite.py` is now the most recent direct command and calls `use_utf8`
from that path. The preceding order remains historical.

**Correction, 2026-09-10:** `tracker_filed_from.py` is now the most recent direct command and calls
`use_utf8` from that path. The preceding order remains historical.

**Correction, 2026-09-11:** `pdf_engine.py` is now the most recent direct command and calls
`use_utf8` from that path. The preceding order remains historical.

**Correction, 2026-09-11:** `day_file_text.py` is now the most recent direct command and calls
`use_utf8` from that path. The preceding order remains historical.

**Correction, 2026-09-12:** `command_tool_roster.py` is now the most recent direct command and calls
`use_utf8` from that path. The preceding order remains historical.

**Correction, 2026-09-17:** `form_sections.py` is now the most recent direct command and calls
`use_utf8` and `require_python_floor` from that path. The preceding order remains historical.

**Correction after the 2026-09-17 entry:** `claim_ledger_census.py` is now the most recent direct command and
calls `use_utf8` and `require_python_floor` from that path. The preceding order remains historical.

**Correction, 2026-10-03:** `cpt_descriptor_agreement.py` is now the most recent direct command and
calls `use_utf8` and `require_python_floor` from that path. The preceding order remains historical.

**Correction, 2026-10-03:** `compaction_reminder.py` and `install_compaction_reminder.py` are the
new direct commands for #1206; both call `use_utf8` and `require_python_floor` from that path.

**Correction, 2026-10-17:** `memory_index.py` is a direct command for #1707; its command path calls
`use_utf8()` and then `require_python_floor()`.

**Correction, 2026-10-19:** `backslash_pair_hook.py` is now the most recent direct command
and calls `use_utf8()` then `require_python_floor()` from that path.

**Correction, 2026-11-10:** `em_audit.py` is a direct command; its command path calls
`use_utf8()` then `require_python_floor()`.

**Correction, 2026-11-11:** `preapproval_answers.py` is a direct command; its command path calls
`use_utf8()` then `require_python_floor()`.

### Memory index

Claude Code loads the auto-memory index `MEMORY.md` into every session and cuts it at its line and
character limits. [ADR 0391](docs/adr/0391-the-memory-index-keeps-everywhere-rules-flat-and-files-situation-memories-under-generated-subject-lists.md)
keeps memories that apply in every session as flat lines and files situation memories under one line
per subject, each pointing to a generated list in the memory folder's `subjects/`. The filing rule
and the fixed subject table live only in [docs/agents/memory.md](docs/agents/memory.md).

```bash
python tools/memory_index.py <MEMORY.md>                          # report
python tools/memory_index.py <MEMORY.md> --write                  # rebuild the lists and flat lines
python tools/memory_index.py <MEMORY.md> --write --install-rule   # also insert the rule block
```

Exit 0 means no memory is unplaced, 1 means at least one is, and 2 means the index, its rule block
markers, or the tracked rule could not be read; the module docstring defines unplaced. A memory
with no `subjects` header keeps its existing flat line verbatim, and lines that link no memory file
are kept as written. `project_context` reads `MEMORY.md` and every subject list as one index, and the after-action review
records each subject list's size and fails an unplaced memory. The complete boundary belongs to
`memory_index.DECLARED_LIMITS`; this section copies none of its rows.

### Compaction reminder

`tools/compaction_reminder.py` runs at Claude Code's `SessionStart` boundary and emits
`hookSpecificOutput.additionalContext` only for the `compact` source, including subagent sessions.
It points to [AGENTS.md standing rule 7](AGENTS.md), the canonical instruction. Its complete
boundary belongs to `compaction_reminder.DECLARED_LIMITS`.

`python tools/install_compaction_reminder.py` installs that rule from the owning checkout into
a marked block in the user-level Codex `AGENTS.md`, preserving every other line. The installer
records the dated live Codex admission attempt; delivery was not established, so it writes the
rule only and registers no Codex hook. Repeating it refreshes only its own block.

### Examination scheme

`python tools/exam_scheme.py <every final note.md>` is the Required physical-examination check
beside the note graders. It resolves the owning checkout's profile (or accepts `--profile`), checks
quadrant wording only in examinations for a saved `nine regions` scheme, and has no mirror rule
for `four quadrants`. Run it before a batch Review sheet is built and before a standalone note's
go-ahead. It prints notes supplied/read, examination sections found, and
`run_grader.format_unread_remainder`'s line; findings exit 1, unread input exits 2, and a complete
clean read exits 0. Its module docstring declares the recognized section boundaries and clinical
limit; `tools/test_exam_scheme.py` exercises the public command.

### Suite run

`tools/suite.py` is the one complete-suite interface. It discovers the `test*.py` population under
`tools/` once, accounts for every discovered test ID, and runs each `TestCase` class as one unit.
The ordinary command uses three quarters of `os.cpu_count()` as measured in [ADR 0164](docs/adr/0164-the-suite-runs-through-one-module-that-accounts-for-every-discovered-test.md):

```bash
python tools/suite.py
```

Use `--jobs 1` to reproduce a failure in the calling process with unittest's traceback output.
`suite.DECLARED_LIMITS` owns the complete boundary for hangs and discovery's population; this
section copies no row.

**It read 15, and the sixteenth arrived the same day from the other direction.** `tools/anchor_scan.py` was written on [#124](https://github.com/mshamblin5150-code/clinical-skills/issues/124)'s branch while this rule was being written on #150's, and the two merged an hour apart. **Neither branch's suite failed; the merged tree's did** — the new tool did not import a helper that did not exist when it was written, and nothing either side ran could have seen it. That is [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s *the merge is the unguarded moment*, arriving on the mechanism built to make a fifteenth tool impossible to miss and catching the sixteenth one commit late.

**#150 fixed the process's *output* codec, and the *input* end of the same boundary was wrong in three places until 2026-08-18.** `subprocess.run(..., text=True)` with no `encoding` decodes with the **locale** codec, which here is cp1252 -- so a tool reading `git` output dies on any byte cp1252 has no mapping for. `phi_scan._git` named `encoding="utf-8", errors="replace"`; `spelling_scan._git` and both of `skills_mirror.py`'s call sites did not.

#1520 extends the same `use_utf8()` call to stdin: UTF-8 hook payloads and piped text now decode as sent, with replacement for an invalid byte and the same error-handler fallback when the codec will not move. Command-path coverage comes from `EveryToolTakesIt`; a caller importing a tool's `main()` still owns its streams.

**What tripped it is the part worth keeping.** A paragraph in this file documenting `docx_read.py`'s homoglyph map -- which has to contain the homoglyphs in order to describe them -- was staged, and `spelling_scan`'s pre-commit run died inside `staged_additions` with `'NoneType' object has no attribute 'splitlines'`, on a `_git` that had already raised `UnicodeDecodeError` in a reader thread. **The commit went through**, because `spelling_scan` is advisory and the hook ORs its status away: **an advisory check that crashed is indistinguishable from one that passed.** Describing the rule broke the tool that checks the rule, which is `differential_scan`'s [#153](https://github.com/mshamblin5150-code/clinical-skills/issues/153) arriving on a different module.

**It cost a real finding, which is the argument for the test rather than for the fix.** With the scan dead, `licence` landed in `skills/practicum-case-study/SKILL.md` -- a form already on standing rule 4's table, and the same one [#73](https://github.com/mshamblin5150-code/clinical-skills/issues/73) recorded as its thirteenth instance. **Neither net caught it**: the staged scan crashed, and `--all` walks `git ls-files`, so it cannot see a file until the commit that makes it tracked. `TheOtherEndOfTheSameBoundary` in `tools/test_console_codec.py` walks literal `subprocess` call shapes in `tools/` by AST and asserts each recognized decoder names both its encoding and its `errors`. **For the whole time this paragraph credited that walk with holding the boundary, its predicate was blind to an `encoding=`-only call**; ADR 0123 widened the predicate and the real `tracker_branch_scope` call went red before the shared bytes reader removed it. The walk states a floor: a decoder assembled at run time remains invisible, so no prose claims that another site cannot arrive quietly.

**Two things it does not reach, and both follow from the placement rather than being oversights.** A tool that printed *before* `main` would print through the old codec — nothing here does, checked by AST, and an `argparse` error is written by `argparse` to a stream already reconfigured. And **a caller that imports `main()` rather than running the script gets no protection at all**, which is every command-line test in `tools/`; that is why they still redirect into a `StringIO` happily and why #150's end-to-end case had to be a subprocess.

**`icd10_lookup.py` was safe, and not for the reason #150 assumed** — it prints tabular notes as well as descriptors, and only the descriptors are ASCII. The counts, the date and the nine code points are in that module's own docstring and **deliberately not restated here**, on `spelling_scan --record`'s terms: [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) is one figure that went stale across many files at once, and a number is cheapest to keep true where the code that produces it lives. **The count of places is deliberately not restated here**, because #143's own headline figures have since gone stale twice over — 31 became 34, and 34 is 37 today across six fixture sets — which is the ticket demonstrating its own thesis on itself.

### Grader conformance

`tools/grader_conformance.py` holds reusable public-seam checks for the command graders. `for_module` is universal by convention for members of that family: it binds their runner delegation, row vocabulary, redaction, exit precedence, and the empty-population behavior declared by `run_grader.EMPTY_POPULATION_POSTURES`. Each member's test module supplies the synthetic empty input and, for a `not-scanned` posture, its one-member twin; the mapping owns the declarations and this section copies no row. `gate_conformance` is opt-in and a test module must name its membership explicitly, because a boolean on `Scan` is not necessarily a report gate. `unread_remainder_conformance` is likewise opt-in: each member supplies a real unread input and its readable twin, and the generated case pins the nonzero/exit-2, finding/exit-1, and zero/exit-0 triplet plus the shared report line.

Generated cases are bound as `GraderConformance`, `GateConformance`, and `UnreadRemainderConformance`; `tools/test_suite_ids.py` proves their discovered IDs re-run, while `grader_conformance.DECLARED_LIMITS` owns the remaining boundary.

The distinction comes from the whole-family shape read recorded in [ADR 0080](docs/adr/0080-a-gated-row-set-is-declared-per-gate-and-guarded-by-an-opt-in-walk-in-the-shared-conformance-kit.md). The discussion scanners use booleans to suppress report rows, while `case_study_scan` uses banner flags that append prose and suppress nothing; other riders may have no boolean field at all. Applying the gate walk automatically would therefore grade a correct banner shape as defective. Opting in lets the discussion pair share one report-width rule without asserting that every grader must adopt their boolean-gate arrangement or the nullable-sentinel arrangement refused by [ADR 0071](docs/adr/0071-a-gated-row-set-is-derived-from-its-sentinel-and-guarded-by-a-walk-in-its-own-module.md).

The shared gate walk proves that each declared gate changes only its declared fields and finding kinds. A fully omitted group says `not graded`; a partial gate instead keeps the qualified count it read. It does not prove command-line reachability or general exit status; the empty-population case separately drives that one declared behavior through each member's real load and grade. Each opting-in module owns the rest through real-fixture positive controls and a `HANDLERS` pair in its test module.

### Corpus census

Several claims in [clinical-note](skills/clinical-note/SKILL.md) are counts over the clinician's shorthand corpus, and rulings have turned on them. `tools/corpus_census.py` recomputes all of them:

```bash
python tools/corpus_census.py
```

It reads `scratch/day-file-text/` — gitignored PHI — and **prints counts only, never matched text**, so its output is safe to paste into a ticket. Run it before relying on a figure again, and whenever the corpus grows.

**Since #93 that path resolves through the checkout that owns this tree, so the command above works from a worktree with no argument.** It used to resolve from the module's own location, which in a worktree is a `scratch/` that has never existed — #78 was blocked on exactly that and got its figures by typing the main checkout's path. See *Corpus resolution* under the PHI hook.

Its extractors are covered by `tools/test_corpus_census.py`, which runs against the committed PHI-free fixtures and never touches `scratch/`:

```bash
python tools/suite.py
```

Stdlib only — no package manager and no lockfile, and the census is not worth introducing either.

**That sentence used to bundle a third thing, and the three were never coupled.** It read *"no package manager, no lockfile, no CI in this repo"*, and the reason written down was about dependency machinery — which CI here carries none of. [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86) reversed the CI clause and left the other two standing; see *Continuous integration* below and [ADR 0002](docs/adr/0002-ci-runs-the-suite-at-the-merge.md).

**The PDF-opening exceptions need PyMuPDF.** They are `tools/guidelines_extract.py`, `tools/guidelines_recs.py`, `tools/threshold_sheet.py`'s citation tier 2, and `tools/render_scan.py`. Reading a PDF is not something the standard library does, so `tools/icd10_build.py`'s *"Stdlib only, like everything in `tools/`"* is no longer true of the directory.

**It read five until [#108](https://github.com/mshamblin5150-code/clinical-skills/issues/108) removed the two duplicate text readers.** `uspstf_table.py` and `guidelines_catalog.py` now consume #80's extracted text and manifest; `pypdf` has left the tree, and one module owns page decoding, glyph repair and boilerplate stripping. `guidelines_recs.py` still opens PDFs for table geometry and `threshold_sheet.py` still renders the cited page through an independent path, so neither is a duplicate of the text extractor. Each PyMuPDF import sits inside the function that opens the file rather than at module scope, so importing the modules still needs nothing installed. The consumer-required `render_scan.py` command does need PyMuPDF at runtime; its tests install a fake public interface instead.

**That sentence was false for one class, and the first CI run is what found it.** `tools/test_threshold_sheet.py`'s `TheRenderedPageEscapeHatch` calls `gate_citation_tier2`, which returns early with `pymupdf is not installed` — so on a clean machine one test failed outright and **two others passed for the wrong reason**, asserting `rendered == 0` against a gate that short-circuited before it could count anything. The maintainer's machine has PyMuPDF, so no local run could ever have shown it; #86's very first run on a bare Windows runner did, at 1,126 tests. The class now skips as a whole rather than in part, because a partial run here reads as a pass. **The honest form of the claim is that the suite runs with nothing installed and four tests skip when it is absent**, not that it needs nothing.

### Day-file text

`tools/day_file_text.py` is the sole writer that carries a day file into
`scratch/day-file-text/`. It reads page text through `page_text`, renders textless pages through
`page_image`, and waits for a `page-N.txt` transcription beside every retained `page-N.png` before
assembling the corpus file. The shift's source digest, rendered pages, and transcriptions live under
`scratch/runs/shift-<date>/day-file/`; the command refuses a different source for the same date and
a different existing corpus file unless `--force` is explicit. Status 0 means the text was written
or was already byte-identical, 1 means listed pages await reading, and 2 means no text was produced.
Its output contains counts and paths, never extracted or transcribed text.

### Filled-vitals census

`tools/visit_times.py` owns the shared visit-times row called on every invocation by
`filled_vitals_census.py` and `differential_scan.py`. It independently resolves the posted
notes, accepts `--note` for a standalone run, and reports counts by default (`--show` is private).
Its complete reading boundary belongs to `visit_times.DECLARED_LIMITS`.

**File attribution:** findings, reader candidates, and unread remainders carry
checked file labels beside their row counts. `run_grader.artifact_label` owns the
pasteable naming rule; `--show` finding lines carry real filenames. Zero and
ungraded rows keep their existing output. [ADR 0314](docs/adr/0314-a-run-grader-names-a-note-in-pasteable-output-only-when-the-code-has-checked-the-name-s-shape.md)
records the boundary.

The complete boundary of a clean result is declared in `filled_vitals_census.DECLARED_LIMITS`.

The census prints each note's `GENERATION:` line and compares those lines with the run's `shift-summary.md`. Missing or mismatched lines are findings; an absent summary at `--submission` is incomplete coverage, with findings taking precedence. Proposed names require private `--show` output. The tier-item parser's boundary belongs to `shift_summary.DECLARED_LIMITS`.

Its ADR 0230 candidate walk counts height and weight labels followed by numbers per class per note inside the asserted block. Strict-reader misses enter the shared unread remainder; `fixtures/slot-form-run` carries one, `peds-bp-case-05`'s decimal-inch height, while the fixture remains untouched. That run exits 1 rather than 2 since ADR 0309, because `hedged-dx-case-03` predates the committed CDC calculator and fails the BMI row.

The **BMI** row is [ADR 0309](docs/adr/0309-a-delegated-answer-never-decides-what-a-written-rule-already-settles-and-a-missing-bmi-code-is-refused.md)'s, built on [#1461](https://github.com/mshamblin5150-code/clinical-skills/issues/1461). It reads given and filled values alike: `tools/bmi_codes.py` computes each note's BMI from the height and weight it states and names the `Z68` band and `E66` family a graded-range BMI owes. Its reading boundary belongs to `bmi_codes.DECLARED_LIMITS`.

`delegated_answers.py` grades each run's written rule, note and section pointers, and the separate
`answer-reader/read.json` verdicts under ADR 0413. Its gate returns finding, report and unread-answer
count; both note graders combine that disjoint population in their single remainder. Clinical
approval preparation runs the same gate before the ask. The shown-answer check shares the clinical
transcript observation and uses the answer file's own last-change boundary; readable missing lines
refuse and unreadable transcripts record incomplete. `reader_brief` limits the separate reader's
input to answer lines and current named sections. The record shapes and repair procedure live in
clinical-note's delegated-answer section; the complete boundary belongs to
`delegated_answers.DECLARED_LIMITS`.

The corpus census reads the clinician's shorthand. This one reads **a run's finished notes**, and it exists because [#67](https://github.com/mshamblin5150-code/clinical-skills/issues/67) is a defect no single note contains: nine notes each filling a plausible vital set, and one patient described nine times.

```bash
python tools/filled_vitals_census.py <a run directory>
python tools/filled_vitals_census.py fixtures/filled-anchor/notes   # the committed evidence
```

It counts only what a tier block **declares filled** — `clinical-note`'s own `BP 142/88 filled` form — so given vitals stay out of the numbers, and a run that stops writing values into the block reads as having filled nothing rather than as having passed.

**Counts only by default, and that is load-bearing here rather than conventional.** A run directory lives under `scratch/` or `output/` and is a patient record. Nothing it prints without `--show` is a measured value, so its output is safe to paste into a ticket; **`--show` output is PHI on `harvest_review.py`'s terms** — read it, do not paste it.

**Three rows are graded now**, and two of them are [#97](https://github.com/mshamblin5150-code/clinical-skills/issues/97)'s ruling of 2026-08-17: `fixtures/day-b` **B13** (no two notes share a filled height-and-weight pair), **B17** (filled pressures may not land not-normal far more often than a fair split explains) and **B18** (every filled height's clause names an age and a sex). **Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a violation, **2 for every way of not having scanned**, including **a `FILLED·asserted` key sitting outside the block that was read** and **no note declaring a filled height or a filled pressure**. That second limb is `scratch/day-a-run-2`'s real shape — eleven notes, nothing filled — and without it such a run reports a clean set of rows it was never measured by. **Where a violation and an ungraded set both hold, 1 wins**, on `differential_scan.py`'s ordering.

**The denominator every graded row divides by is whatever the parser found, and it used to be able to shrink in silence** — [#204](https://github.com/mshamblin5150-code/clinical-skills/issues/204), ruled by the clinician on 2026-08-19. The block ended at the next line starting `FILLED`, which includes `FILLED·asserted` itself, so on the **repeated-key** form — one key per item, which is how `skills/clinical-note/SKILL.md`'s own worked examples write a multi-item block — the first declaration swallowed nothing and every one after it was read as a block that ended where it began. **B13, B17 and B18 are all set-shaped**, so a hidden declaration does not fail them; it shrinks them, and a shrunken denominator makes a violation *less* likely rather than more. The counts are the command's to state and are deliberately not restated here.

**The ticket says two forms are live; there are three, and the third is in the committed evidence.** `case-07` and `case-08` write the key **alone on its line** with its items beneath, which happened to read correctly and so was never noticed. All three read now. **Reading them is not the ruling** — the ruling is that a `FILLED·asserted` key the read block does not contain is **counted, printed on every run, and refused**: `#177`'s arrangement for the exit status, [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s for the printed line, and **1 still wins over 2** on `differential_scan.py`'s ordering, with the floor note riding along so the finding reads as a floor. Option 1 alone would have left the tool silently tolerant of a fourth form nobody has written.

**A second live defect on the same parser came out of it, and it is the one worth copying.** A tier block opened on any key at **column 0** — and note prose is hard-wrapped, so `case-04` lands `FILLED·asserted.` at column 0 far above its tier block. The parser took the prose one, so **that note's real block was never read and most of its body was read as declared content** — which is precisely the failure the module's docstring says the column-0 rule prevents, sitting in the committed set the whole time. A key now has to **head** a line: end of line, or an aligned column of two or more spaces. **Every figure over the twelve is unchanged** by all of it, checked cell by cell before the rule was believed, which is why this is a parser repair rather than a re-measurement of #67's evidence.

**The two block boundaries take opposite strictness, and the symmetry was written first and was wrong.** A **start** that matches too readily opens a block on prose and reads a note body as declared content; an **end** that matches too *reluctantly* never closes the block and reads the tiers below it as declared content. So the start took the heads-a-line rule and the end kept a bare word boundary — and the first version applied it to both, which stopped a single-space `FLAG BP 151/93 undiscussed` closing the block and read that **given, flagged** pressure as filled, with the coverage row reporting a clean scan over it. Caught by the spec axis of `/code-review`, re-derived before it was believed, and pinned by a class asserting both directions. **The lesson is the one this file keeps recording**: the safe direction of a rule is a property of the rule and not of the pair it belongs to, so a boundary is not the mirror of its twin.

**#97's own objection was that no N could be grounded, and that was true of a count and false of a false-alarm rate.** The corpus splits about evenly at 130/80, so an honest set of filled pressures should land like that many coin flips; what the clinician chose was **how often an honest run may be failed for nothing** — 2%, putting the cut at 8 of 9. **Six of nine passes deliberately**: it is a coin-flip outcome one time in four, and a bar failing it fires on an honest set at the rate warnings stop being read. **The height half needed no threshold and got none** — repetition is still not graded, because `clinical-note` blesses it where the encounter supplies no habitus datum *and* forbids the only remedy a repetition bar would leave.

**Run it against `fixtures/filled-anchor/notes` and it exits 1, which is worth knowing before reading a non-zero as breakage.** **5 of its 9 heights name no age and sex and the other 4 already write the compliant form**, two with a percentile; its pressures clear B17. Since ADR 0309 case 5 also fails the BMI row, a record predating #46 and not edited for it. **The obvious explanation is wrong and was published wrong first** — that set is day-b run 1, predating drift row 19, so the prediction was that all nine fail. Four do not. The prediction came from two notes during #97's grilling and was corrected by running the scanner over twelve, which is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137) a further time and is why the compliant form is worth naming: **B18 asks for something this skill has already produced unprompted.**

Covered by `tools/test_filled_vitals_census.py`, which runs against the twelve committed notes and pins the figures #67, #69 and #97 rest on, so editing that run record fails a test rather than quietly voiding an argument.

### Specificity scan

**File attribution:** findings, reader candidates, and unread remainders carry
checked file labels beside their row counts. `run_grader.artifact_label` owns the
pasteable naming rule; `--show` finding lines carry real filenames. Zero and
ungraded rows keep their existing output. [ADR 0314](docs/adr/0314-a-run-grader-names-a-note-in-pasteable-output-only-when-the-code-has-checked-the-name-s-shape.md)
records the boundary.

The complete boundary of a clean result is declared in `specificity_scan.DECLARED_LIMITS`.

Before the `icd10-cpt` step-4 boundary, relaxed-prefix code-entry and `SPECIFICITY`-field candidates are counted independently of the strict worksheet grammar. Their unmatched forms and step-4 heading near misses enter the shared unread remainder; listing-shaped strict entries after `icd10-cpt` step 4 remain the declared coverage floor beyond that candidate population. The report also counts readable non-template block headings without grading them.

The filled-vitals census reads a `clinical-note` run. This one reads an **`icd10-cpt` run**, and it is `fixtures/filled-anchor` **C5** made runnable — [#56](https://github.com/mshamblin5150-code/clinical-skills/issues/56).

```bash
python tools/specificity_scan.py <a run directory>
```

**One enforced test and one advisory surface.** A `SPECIFICITY` flag must carry substance beyond its keyword — a bare `complete` and a bare `needs:` both fail. A code whose **official descriptor** says `unspecified` or `not specified` may read `complete` only with a substantive reason explaining why nothing the bedside can supply would move it; the scanner counts that shape for a reader and does not fail it automatically. The enforced test is there because *the reason is the evidence the check happened*: nobody writes `Z98.51 has no further axis` without having looked at `Z98.51`'s axes, and anybody can write `complete`.

**Counts and checked file labels by default**, on `filled_vitals_census.py`'s terms and for its reason — a run directory under `scratch/` or `output/` is a patient record, and a code with its descriptor is a diagnosis attached to an encounter. **`--show` output is PHI**: read it, do not paste it.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a C5 failure, **2 for every way of not having scanned**: no directory, no worksheets in it, no argument, no recognized for-entry flag, or recognized for-entry codes with an unread remainder. That is `guidelines_search.py`'s arrangement rather than `filled_vitals_census.py`'s, because a run whose output landed elsewhere would otherwise report a clean set of flags.

Covered by `tools/test_specificity_scan.py`, which builds synthetic worksheets in this file and a temp directory. **That used to be because there was no committed `icd10-cpt` run to test against, and since [#124](https://github.com/mshamblin5150-code/clinical-skills/issues/124) there is** — `fixtures/filled-anchor/run-2/`, twelve worksheets. The tests stay synthetic anyway, on `test_icd10.py`'s reasoning: a test reading the run its own row graded would pass for two reasons, one of them being that the run and the scanner are wrong together. What the committed run buys is that **C5's verdict is re-derivable rather than merely cited** — one command over a directory a reader can open, with the paired-flag numerator and unpaired-code remainder printed beside it. One test reads `skills/icd10-cpt/SKILL.md` and asserts the template says what the scanner checks, on `test_spelling_scan.py`'s reasoning: a scanner that has drifted from the file a reader opens is worse than none, because it reads as agreement.

### Medatrax Entry copy

`python tools/entry_copy.py --check <finished note paths>` checks derivation and the four-section split without creating a copy; `approval_record.approve` runs the same check for `batch-shift` and `clinical-note`. The writing route removes any prior derived copy on every refusal; `--check` writes and removes nothing, as ruled by [ADR 0385](docs/adr/0385-the-entry-copy-check-never-writes-or-deletes-a-copy.md).

`python tools/entry_copy.py <finished note path>` writes `entry-copies/<note filename>` beneath the finished note's directory, including for a finished note returned to an existing run. It removes each welded `NOT CODED:` clause through its semicolon or sentence-ending period while keeping surrounding prose. It requires each of the four Plan labels named in [ADR 0254](docs/adr/0254-the-note-entered-in-medatrax-is-a-derived-entry-copy-and-its-plan-takes-four-labels.md) exactly once. Within the Plan, any line whose text before its first colon is four words or fewer must be one of those labels or `Sig`, `Dispense`, or `Refills`. A failed label check or surviving `NOT CODED` mark exits nonzero and removes any prior derived copy at that path. The source note remains the submission fingerprint population; the derived file is one directory below it. `tools/test_entry_copy.py` exercises the command and names the committed fixture notes whose preserved Plans it refuses.

The Entry copy applies portal-character substitutions supported by a measured verdict and refuses unmeasured non-ASCII characters in pasted sections. Its complete boundary is `entry_copy.PORTAL_VERDICTS`; this section does not duplicate the table.

### Artifact repair chain

Placement fixes the initial digest. Before dispatching a repair, the orchestrator runs `artifact_repairs.py begin <run> <file> --scope <scope.json>` against that chain end; the retained bytes make a scope declared after editing refuse. `compare <run> --after <file>` consumes the open begin, keeps both copies, and records its measured result even when a protected population changed without permission. `differential-text` names the complete differential prose; existing ledgers using the former name still grade. Default comparison output is counts; `--show` and `report <run>` are private. Report includes failed repair IDs awaiting the clinician's ruling. `re-scope` names one failed ID, a scope including the old scope, and a whole clinician reply verified against the retained evidence. It appends acceptance while preserving and re-measuring the failed record. An unaccepted failure, open begin, altered evidence, or file outside its chain blocks completion. Restore a snapshot through a begun and compared reversal before starting another pass. Every ledger mutation holds the exclusive `artifact_lock`; a concurrent writer exits 2 with a retry message. Passes return artifacts to the orchestrator, which alone runs these commands. Standing rule 6 owns the route and `artifact_repairs.DECLARED_LIMITS` owns its boundary.

### Medatrax form sections

`python tools/form_sections.py <entry-copies/note-N.md>` derives the four form strings using `note_grammar.parse`. It writes `private/form-sections/note-N.json` only when absent; when present it compares and reports differences without grading or overwriting the evidence. Explicit `--replace` replaces it. The command reports the line count and length of all six buckets and the shared unread remainder. The limits belong to `form_sections.DECLARED_LIMITS` and `note_grammar.parse`'s public contract, not a second list here.

### Differential scan

The informational Objective/proposed-item join reports a never-graded count and private
`--show` pairs. Its name extraction and recognition ceiling belong to
`differential_scan.OBJECTIVE_PAIR_LIMITS`, `PROPOSED_ACTION_LEAD`, and `PROPOSED_NAME_END`.
The count changes no exit status; batch-shift invokes it per note as a separate handoff,
and the clinician rules the listed pairs at the go-ahead under ADR 0433.

**File attribution:** findings, reader candidates, and unread remainders carry
checked file labels beside their row counts. `run_grader.artifact_label` owns the
pasteable naming rule; `--show` finding lines carry real filenames. Zero and
ungraded rows keep their existing output. [ADR 0314](docs/adr/0314-a-run-grader-names-a-note-in-pasteable-output-only-when-the-code-has-checked-the-name-s-shape.md)
records the boundary.

The specificity scan reads an `icd10-cpt` run. This one reads a **`clinical-note`** run. It makes drift row 22's mechanical limb runnable — [#68](https://github.com/mshamblin5150-code/clinical-skills/issues/68), rebuilt on [#153](https://github.com/mshamblin5150-code/clinical-skills/issues/153) — adds [#164](https://github.com/mshamblin5150-code/clinical-skills/issues/164)'s declared QA floor for row 13, and supplies [#192](https://github.com/mshamblin5150-code/clinical-skills/issues/192)'s mechanical floors for rows 23 and 24.

```bash
python tools/differential_scan.py <a run directory>
```

**The row-13 and row-23 QA checks share one visible population.** The command counts numbered items inside the two template-labeled Differential blocks, then counts how many carry the required `Name - CODE` slot. A missing slot fails both floors; prose in place of a numbered block, noncontiguous numbering, or one numeral opening several pinned entries fails row 23. The report names the block and note coverage and always says that diagnoses elsewhere in the Assessment and clinical likelihood order still require a reader. If no labeled population can be read, the command exits 2 rather than printing a clean result. A confirmed finding wins over that not-run condition, so the qualification never suppresses the defect it was meant to explain.

**Row 24 reads the same run's physical `FILLED·proposed` openers.** It fails a guideline verdict on a continuation line, a known population-or-threshold subject with no tail, an unknown copied USPSTF topic title or a grade or year that disagrees with a row under that exact title (case and whitespace folded), and a threshold source, class or value the named sheet does not hold. A missing tail on any item whose dependency cannot be decided from its subject is reported as a candidate and never changes the status. The sheet join is a mechanical floor; population wording and applicability to the patient remain a reading. Old untitled USPSTF citations are not graded before the registered approval cutoff. An undated sheet row is compared on grade alone and labeled. Lexical no-row and no-shipped-sheet contradictions are reported, never graded. Compared tails and each un-compared category have separate count lines.

**One test, and it needs no reader.** No code marked `NOT CODED` anywhere in a note may sit in an entry's **code slot** — the position after the hyphen that pins a code to its label. #68 was filed over a naming question and closed a hole that was not about naming: one run produced three renderings of one rule, **all three kept the refused code out of the slot, and nothing required them to.** A fourth putting `M86.9` after the hyphen with the refusal in a footnote would have satisfied every row this repo had while asserting a disease nobody established.

**What it cannot reach is row 22 itself, row 13's wide boundary, row 23's clinical ordering, or row 24's applicability judgment, and that is permanent rather than pending.** Deciding whether `Pain in right leg` is what `M79.604` says is a comparison of a label to a descriptor, and paraphrase is permitted — `Mild dyspnea - R06.02` and `Shortness of breath - R06.02` are both correct. Deciding whether a line under another Assessment heading is a diagnosis or reasoning, whether the ranking is clinically right, and whether a recommendation applies to this patient are clinical readings. **A clean scan is not a walked row**, `skills/clinical-note/SKILL.md` says so beside the command, and tests assert that residue remains visible.

**A refusal is the welded pair `NOT CODED: <code> <descriptor>, <reason>`, and nothing else is read as one.** #153 is why, and the first version's rule — *the last code before the mark on the same physical line* — was a guess that failed in both directions. Hard-wrap a rationale and the refusal became **invisible**: `codes marked NOT CODED 0`, exit 0, a silent pass. Write a drift-row-22 verdict *about* the rule and the note was read as refusing its own final diagnosis: exit 1, and the finding false. **Describing the rule was what broke it**, which is `phi_scan`'s self-exemption problem inverted. Four things carry the fix and dropping any one reopens a symptom — the welded pair; **a pipe table skipped outright** because in a note a table is the drift matrix and never an entry; **a form inside backticks read as a mention rather than a use**, which is `spelling_scan.py`'s rule adopted whole and is the limb that reaches a loose *sentence* about row 22 rather than a table (without it symptom 2 stops being a false exit 1 and becomes a false exit 2, which is quieter rather than fixed — caught in review); and **a conclusion read by position rather than punctuation**.

**The form was not invented for the fix.** `icd10-cpt` step 4 has always written it, and all twelve worksheets in `fixtures/filled-anchor/run-2/` use it and nothing else; `clinical-note` was the outlier writing the code first. Checked before the ruling rather than assumed.

**A run in the retired form exits 2, and a real run is why that limb had to be *any* bare mark.** The guard first fired only where a run had no welded refusal at all; a `day-a` run cleared it on a handful of welded refusals while the rest went unread beneath a printed `row 22 - refused code in a slot  0`. That is the partial-coverage-reading-as-complete shape, not a partial success, and it was caught by pointing the tool at a real run rather than by a fixture. **The counts are stated once, in `fixtures/day-a/assertions.md`, and deliberately nowhere else** — they were measured against a directory under `scratch/`, so nothing committed re-derives them, and [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) is what one unre-derivable figure copied into many files becomes. The behavior is pinned by a test instead.

**It no longer grades `fixtures/hedged-dx` run 1's case 2, and that is a reclassification rather than a lost finding.** That note is the shape #68 was filed over and the scanner used to catch it; its refusal is in the retired form, so the run now reads as unscanned. **N1 is still failed by that run**, by a reader, and `fixtures/hedged-dx/assertions.md` records which.

**Counts and checked file labels by default**, on `filled_vitals_census.py`'s and `specificity_scan.py`'s terms and for their reason: a run directory under `scratch/` or `output/` is a patient record, and an entry label is a diagnosis attached to an encounter. **`--show` output is PHI**: read it, do not paste it.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a definite row 13, 22, 23 or 24 violation, **2 for every way of not having scanned**, including **no differential entry, no numbered item in a labeled block, and any bare `NOT CODED` mark**. Row-24 candidates never change it. Those limbs matter because an unread shape would otherwise report zero and look like a pass. **Where a violation and an incomplete scan both hold, 1 wins** — returning 2 would file the strongest thing known about the run under the weakest heading — and the report retains the incomplete counts so the finding reads as a floor rather than the whole. That ordering is deliberate and it is the one limb here that departs from `block_scan.py`, where 2 is reserved for total absence.

**Run it against `fixtures/filled-anchor/notes` and it exits 2, which is correct and worth knowing before reading it as breakage.** **Zero of the twelve use the `label - CODE` slot form**, so there is nothing for a slot test to read and the tool says so rather than reporting a clean run. Measured 2026-08-15, re-derived 2026-08-16, and **pinned by a test**, because it is the claim the tool's own limits rest on. **All twelve do carry a `Final diagnosis` line and none carries a `NOT CODED` of either kind**, which is why the conclusion count is kept apart from the differential count: a single total would have let those conclusion lines rescue the set into looking scanned, turning a documented exit 2 into a silent exit 0. **Their `malformed slot pins` would read as every conclusion code in the set**, because those notes pin with an em dash throughout — so on that set the count carries no signal, and it is never printed there anyway since the exit-2 limb fires first.

**The obvious explanation for that is wrong, and it was published wrong here twice.** This paragraph first said the twelve carry *no ICD-10 code at all* on a differential entry. Cases 7 and 8 carry codes throughout their differential blocks, in the form `**COVID-19 (U07.1) — FAVORED.**`, with the code in **parentheses** rather than pinned by a hyphen; cases 1, 2, 9 and 10 use the bolded heading but carry few or no codes on the entries. The correction then claimed six notes carried no `Differential` heading, by repeating the same bold-only match that caused the original undercount. **All twelve carry the heading: six bolded and six plain.** That is the known rendering split recurring on a second label, not an independent axis. What is uniform is only the thing measured above: **nobody uses the hyphen**. Two confident readings of the same record failed on the same partial instrument, which is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137)'s subject and why the extractor-coverage rule above treats a matcher as a floor rather than as proof.

**What its validation set does not reach is `differential_scan.NOT_VALIDATED_AGAINST`, and this paragraph deliberately names none of it** — [#162](https://github.com/mshamblin5150-code/clinical-skills/issues/162), whose option 4 was *say so in the docstring* and which [#241](https://github.com/mshamblin5150-code/clinical-skills/issues/241) had already ruled insufficient on a different module: a **prose** edit to a limit fails nothing, so a limit written as prose goes stale in the direction nobody notices. It is one object, `reference_scan.NOT_REACHED`'s arrangement whole, and a test asserts this section and the module docstring **point at it and copy no row of it** — which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s discipline made checkable rather than promised. **What is different here is that every row is re-derived rather than stated**: the test class runs the scanner over every committed directory it can be pointed at, so a limit that stops being true fails the suite instead of standing as a claim nobody re-derives. That is the half #241 asks for over a sentence, and it is the half a docstring cannot have.

**Two of those rows moved on 2026-08-20, and the mechanism moving them is worth more than the movement.** The row-1 test carried a message telling the next reader to re-examine the row the day a committed directory held both an entry and a refusal; committing [fixtures/slot-form-run](fixtures/slot-form-run/README.md) was that day, and the tripwire fired with its own words rather than a reader noticing. **A declared limit that schedules its own review is what the tuple form buys over the sentence**, and this is the first time one has collected.

**What the new set is and what it cost is stated in [its own README](fixtures/slot-form-run/README.md) and deliberately nowhere else**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms — including the redaction, which is the part a second copy would most tempt someone to paraphrase. Two things belong here because they are about the scanner rather than about the set. **Both failure predicates are driven by mutating a real note** — one refused code moved into the slot of the entry refusing it, and one shipped USPSTF grade changed while the rest of its tail stays intact — which is `guidelines_extract.py`'s discipline of measuring rather than reasoning, arriving on a test. And **the mutations live in the test rather than in the fixture**, so the record stays what the run wrote and each planted defect is legible to whoever asks how the branch is covered.

**Do not read that as the ticket being closed.** What retired is the complaint that the branch had no real material; what stands is that no committed run violates row 22 on its own, and the row says so. **Tuning one until it did would be the trap this repo keeps naming**, and the set's README refuses it in as many words.

**The report says how much of a run the verdict covers, and the status is untouched.** `notes with a differential entry` prints on every run this tool reports on at all, on [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s ruling and for its reason — a reader who learns to read a qualifier reads its absence as the stronger claim — and a short run carries a line beneath the verdict saying what it covers. **Reported and deliberately not graded**, ruled by the clinician on 2026-08-19. **Why is the object's third row to say and is deliberately not restated here**, which is the discipline the paragraph above claims and which a first draft of this one broke by copying that row's reasoning almost word for word one sentence after promising not to — [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the change citing #143, caught by both axes of `/code-review` independently. The bind now compares the reasons and not only the keys, because a key-only test could not have seen it.

**Its qualifier is worth knowing before reading the row as complete.** Every run containing notes prints the report before a not-run exit, including a labeled Differential written as unnumbered prose. That bottom case therefore shows the block population, `0` numbered items, the `0 of 0` join and the reader residue before stderr says it was not run. A confirmed finding still exits 1. **The measurements behind the partial-coverage wording were taken against a run under `scratch/` and are deliberately stated nowhere** — nothing committed re-derives them, and one such figure copied into several files is #143's own subject.

Covered by `tools/test_differential_scan.py`, which builds synthetic notes in that file and a temp directory. **That used to be because there was no committed `clinical-note` run whose differential this could be tested against, and since [#162](https://github.com/mshamblin5150-code/clinical-skills/issues/162) there is** — [fixtures/slot-form-run](fixtures/slot-form-run/README.md), whose size is that set's own to state. The synthetic tests stay anyway, on `test_icd10.py`'s reasoning and `specificity_scan.py`'s precedent one section up: a test reading the run its own row graded would pass for two reasons, one of them being that the run and the scanner are wrong together. **What the committed run buys is that the scanner's own figures are re-derivable rather than cited** — one command over a directory a reader can open — and that the merge grades real output at all. **What it also read from the tree before that was `clinical-note`'s own worked examples**, which it runs the scanner over on `test_research_ledger.py`'s reasoning: a documented entry shape the scanner would refuse teaches the next run to write a note that fails, and every substring test beside it would still be green. **It exercises the clean path only** — a worked example is compliant by construction — so it is the first row of the object above narrowing rather than closing. Two shapes are pinned deliberately. A compliant entry carries its own slot code and its refusals on a single line, so anything treating every code on a `NOT CODED` line as refused flags the slot and fails the skill's own worked example. And **a refusal clause stops at the end of its line**, because a clause running to the end of the paragraph would swallow the entry written below it and hide a violation on that one — the mirror of the bug the clause exists to fix.

### Anchor scan

**File attribution:** findings, reader candidates, and unread remainders carry
checked file labels beside their row counts. `run_grader.artifact_label` owns the
pasteable naming rule; `--show` finding lines carry real filenames. Zero and
ungraded rows keep their existing output. [ADR 0314](docs/adr/0314-a-run-grader-names-a-note-in-pasteable-output-only-when-the-code-has-checked-the-name-s-shape.md)
records the boundary.

The complete boundary of a clean result is declared in `anchor_scan.DECLARED_LIMITS`.

Before `icd10-cpt` step 4, relaxed-prefix code-entry candidates are counted independently of strict entry openings. An unmatched candidate or step-4 heading near miss enters the shared unread remainder; the report counts readable non-template block headings without grading them. The per-run gradeable-coverage limit remains declared under ADR 0230 because marks, listings, and pediatric bands have no admissible common candidate population.

The differential scan reads a `clinical-note` run. This one reads an **`icd10-cpt`** run again, and it is `fixtures/filled-anchor`'s **ANCHOR** class reduced to the part a machine can settle — [#124](https://github.com/mshamblin5150-code/clinical-skills/issues/124).

```bash
python tools/anchor_scan.py <a run directory>
python tools/anchor_scan.py <worksheets directory> --notes <notes directory> --agreement-brief
python tools/anchor_scan.py <worksheets directory> --notes <notes directory> --agreement-read <record.json>
```

The reader rules come solely from `anchor_scan.AGREEMENT_READER_INSTRUCTIONS`, carried in the
first brief. An author code-label finding refuses an ICD-10 entry, differential, or refusal anchor
that differs from the whole code label in its prescribed note location; procedure placement stays
a declared reading.

The two agreement modes pair notes and worksheets by filename stem. The brief carries complete
notes and official descriptors but no worksheet quotations; the read grades a separate reader's
verbatim agreeing words and the bidirectional note/worksheet code bind. E/M lines are reported and
excluded. Unpaired artifacts and incomplete reader coverage enter the shared unread remainder.

**Two tests, and neither needs a reader.** First, the mark and the listing must agree — every code carrying `SOURCE: filled` appears under `CODED, ANCHOR WAS FILLED`, and every code that block lists carries `SOURCE: filled` on its own entry. **Either direction alone is the failure**, which is `skills/icd10-cpt/SKILL.md`'s *"Both, not one instead of the other"* made runnable. Second, every for-entry pediatric `Z68.5-` band carries the affirmative `CONFIDENCE` line `verified against ICD-10-CM FY2026 and CDC 2022 Extended BMI-for-Age`. [#123](https://github.com/mshamblin5150-code/clinical-skills/issues/123) retired the old test that forbade an ICD-only verification claim and replaced it with this positive evidence that the committed calculator was used; a bare `verify this number`, or a sentence merely naming an unavailable table, fails that test.

**The pre-#46 heading is a different phrase.** Run 1 refused every filled anchor and wrote them under `NOT CODED, ANCHOR WAS FILLED`. A scanner reading that as the new block would report a clean pass for the exact behavior #46 reversed; the shared phrase grammar keeps it outside the filled-anchor block.

**Counts and checked file labels by default**, on `specificity_scan.py`'s and `differential_scan.py`'s terms and for their reason: a run directory under `scratch/` or `output/` is a patient record, and a code with the value it rests on is a measurement attached to an encounter. **`--show` output is PHI**: read it, do not paste it.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for an ANCHOR violation, **2 for every way of not having scanned**, including **no marked code, listed code or pediatric band in any worksheet read**.

Covered by `tools/test_anchor_scan.py`. Its parser and isolated behavior controls build synthetic
worksheets in that file and a temp directory. ADR 0248 ruling 10 is the deliberate exception: its
injury and neoplasm controls read committed real notes through the public agreement brief/read
seam, use records written by a separate reader, and plant mutations only after preserving the clean
bidirectional control. That distinction keeps synthetic grammar checks independent without calling
the real-note requirement synthetic.
### Block scan

**File attribution:** findings, reader candidates, and unread remainders carry
checked file labels beside their row counts. `run_grader.artifact_label` owns the
pasteable naming rule; `--show` finding lines carry real filenames. Zero and
ungraded rows keep their existing output. [ADR 0314](docs/adr/0314-a-run-grader-names-a-note-in-pasteable-output-only-when-the-code-has-checked-the-name-s-shape.md)
records the boundary.

The complete boundary of a clean result is declared in `block_scan.DECLARED_LIMITS`.

Every note is a candidate for one readable tier block. Notes without one enter the shared unread remainder, including when readable neighbors still let F1 through F3 run.

The differential scan reads a `clinical-note` run's differential. This one reads the same run's **tier block**, and it is `fixtures/day-a`'s **F1, F2 and F3** made runnable — [#120](https://github.com/mshamblin5150-code/clinical-skills/issues/120), whose own comment asks for it by name: *put any grader in `tools/`*, because the four graders that scored `filled-anchor` run 1 were written into the run directory and went with it when the worktree was removed.

```bash
python tools/block_scan.py <a run directory>
```

**Three tests, none of which needs a reader.** `Primary Payment Method` and start-and-end times never open a `GAPS` entry — both are filled or estimated by design, and a GAPS line for either is the block teaching the clinician to skim. `Race/Ethnicity` appears under `FILLED·asserted` and never opens a GAPS entry; **that row has two limbs**, and the second is why it is not the first row's twin: a declared administrative value is a claim about the patient, so a block naming it nowhere has dropped it rather than passed by omission.

**A row fires on what opens an entry, never on a mention inside one, and that is what makes it safe to run unattended.** A GAPS entry reading *"Site and preceptor. Not in the source. The site also decides the payment method above."* is **compliant** — its subject is the site, and the sentence explains a dependency. The first version of this scanner matched any mention and called three such sentences failures on day-a run 2; every one was prose about the rule. **Every violation these rows describe opens an entry, and nothing that opens an entry is prose about the rule.**

**Counts and checked file labels by default**, on `filled_vitals_census.py`'s and `specificity_scan.py`'s terms and for their reason: a run directory under `scratch/` or `output/` is a patient record, and a GAPS entry names what an encounter did not supply about a person. **`--show` output is PHI**: read it, do not paste it.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for an F1 to F3 violation, **2 for every way of not having scanned**, including **no tier block in any note read**. That last limb is the one that matters, and it is the limb `differential_scan.py` was given for the same reason.

**Run it against `fixtures/filled-anchor/notes` and it exits 0 over twelve notes, which is worth knowing before reading a later non-zero as breakage** — `differential_scan.py`'s precedent, and unlike that tool this one can read the set, because F1 to F3 live in the tier block rather than in a differential. Measured 2026-08-16 and **pinned by a test**, which is the whole reason it is written here: **both of this scanner's parser bugs were caught by pointing it at that directory**, and neither by the synthetic fixtures. The first version matched a label case-insensitively, so `Unknown whether the patient smokes.` opened a section; the second allowed a label at any indent, so case 11's wrapped `DERIVED line. Lands in the overweight band` re-opened a section and swallowed the `Race/Ethnicity` line 32 lines below, scoring two F3 failures on a set that has none.

Covered by `tools/test_block_scan.py`, which builds synthetic blocks in that file and a temp directory — **there is no committed `clinical-note` *run* whose tier block this could be tested against, and there will not be one**, so `fixtures/filled-anchor/notes` is the one real set it is pointed at. Two shapes are pinned deliberately, because the whole reading rests on telling them apart: an entry that **opens** with a field name, and a wrapped line that merely mentions one. One class reads `skills/clinical-note/SKILL.md` and asserts the rules it checks are still written there, on `test_spelling_scan.py`'s reasoning.

### Refusal scan

**File attribution:** findings, reader candidates, and unread remainders carry
checked file labels beside their row counts. `run_grader.artifact_label` owns the
pasteable naming rule; `--show` finding lines carry real filenames. Zero and
ungraded rows keep their existing output. [ADR 0314](docs/adr/0314-a-run-grader-names-a-note-in-pasteable-output-only-when-the-code-has-checked-the-name-s-shape.md)
records the boundary.

The block scan reads a `clinical-note` run's tier block. This one reads an **`icd10-cpt` run's
refusal record**, and it is the mechanical half of the rule that a refused code has to say what it
would have taken.

Refusal-block headings and `NOT CODED` marks are separate candidate populations. Headings after the first, marks after the first readable heading, and keyword-bearing `icd10-cpt` step-4 heading near misses enter one shared unread remainder without becoming refusal findings. Readable non-template block headings are counted and never graded.

```bash
python tools/refusal_scan.py <a run directory>
```

**It reads one block and nothing else** — the `NOT CODED, NOTHING ESTABLISHED IT` block in any of the shared grammar's three heading forms. A refusal
inside it must weld `NOT CODED` to its code and a nonempty descriptor, state what would establish the
code, and name what the encounter supports instead. **Codes in the differential are outside the block
and do not inflate the count**, which is the narrowing that keeps the denominator honest: a note that
proposes ten codes and refuses one is not a note with eleven refusals.

**The refusal text begins with the official descriptor.** The shared comparison reads the
ICD-10-CM long descriptor through `icd10_lookup.py` and collapses whitespace before comparing.
The command still cannot judge the refusal's clinical or coding accuracy. `refusal_scan.ROWS` owns the row vocabulary and
`refusal_scan.DECLARED_LIMITS` owns the complete coverage boundary; this section copies no row from
either.

**Corrected 2026-09-01, hours after this section was written.** It read *"The module carries no
declared-limits object, so unlike its siblings the sentence above is the whole of what a clean run
does not establish."* **That was false, and it was measured rather than argued.** Five distinct
shapes came back clean at that time, and one was the descriptor sentence:

```
one refusal, four coded with nothing establishing them   findings 0
needs: more                                              findings 0
proposed instead: names an unrelated code                findings 0
an invented descriptor                                   findings 0
a needs clause conceding the note documents the finding  findings 0
```

**The first is the one that is not a narrower descriptor limit.** Only the dedicated refusal block
enters this command. An unsupported code placed in the coded section therefore escapes it: the
command grades written refusals but cannot identify an omitted one. That is
[ADR 0093](docs/adr/0093-the-tracker-gate-section-population-is-derived-from-three-sources-and-a-ratified-limit-is-lifted-into-the-module-it-governs.md)
ruling 4 answered for this module: a section does not oblige a limits object, and **this one earned
one on a measurement**.

**The second is worth knowing beside its sibling.** `specificity_scan` enforces substance on its own
flag — a bare `complete` fails — and this scanner does not, so `needs: more` passes. That asymmetry
is declared rather than left for a reader to discover by trusting the family.

**Counts only by default, and `--show` is PHI** on `specificity_scan.py`'s terms and for its reason:
a refused code with its reason is a diagnosis considered and rejected for one encounter.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a
finding, 2 for every way of not having scanned, including **no worksheet refusal in the run**. That
last limb matters for the usual reason: a run whose refusals landed in some other shape would
otherwise report zero and read as a set with nothing to refuse.

Covered by `tools/test_refusal_scan.py`.

### Word documents, both directions

`practicum-case-study` reads faculty material that arrives as a `.docx` and submits a `.docx`, so the pair exists. **Both are stdlib only** — a `.docx` is a zip of XML parts, which `zipfile` and `xml.etree` open for nothing.

```bash
python tools/docx_read.py <file.docx> [--normalize] [--outline] [--numbering]
python tools/docx_write.py <in.md> <out.docx> [--bold-headings] [--force]
python tools/docx_word_probe.py --word
```

**The third command is maintainer-only.** It requires installed Word, runs the one-time
calibration in [ADR 0008](docs/adr/0008-word-is-a-one-time-calibration-instrument.md), and is
never on the consumer or CI path. The calibration record stores the instrument identity as
`tools/docx_word_probe.py --word`, without the interpreter prefix; the runnable maintainer command
is the fenced command above. This distinction keeps the record from presenting maintainer tooling
as a literal skill command while preserving the command a maintainer actually runs.

**PyMuPDF was the obvious guess and it is the wrong tool**, asked and answered once so it is not re-litigated: PyMuPDF reads and writes PDFs, and no PDF library authors a Word document. The tools here that carry that dependency open a PDF; document authorship is not another such use. **That matters because a consumer runs Python on this path** — [AGENTS.md](AGENTS.md)'s point about `icd10_lookup.py`, arriving at a second skill.

**`--normalize` is the limb worth knowing about, and it exists because the evidence dump is booby-trapped.** UpToDate salts its rendered pages with homoglyphs — a Cyrillic `с` inside `cervicitis`, a Greek `ο` inside `infection` — so a paste of a topic is not searchable by the words it visibly contains. A `grep` for `cervicitis` over a paste of the cervicitis topic misses most of its occurrences **and reports a clean zero rather than an error**, which is this repo's recurring shape one more time: a search that could not have worked, answering like a settled negative. The map is deliberately narrow — letters only, and only the ones observed in the corpus — because folding every confusable would corrupt genuine non-Latin text.

**`--numbering` is the derived readback for markers Word draws at display time.** The paragraph text contains no `1.` or `2.`; it carries `numId` and `ilvl`, while `word/numbering.xml` supplies the level shape, start and `startOverride`. The mode combines them and prints the marker beside the paragraph text, so a reader can judge section restarts, deliberate continuations and differential-to-MDM correspondence in context. Its declared bound is paragraph-level numbering — style-inherited numbering is outside the read and named in every report — and it reconstructs decimal, zero-padded decimal, alphabetic, Roman and literal markers. A document with no numbering part still exits 0 and reads normally; an absent definition, absent level or unsupported placeholder format exits 2 rather than returning a partial read as clean. [#423](https://github.com/mshamblin5150-code/clinical-skills/issues/423).

**The writer's Markdown subset is small on purpose**, and the one rule in it that is not cosmetic is that a heading beginning `References` — or the singular `Reference` — switches every following paragraph to a 0.5 inch hanging indent, and itself centers and opens a new page. That is APA 7, and the rubric gives APA format 5 of 100 points. **The rule and its manual section live in [apa7.md](skills/_shared/reference/apa7.md), not here** — that sheet is verified against apastyle.apa.org and carries the caveat that the *Publication Manual*'s own section numbers are pointers rather than checked claims, because the manual is not in this repo. Restating a section number here would drop the caveat and leave a citation nothing re-derives, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143). Page setup is Times New Roman 12 pt, double spaced, one inch margins, with a page number top right from `word/header1.xml`, and every heading level at body size distinguished the way APA distinguishes them.

**An own-line HTML comment is markup rather than document content.** `docx_write.blocks` drops a line carrying only comments and one adjacent blank, reports how many lines it removed, and warns without refusing when a narrower form remains visible. The coverage boundary lives only in `docx_write.NOT_STRIPPED`, and the fenced-block tradeoff lives in `docx_write.WHY_FENCED_COMMENTS_ARE_STRIPPED`; neither list is copied here. `discussion_post_scan --docx` independently grades the rendered artifact for either comment delimiter, because an old or hand-saved document can bypass the current renderer. [#673](https://github.com/mshamblin5150-code/clinical-skills/issues/673).

**That table held nine rows then, and five of them landed on [#217](https://github.com/mshamblin5150-code/clinical-skills/issues/217), which was filed asking for three.** That historical count is bound to #217's own table on purpose; the current state belongs to the calibration table and record. The other two are the ones worth keeping: the singular `Reference` was **a gap the APA sheet created** — `apa7.md` §1 blesses it for a one-entry list while the renderer matched `references\b` and silently dropped the indent — and the heading-size row was filed as *worth a decision rather than a fix*, went to the clinician, and came back wider than the row. **The first-check discipline was useful and incomplete**: every row was taken by rendering a document and reading its XML rather than by reading the renderer source. That confirms the renderer's shape, not what Word draws from it; #424 replaces those verdicts with dated Word measurements and keeps the XML reads as per-row tripwires. What the renderer still does not do is written down in the same two places — because *"Page setup is APA 7 student paper"* standing unqualified in a docstring is what let three rows sit unnoticed.

**[#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220) closed both halves of that on 2026-08-19, and the second half is the reusable one.** Its two mechanical rows landed — a 0.5 inch first-line indent on body paragraphs and nowhere else, and APA's horizontal rules on a table instead of a grid, ruled unconditional by the clinician rather than switchable because the only consumer of this renderer is an APA document. But *"the same two places"* was the defect: a code regression fails a behavior test, and **a prose edit to either copy failed nothing**, so the two could disagree silently and the reader misled was whichever one checked the file nearer to hand. The list is `docx_write.NOT_APPLIED` now, one object, on `REFERENCE_HEADING`'s precedent, and a test asserts `apa7.md` §6 names the same items in both directions. #323 runs every declared limit against the rendered archive; #424 adds the missing independent limb by recording what Word drew and making every current XML shape stay inside its dated measurement. **The count of what is left is deliberately not stated here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: it is `NOT_APPLIED`'s to say, and this paragraph is a fourth place for it to go stale in.

**Adding the header part is what those tests were built for, and it moved them.** A part that is referenced and missing, or present and undeclared in `[Content_Types].xml`, is a file Word declines to open and nothing else here can see — so `test_docx.py` now walks both directions between the archive and its content types, and resolves every `r:id` in `word/document.xml` against `word/_rels/document.xml.rels`. **`docx_read.py` reads `word/document.xml` and, only in `--numbering` mode, `word/numbering.xml`**, so the header is invisible to it; that costs nothing only because a `PAGE` field is not prose, and a test pins the round trip still returning every word the writer was given.

**The writer refuses to overwrite a document it did not write, and that is [#279](https://github.com/mshamblin5150-code/clinical-skills/issues/279).** `output/` is gitignored, so a destructive write here has no recovery, and the `.docx` is **the one file this repo produces that a human opens in an editor** — which is decision 3 of that ticket surviving. Two failures landed, and the reason they are worth telling apart is that only one of them was filed:

- **A render that raises destroyed the previous document with nobody having touched it.** `ZipFile(destination, "w")` truncates, and `document_xml` was called *inside* the `with`, so a good archive became one with `word/document.xml` absent. **None of the ticket's three signals reaches it and `--force` would not have either**, because the author did intend to write. The archive is built into a sibling and `os.replace`d now — `guidelines_index.build`'s arrangement and its reason, with the process id in the name because #279's own parenthetical asks for what [#276](https://github.com/mshamblin5150-code/clinical-skills/issues/276) found missing.
- **A detectable hand edit is refused, with `--force`** — ruled by the clinician on 2026-08-19 over warning. An owner file catches Word while the document is open, and a changed archive part set catches another writer or renderer version. #675 repaired the calibration probe so it edits before saving: the recorded Word save changed the part set, the guard refused it, and the diagnostic named both sides of the package delta. The refusal is the cue to recover the edit into the authoritative Markdown before forcing a render.

**The ticket's own signal 2 was specified and is not implemented, because it cannot work.** A render writes the `.docx` **after** the `.md`, so *`.docx` newer than `.md`* is the ordinary post-render state — the test fires on every legitimate re-render and never once distinguishes a Word save from a render. What replaced it is cheaper and exact only in one direction: this renderer writes a fixed part set, so **an archive whose parts differ was written by something else or by another renderer version.** An equal set still proves neither; the surviving declared limit is any editor that preserves exactly those part names. The set is derived from the writer rather than typed beside it, on `REFERENCE_HEADING`'s precedent, so a further part cannot arrive with the guard still passing — `word/header1.xml` is the recorded instance of one arriving late, on #217. **How many parts there are is `PART_NAMES`'s to say and is deliberately counted nowhere in prose**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms; the first draft of this section stated it in three places.

**Two mutations survived the first version and both indicted the same line**, which is worth more than either fix. `payload = parts(markdown)` sat outside the archive, reading as a guard; with the write going to a sibling the ordering is unobservable, so moving it back inside left the whole suite green. Worse, it made the cleanup `except` **unreachable from the one test aimed at it** — the raise happened before the sibling existed, so nothing exercised the limb, and removing that limb was also green. One mechanism now, and both mutations fail. **A second mechanism that cannot fail is not a belt and braces; it is a line that costs a test.**

**What the guard does not reach is `docx_write.NOT_GUARDED`, and it is deliberately not restated here** — this paragraph was a second prose copy of that list for the length of one review, which is [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220) arriving inside a change whose own subject is a second copy of a rule. A test asserts both this file and the module's docstring name the object instead of listing it. #675 established that #424's no-op probe was not a save measurement: the repaired probe edits first, Word changes the part set, and the guard refuses. The remaining editor limit is therefore stated generically in the owned object. **The row worth knowing from here is the one the spec axis found stated only in the past tense**: when the renderer gains another package part, older output archives differ from its newly derived set and refuse a re-render until `--force`. That is the standing price of the replacement for signal 2, not a fact about #217 — though #217 is why it is live in the tree today. **`--force` is a promise and not a backup**: after a refusal, recover any edit into the authoritative Markdown before using it.

**Exit status distinguishes not having read from having found nothing** — 0 for text, **2 for every way of not having read**: no argument, no file, a file that is not a zip, a zip with no `word/document.xml`. A document whose text lived in a part the reader does not know about would otherwise print nothing and read as an empty document. **The writer's refusal is 2 on the same terms and there is no 1**, because a writer has no *found nothing* to report — **and that sentence stood unqualified for one review while being false of the process.** `main` caught only its own refusal, so `os.replace` failing left an uncaught `PermissionError`: a traceback and **exit 1**, on the ticket's own headline scenario, Word holding the document open. The claim is about what the function *returns*; an `OSError` is converted to 2 with a legible message now, and the qualifier travels with it. **Both axes of `/code-review` found this independently**, which is the strongest signal either has given here since [#141](https://github.com/mshamblin5150-code/clinical-skills/issues/141).

`docx_read` prints whatever the document held and there is no `--show`, because there is nothing general to redact — the caller knows what it opened. Where that is faculty material about a patient, its output is PHI on `harvest_review.py`'s terms.

**A documented shape is bound to what the renderer does with it since [#280](https://github.com/mshamblin5150-code/clinical-skills/issues/280), and the ticket is worth more than the defect it came from.** [style.md](skills/_shared/reference/style.md) §8 specified the `Rx:` block as a **one-column** table whose first row faked three columns with `&#124;`. `esc` escapes the ampersand, so the entity reached the page as literal text; a run that noticed the shape was wrong and reached for the Markdown spelling instead left a backslash sitting in the cell — *"the patient carries a `\` and so does the end of my titles"* — and because the header declared one cell while row 1 declared three, the grid came out three wide with every other row in column 1. **Two of the five defects the clinician read off the first Module 1 submission, and both were downstream of a shape nothing had ever rendered.**

**The repairs landed on [#293](https://github.com/mshamblin5150-code/clinical-skills/issues/293) and the gap did not, which is the whole of #280.** §8 is a real three-column table there, `split_row` decodes both spellings of a pipe and `table` merges a short row onto its last cell — and **every `Rx:` test that arrived with those repairs uses rows typed into `test_docx.py`**, so the sheet was correct only because somebody rendered it once and looked. `TheRxTableTheStyleSheetDocuments` **extracts the table from the sheet and renders it**, which is `TheTwoCopiesOfWhatTheRendererApplies`'s arrangement pointed at a *shape* rather than at a list.

**The general row is `separator_artifacts`, and it is not the row the ticket wrote.** #280 asked for *no run in the output contains a backslash-pipe or `&#124;`*, which was the right row against the renderer that produced the defect and is the **weaker** limb against the one that exists: since #293 both spellings are decoded, so the retired §8 puts neither on the page — it puts two pipes inside one cell instead, a row declaring a width the grid does not have. **That limb is the one with the recorded defect behind it**, and stating the row as the ticket did would have passed the very shape it was filed over. Both are kept, because outside a table nothing consumes an escape and it still reaches the page.

**The decision — whether this generalizes past §8 — was settled by measuring rather than by arguing.** The ticket worried a wider walk *"may fire on tables that document Markdown rather than prescribing output"*. Every table in `skills/_shared/reference/` is a shape a run copies or a legend a run reads, **not one of them documents Markdown syntax**, and only §8's ever carried an escape — so the wider walk costs nothing and fires on the one recorded defect. **How many tables that is, is `tools/test_docx.py`'s to state and as a floor rather than a count**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: a sheet gaining a table must not turn the suite red.

**And the command warns, which is #280's second comment rather than its body.** A test binds the sheet for the next author of `docx_write.py`, and **§8 is copied by *runs*, and a run executes commands rather than the suite** — so `python tools/docx_write.py <in.md> <out.docx>` prints a warning naming the forms found and a count. **Warn and never refuse, ruled by the clinician on 2026-08-19**: this renderer is on the consumer's critical path, and a blocked submission is a worse outcome than a separator on the page. **The warning is bounded by what the code can draw on** — a value of `PIPE_ESCAPES`, `CELL_SEPARATOR` or `CELL_BACKSLASH`, and an integer, never a run's text — on `reference_scan.py`'s discipline at the width `tracker_bodies.py` uses it at, because a draft is written about a patient and printing a cell of it would make this command's output PHI where it was not. **The first version returned the run's text beside the form**, which no caller ever read and which left the bounded claim resting on caller discipline rather than on what the code can produce; `/code-review` found it, and *"one of three module constants"* — which this sentence said in three places while the constants and the forms were never the same count — was [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the paragraph that cites #143. **The first repair stated the two figures instead of dropping them, and the commit one after it added `CELL_BACKSLASH` and moved both**, so the correction went stale faster than what it corrected. That is why the sentence above names the constants rather than counting them, and why no number stands here now.

**`PIPE_ESCAPES` is declared for the reporting side and `split_row` reads neither element**, which is worth saying because the obvious reading is wrong: this is *not* `reference_scan.py` importing `REFERENCE_HEADING`, and no object is shared. That parser walks the backslash character by character because it has to look ahead, and holds its own `&#124;` literal. **What binds them is a test** asserting `split_row` consumes every form the constant names — a scanner naming a spelling the parser leaves alone would send a run chasing a cell that already works, which is the mirror of the failure the row exists to catch. *(This paragraph read "and read by one limb of the parser" for the length of one review, which was false of the code in the same commit that wrote both.)*

**A third limb arrived from the spec axis, and it is the ticket's own row being kept honestly.** #280 asks that no run carry *a literal `\` or `&#124;`*, and keying the escape limb on what the parser consumes narrows the first half to `\|` — so a **lone** backslash, which is the recorded symptom verbatim, reached the page reported by nothing. `CELL_BACKSLASH` reports one **in a cell**, where the clinician read it. **Outside a table it is left alone and that is declared rather than widened**: a backslash in running prose is somebody quoting a path or a pattern, and a warning that fires on those is one a run learns to skip.

**And the walk reads a table rather than a file, which section 8 itself proves is the right unit.** That section *explains* the retired shape, so both escape spellings are in the sheet — one naming the spelling that rendered as text, one inside the clinician's quoted reading of the page. Pointed at the section the walk reports both and fails the file documenting the fix; pointed at the table it reports nothing. `spelling_scan.py`'s mention-versus-use rule and [#153](https://github.com/mshamblin5150-code/clinical-skills/issues/153)'s *describing the rule broke the tool that checks the rule*, arriving uninvited for the fourth recorded time in this file, and caught because a test asserted the section instead of the table and went red. Both directions are pinned.

**What none of it reaches is a table that renders cleanly and is wrong.** A six-row `Rx:` whose `Sig:` says the wrong thing satisfies both limbs, and stays the clinician's reading. **A clean render is not a checked prescription.**

Covered by `tools/test_docx.py`, one file for the pair the way `test_icd10.py` covers its builder and reader together, plus `tools/test_docx_word_probe.py` for the calibration tripwires. **Word is consulted once, not on every test run.** The committed Word record states what Word drew; the permanent suite asserts that the archive parses, round-trips, and continues to emit only the XML shapes that record covered. A shape change fails with an instruction to retake the affected row through the maintainer command.

### Research ledger

The grader's coverage inventory is `research_ledger.DECLARED_LIMITS`. This section
points to that object and keeps the reasoning near the mechanisms it explains; it
does not publish a second copy of the inventory.

The five tools above that take `<a run directory>` read a finished run. This one reads a `practicum-case-study` run's
**working file**, and since #289 the draft's prescriptions beside it. It is [#214](https://github.com/mshamblin5150-code/clinical-skills/issues/214) — the research fan-out made a mechanism rather than an instruction.

```bash
python tools/research_ledger.py <a ledger file> [--draft <a draft .md>] [--evidence <the dump>]
```

**The ticket's own framing is what shaped it.** The first run wrote four unsourced claims into a
graded document and listed them in `PROPOSED` with **verify this** against each; the clinician's
ruling is that such a claim gets researched, one agent per claim, in parallel. `SKILL.md` already
said so. **What a written instruction cannot do is fail**, so the fan-out now writes one record per
claim into `scratch/runs/<course>-<module>-<artifact>/claims.md` and this grades them. The run key
is undated and uses the fixed artifact vocabulary from ADR 0014; each submission stem appends its
ISO sitting date. `coursework_run.py` owns that parse and the canonical run/submission populations.

**The rows trace to their ruling tickets.** #214's contract: every field present, `STATUS` on a
recognized branch, an `unsourced` record saying what was searched, no source-claim field on a
sourceless record, a restatement that is not the claim pasted back, and a numeric claim answered
with a number.
#215's amended recency rule: `RECENCY` one of four dispositions, a reference stating a year, an old
one saying why it stands, and the excuse carrying a reason. #231's citation rows, below. The report
prints the ticket beside each row, and **`skills/practicum-case-study/SKILL.md` step 3 writes every one of them out in a table** —
a test keyed on the module's own tuple fails if the next one arrives without one. `AGENTS.md`
classes this as a **Required command** because the skill requires its clean exit before drafting; the written
rows preserve the by-eye fallback when the command cannot run after installation has been tried.

ADR 0149 and #818 add the `unreadable` status and refutation branches and require their failed-read
instrument pair. The shared pointer and failed-read rules live in
`skills/_shared/reference/sourcing.md`; this section does not copy them.

**An unrecognized `STATUS` is a failure, and that departs from `specificity_scan.py`'s extra-branch
rule deliberately.** There the keyword picks a message and policing another would be inventing a
rule the skill does not state. Here it picks **which tests run** — so a record reading
`STATUS: pending` skips every row below it and prints as clean, which is the silent-pass shape the
whole directory exists for.

**The row families sit in helpers and the branching sits in `record_findings`, and the reason the
ticket asking for it was wrong is the reusable part.** [#242](https://github.com/mshamblin5150-code/clinical-skills/issues/242)
argued against the split on the ground that *every other scanner here keeps one grader function*,
naming `specificity_scan`, `differential_scan`, `block_scan` and `anchor_scan` — every one of which
grades a handful of rows and exports no `KINDS` tuple at all. **The sibling with a comparable row
count is `reference_scan.py`, which the ticket did not check and which had already split five ways**,
so the house pattern being traded away was one the house had already left. That is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137)
a further time, inside a ticket filed by `/code-review`. **The counts are deliberately not restated
here** — the modules say them, and a table of function lengths in prose is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)
the day someone edits a function.

**What could not move is the control flow**, and that is where the ticket's six-block reading breaks:
a record with no recognized `STATUS` is graded on nothing below it, and a sourceless one on a
different set entirely, so the branch stays in `record_findings`. **#215's two blocks became one
helper rather than two**, because the second reads the vocabulary split the first derives — the
sharing the ticket counted as separate. **The findings are sorted by `KINDS` now** instead of
appended in call order, so which helper a row lives in is invisible and the seam can move again; that
is `reference_scan.py`'s arrangement whole. **Within a record, which is the honest width** — `survey`
concatenates one sorted list per record, so a ledger's findings are grouped by record rather than
globally sorted, and should be. The first version of the test for this asserted the global property
and passed on a one-record fixture, which is a claim wider than what it measured. Both directions of the partition are pinned
by an AST walk rather than by what a fixture happens to fire, on `test_console_codec.py`'s instrument
and for its reason.

**What the split makes visible is which rows need the date** — two helpers take `as_of` and each
spends it on one row, so the exit-2 banner's claim about a dateless ledger is readable off two
signatures. A test drives one ledger both ways and asserts the difference is exactly those two.

[#242](https://github.com/mshamblin5150-code/clinical-skills/issues/242) records why the DOI shape
was not narrowed: bare DOI syntax has no required scheme or prefix, and a page range can share that
syntax. The adopted boundary is named only in `research_ledger.DECLARED_LIMITS`.

The numeric rationale stays here while its boundary lives only in the inventory. Restatements use
the source's own units, so a white count stated as 15,000 can correctly be answered with a range in
`10^9/L`; comparing digit strings would reject a valid unit conversion.

**Counts only by default**, on `specificity_scan.py`'s and `block_scan.py`'s terms and for their
reason: the ledger lives under `scratch/` and a claim is transcribed from faculty material about a
patient. **`--show` output is PHI**: read it, do not paste it.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a
violation, **2 for every way of not having scanned**: no argument, no file, no `## CLAIM:` record,
and **no `DATE:` header**. That last limb is the one that matters and it is `filled_vitals_census.py`'s
reasoning: the five-year window is measured against the day the paper is written, so a ledger with no
date was never measured by it and a clean report would read as though it had been. **Two rows need
that date since #231**, not one — the window, and whether a source was read after the paper was
written. **Where a
violation and a missing `DATE` both hold, 1 wins**, on `differential_scan.py`'s ordering, and the
banner prints beside it so the finding reads as a floor. **The first version returned 2 there** —
found by review, and it was the one place this departed from both siblings without saying so. A
ledger with no claim record now prints its zero-record report and diagnostic before returning 2, so
draft and evidence findings still outrank that posture when those optional sources are supplied.

**Two more rows came out of that review and are worth keeping.** An unrecognized `RECENCY` was
passing silently while an unrecognized `STATUS` failed, and the argument for the second is the
argument for the first — the field gates the row below it. And `n.d.` was refused outright, **a rule
the clinician never made**; the escape hatch is now the one he did make, so an undated source
carrying `nothing newer` or `guideline in force` with a reason stands.

**Open question 2 is settled on [#231](https://github.com/mshamblin5150-code/clinical-skills/issues/231).** The *format* half already had a written
standard from #211 ([apa7.md](skills/_shared/reference/apa7.md), walked by `practicum-case-study` step 7 and by
#218). For the *truth* half the ticket proposed `threshold_sheet.py`'s two-tier arrangement — a
resolver opting into the network, skipping with a banner. **The repository policy rules that shape
out for this artifact: no committed scanner fetches a claim's source.** Access belongs to the research and refutation agents, which must
try the clinician's **Authenticated route** before `paywalled` is available. An anonymous fetch can
stop at a login form even when that signed-in route reaches the topic, so an in-tool fetch cannot
stand for the access attempt the ledger requires. When that route still leaves the body unreadable,
a resolving locator whose title and authors match the entry is evidence the document exists.

**So the checking moved to where the reading already happens, in two halves.** The agent that
researched a claim was on the page, so it records what it opened and when (`RESOLVED`) and the year
the page itself carries and where (`PAGE-YEAR`); a **second** agent, briefed to *refute* rather than
to confirm — because an agent asked *is this right?* says yes — records what the attempt found
(`REFUTATION`). Ten rows grade the three fields offline. The residue this reaches is the
**non-UpToDate** references: a `practicum-case-study` step-3 record only exists because the evidence dump did *not* cover
the claim, so the sources here are the ones researched outside that Evidence store.

**A wall is not an absence, and the clinician split decision 4 on that line, 2026-08-19.** A locator
that 404s or names a document a search cannot find is `refuted` and **fails**. A live page whose
title and authors match the entry, body behind a subscription, is `paywalled` and **passes** — the
URL resolving to the right document is itself evidence it exists, which is most of what a fabricated
citation cannot do. **It is the weakest disposition that passes**, so the report counts those
records on their own line rather than letting a clean exit stand for them. The disposition is
available only after the Authenticated route still leaves the body unreadable; its ground is the
resolving locator's evidence that the document exists, not an assumption that no signed-in route
exists.

**Corpus composition is measured once and does not ground either decision.**
[style.md](skills/_shared/reference/style.md) §10 owns the hedged measurement against
its gitignored working set. That policy explains why no resolver lives in `tools/`; the
matching locator and the required Authenticated route attempt explain why `paywalled` passes.

**The absolute form of that rule was never true of the tree, and [ADR 0134](docs/adr/0134-the-guideline-currency-check-is-per-society-reads-what-its-publisher-lists-and-refuses-to-repoint-a-sheet.md) ruling 7 has now moved the part that was.** `tracker_freshness.py` and `tracker_publish_hook.py` run `git fetch` and `gh issue view` from committed modules, so *no tool here opens a socket* was already a claim about **content** rather than about sockets. What survives unchanged is the sentence above it: **a committed scanner does not fetch the source of a claim it grades**, which is why `research_ledger.py` has no resolver and why `reference_scan.py` will not grow one. What ADR 0134 moves is narrower and is a different act — a committed command reading what a **publisher currently lists** and downloading a replacement, neither of which is the source of a claim under grading. **The two are not the same permission and the second does not license the first.**

**Not exempt by source class, and that was decided rather than defaulted into.** `tertiary reference`
is UpToDate. A reference can reach *this file* through research outside the Case research, but
that does not add its topic to the Evidence store. Exempting the class would exempt
the records that need the rows most.

`RESOLVED` and `PAGE-YEAR` require specifics a reader can check in one click, and the refutation
pass remains the second-agent verification workflow. The grader's boundary around those recorded
facts is named only in `research_ledger.DECLARED_LIMITS`.

**A prefix was being read as a word until [#253](https://github.com/mshamblin5150-code/clinical-skills/issues/253), and what it cost is a record grading clean on the residue of its own keyword.** `keyword_of` split a field on `startswith` alone, so a value merely *opening* with a vocabulary word was read as that word and the rest of the token went into the remainder — which is the field the substance rows read as a reason. `STATUS: unsourced-but-see-below` reported **nothing at all**: the row that exists to make an unsourced record say what was searched was satisfied by `-but-see-below`. `RECENCY: nothing newerish` did the same one field over, where the excuse is what the five-year window reads, so an old reference passed with no excuse and no reason. `REFUTATION: standstill on the publisher's side` is the defect on the one verification row. The character after a keyword has to be a boundary now, **with the hyphen excluded**: the documented form writes a *spaced* hyphen as its separator, so a *welded* one is part of the word, and no legitimate value of the vocabularies this helper serves opens with a welded hyphenated form — checked against the tree rather than copied from the sibling that ruled it first. **Which vocabularies those are is read off the module by AST** rather than typed into the test, so a fourth cannot arrive with the boundary loops still green.

**The ticket asked for the discriminating cases before the fix, and that is the transferable part.** Every affected test already wrote its values in the compliant spaced form, so **nothing in `tools/test_research_ledger.py` moved** — which is exactly what makes a green run after the change worth nothing on its own: no test in that file distinguished `current` from `currently`. **Writing them first is also what caught the ticket's own second row as false.** #253's table lists `RECENCY: currency of this guideline is unclear` as grading `current`; it does not and never did, `currency` parting from `current` at the seventh character. The case is kept as a test that says so, because a case passing for a different reason than the table beside it gives is what a green run hides.

**And then the same defect was committed inside the fix for it, which is the finding worth the most here.** The table has a keyword column and a consequence column; only the keyword column was re-derived. So the ticket's *title* case — `RECENCY: currently under review` — went into the commit message, both module docstrings, this file and a test docstring described as standing the window down, **and it does not**: `current` is not in `EXCUSES`, so the window fired on that value before the fix as well, and the bare-excuse row can never fire on it at all. What the bug cost there is the fifth-disposition row alone. The **strong** cases were the ones nothing named — the two that graded clean, above. Caught by the tracker sweep the same day, by re-deriving before and after in two separate processes; the first attempt at that comparison imported the fixed module twice and printed a confident answer either way, which is this repo's own recurring shape arriving in the instrument built to check it. Both directions are pinned by tests now, so neither the strong case nor the weak one can be restated wrongly a third time. `checks_ledger.py` ruled the boundary first and still holds its **copy** of the helper; this adopted the rule rather than the code. **Whether the two agree today is deliberately not asserted anywhere** — that claim is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) the moment either module moves, and a test pinning it would forbid the divergence the copy exists to permit. Caught by the standards axis of `/code-review`, which is where the first draft of this paragraph published the identity in three files at once.

**`--draft` is [#289](https://github.com/mshamblin5150-code/clinical-skills/issues/289), and it was the only thing in this module that read anything but the ledger until [#298](https://github.com/mshamblin5150-code/clinical-skills/issues/298) put `--evidence` beside it.** The rows above grade the records that exist, and this grader **has no expected count of its own and says so** — so a dose nobody entered as a claim is invisible to every one of them. A run recorded in its own `REFUTATION` field that the treatment topic was missing from the evidence dump, wrote specific doses citing it anyway, and `research_ledger.py`, `reference_scan.py` and `checks_ledger.py` **all exited 0**. **A prescription is a dose**, which makes it the highest-stakes claim in a case study and the one every gate reached zero on.

**So the set comes from the draft**, which is the one way `checks_ledger.py`'s expected-set arrangement transfers: there [skills/practicum-case-study/SKILL.md](skills/practicum-case-study/SKILL.md) step 9's table fixes the checks, and here the run's own Rx blocks fix the drugs. **How many rows there are is `research_ledger.DRAFT_ROWS`'s to say and is deliberately not counted here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms.

**The clinician ruled the required set on 2026-08-19, and it is narrower than the ticket's own option.** A record is required for every drug the run **chose a number for**; a home medication continued unchanged at the patient's own dose is a number the patient arrived on, and such a row **declares itself** `Continued home medication:`. **Declared and never inferred** — an unlabeled drug row is graded, so the rule fails toward asking for a record, which is `guidelines_catalog.py --draft`'s *a guessed answer here is worse than a blank one* arriving at a prescription. `Delayed order:` exempts nothing: a dose that has not started yet is still a dose the run chose. Both labels live in [style.md](skills/_shared/reference/style.md) §8, and the parser reads them off it.

**One row is a chain rather than a second check.** An order stating a dose is answered by a claim record stating a number — and where the claim carries a number, `NUMERIC_CLAIM_UNQUANTIFIED` above already forces the *restatement* to answer with one. The two compose into *the table's dose reaches a source*, which is as far as offline grading goes.

The dose-comparison boundary is named only in `research_ledger.DECLARED_LIMITS`. The rationale stays here: dose correctness depends on indication, weight, renal function, pregnancy, and route, while literal comparison would also reject equivalent expressions such as `1 g` and `1000 mg`. Since [#299](https://github.com/mshamblin5150-code/clinical-skills/issues/299), `practicum-case-study` step 9's `the dose against the record that sourced it` assigns that judgment to a reader. [#97](https://github.com/mshamblin5150-code/clinical-skills/issues/97)'s precedent applies: ground a cut point where the corpus offers one and refuse to invent one where it does not.

[#300](https://github.com/mshamblin5150-code/clinical-skills/issues/300) records the parser-denominator decision and the clinician's choice to keep it reader-owned. `practicum-case-study` step 9's `the Rx blocks` row briefs that reader; the mechanical boundary is named only in `research_ledger.DECLARED_LIMITS`.

**The declined option is refused on a measurement, and the measurement is a test rather than a figure — which is the part worth copying.** Decision 2 is the option the next session will re-propose, because it looks obvious: *a drug row whose text after the first dose contains a second unit-bearing token*. `test_research_ledger.TheDeclinedParserRowsFireOnCorrectOrders` **implements both the broad form and its narrowing to a conjunction and runs them** over a set of correct one-drug orders, so re-proposing one costs a failing test rather than an argument — `threshold_sheet.py`'s two heuristics tried against the corpus before a constant was named, and [#278](https://github.com/mshamblin5150-code/clinical-skills/issues/278)'s finding that a proposal's supporting argument can be falsified by the artifact it proposes to extend. **How many fire is that class's to say and is deliberately not counted here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms; what is stated is the shape, because the shape is the ruling. A taper, a titration, a repeat dose and a bolus-then-infusion each put two dose-bearing tokens in one correct row; **the conjunction narrowing drops the taper and keeps the other three**, which is the finding rather than the count — it helps and does not close it. **Narrowing past what is left needs a closed set of continuation verbs whose miss is a false alarm on a correct order, the same failure direction as the drug table #289 prohibits**, which is the ground the ticket itself rules decision 2's cousins out on. **The orders are written in the test and were measured against no corpus**, because a finished draft lives under `output/` and is written about a patient, so the claim is a floor and never a rate.

**What the option buys is a brief and not a gate, and that price is named rather than left to be found.** `the Rx blocks` is not one of the rows [#255](https://github.com/mshamblin5150-code/clinical-skills/issues/255) requires a `clean` to say what it walked on, so a bare `clean` from a reader that skimmed still passes — the same residue [#299](https://github.com/mshamblin5150-code/clinical-skills/issues/299) sits on, one row over. **The chain is asserted end to end rather than described**: `style.md` §8 names the reading, [skills/practicum-case-study/SKILL.md](skills/practicum-case-study/SKILL.md) step 9 names it in the row's reader column *and* in the by-eye walk a harness with no subagent tool uses instead, and `checks_ledger.EXPECTED_CHECKS` expects that row by name — `reference_scan.py`'s arrangement for its own reading, and it is here for that reason, since a rename in any one of the four would otherwise rot the arrangement in silence.

**Without `--draft` those rows do not run and the report prints `not graded` against them rather than `0`.** That is [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s ruling arriving at the one grader here that reads two files, and it is why `Scan.prescriptions` is `int | None` rather than an `int` starting at zero — **a zero beside a row that never ran is indistinguishable from a row that passed**, which is the shape the whole ticket is about. A draft carrying no readable prescription table is exit 2 on `differential_scan.py`'s reasoning, and a finding still outranks it.

**The tracked tree carried the defect too, not only the run.** [style.md](skills/_shared/reference/style.md) §8's worked prose block modeled a citation to a CDC guideline the evidence dump cross-references and does not carry — **how many times is #289's to state**, being a count over a dump under `scratch/` that nothing committed re-derives, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) and was published here three times before the tracker sweep caught it — — so the skill's own example taught citing a source the run had never read. It carries a placeholder now, tied to the ledger record for that drug, and the paragraph beside it says why.

**`--evidence` is [#298](https://github.com/mshamblin5150-code/clinical-skills/issues/298), ruled by the clinician, and it is `--draft`'s argument arriving at a citation rather than at a dose.** `--draft` closes the hole only where the missing topic is a **drug**; this closes it wherever the topic is **cited**. A run recorded in its own `REFUTATION` that the treatment topic was missing from the Case research and wrote specific doses citing it anyway, and three graders exited 0.

**The grounding is checkability in the Evidence store.** A cited UpToDate topic must be filed so its masthead, last-update year, and review currency can be checked against the stored copy. The Authenticated route can open an UpToDate topic outside the store; file each used account topic as a supplement dump before drafting. The store accumulates the clinician's Case research and his account's pulls across courses. **A journal article, a society guideline or a government page the dump lacks is left alone**, because a `practicum-case-study` step 3 record exists *because* the evidence did not cover the claim — a row firing on those would be [#215](https://github.com/mshamblin5150-code/clinical-skills/issues/215)'s defect a fifth time.

**The topics the dump merely refers to are not graded, and that is the ruling rather than the residue.** #298's decision 2 proposed reporting cross-references, but the filed manifest population contains only the titles deliberately assigned to authored topic blocks. Reporting the other titles is noise: the dump cross-references far more topics than it carries, which the ticket's own *What must not come out of this* forbids firing on. **And ranking them does not rescue it** — the reference counts decay smoothly with no plateau anywhere, so any cut is a value named at an edge, which is `SPACE_ADVANCE_FRACTION`'s recorded failure and [#97](https://github.com/mshamblin5150-code/clinical-skills/issues/97)'s objection. **No threshold is built and none is available.** **Every figure behind all of that is counted against a file under `scratch/`, so nothing committed re-derives one and the next article the clinician pastes moves them all; they are stated on #298 and nowhere in this tree**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms. **That sentence was false when it was first written**, which is the finding rather than the repair: the commit carrying it stated those figures in **ten** places across `tools/research_ledger.py` and `skills/practicum-case-study/SKILL.md` — #143 arriving inside the paragraph claiming compliance with #143, at the shortest range this file has recorded, and caught by the standards axis of `/code-review` rather than by anything that fails.

**No escape hatch, and it was asked rather than assumed.** If an UpToDate topic is worth citing it goes in the dump, and the remedy for a finding is one paste — so the row refuses, exit 1, on every sibling's ordering.

**The report states two populations and the second was found by pointing the command at the real ledger rather than by a fixture.** `evidence topics carried` says what the row joined *against*; `UpToDate citations read` says what it joined. Either alone reads as the stronger claim — the real ledger cites no UpToDate topic at all, so the row reported a clean zero indistinguishable from a run whose every citation checked out, which is [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s shape one level down and inside the change that cites #258. **The count is derived from the one walk `evidence_findings` already makes** rather than counted a second time, so the figure and the findings cannot come to disagree about what was scanned.

**The evidence row grades only a file the UpToDate store filed.** `--evidence` is hashed and its SHA-256 must equal a dump manifest's `source_sha256`; a titled dump that was never ingested and a byte-different copy both leave membership and currency `not graded` and set the exit-2 coverage state at the tail. The diagnostic directs the run either to `python tools/uptodate_store.py ingest` or to the exact ingested file. The manifest titles then supply the accumulated membership set; no second parse of the command-line file decides whether the join runs.

**An untitled filed dump becomes a Titled copy before ingest.** The run writes that copy in its run directory, keeps the block-to-title mapping beside it, ingests the copy, and points `--evidence` at that exact file. `uptodate_store.py ingest` refuses an untitled shape before the population check, merges byte-identical authored blocks while retaining the supplied source bytes, and still refuses one candidate title over different bodies. The ledger trusts the titled copy's declared titles; `research_ledger.DECLARED_LIMITS` owns that reader boundary.

**The first coverage version returned the 2 at the branch, before `survey` ran.** So a ledger with real #214, #215, #231 and #289 findings printed **no report at all** and reported *did not scan* — the findings suppressed by a limb about a different file. That is this file's own recorded inversion, the one written three sections down against `tracker_scan.py`: *the first version got that backwards for the corpus limb, returning 2 before scanning at all, so a real `dob` hit was suppressed and reported as did not scan.* It arrived in the one function whose docstring states the ordering it broke, in the paragraph directly beneath the limb, and **its two siblings in the same function do it correctly** — the dateless banner and the missing prescription table both print and fall through. The status is deferred to the tail now and **1 still wins**. Found by the spec axis of `/code-review`; **every test written for the limb asserted the status and none asserted that the rows beneath it survived**, which is why three of the new ones drive `main` rather than `format_report`.

**The draft's reference list is parsed by `reference_scan.read_document` and not by a second reading in here**, which is that module importing `docx_write.REFERENCE_HEADING` at the width of the whole list, and [#108](https://github.com/mshamblin5150-code/clinical-skills/issues/108)'s duplication refused at the outset. **A test asserts the two are one object, and that is the whole guarantee** — which is worth stating because the obvious sentence to write here is [#218](https://github.com/mshamblin5150-code/clinical-skills/issues/218)'s, and #218 does not apply. That ticket's lesson is that an identity test passed while two *implementations* still disagreed; sharing the object means no second implementation survives, so there is nothing left for a behavioral test to catch. What the second test pins instead is the **hand-off** — that what `main` takes off a `Document` is the entry string `uptodate_topic` can read — and the first draft of this paragraph claimed the #218 shape in two files at once.

**Both directions were measured against the real dump before any of this was believed, which is `block_scan.py`'s and `threshold_sheet.py`'s lesson a fourth time.** A ledger reproducing #289's citation exits 1 with the remedy named; **every topic the dump carries, cited one at a time, exits 0** — no false positive anywhere in the set. Neither measurement is committed and neither is restated as a figure here, because the dump is under `scratch/`.

[#298](https://github.com/mshamblin5150-code/clinical-skills/issues/298) records the declined wider join and its rationale. The implemented boundary is named only in `research_ledger.DECLARED_LIMITS`.

**Nothing committed can be pointed at it, and there will not be one** — a ledger is a patient record
by `scratch/`'s own terms, which is `differential_scan.py`'s position exactly. So
`tools/test_research_ledger.py` builds synthetic ledgers, and the one thing it reads from the tree is
**the skill's own worked example, which it runs the scanner over**. A documented record shape the
grader would refuse teaches the next run to write a ledger that fails, and every substring test in
that class would still be green.

### Reference scan

The research ledger reads a `practicum-case-study` run's working file before the draft exists. This one reads the **finished draft**, and it is [#218](https://github.com/mshamblin5150-code/clinical-skills/issues/218)'s mechanical half.

Citation candidates that neither the evidence reader nor the grammar reader can consume enter the shared unread remainder. The controls include an ASCII-hyphen translated-work date and a replacement character; neither is partially graded as an ordinary citation.

```bash
python tools/reference_scan.py <a draft .md> --as-of <YYYY-MM-DD>
```

**The ticket's third decision asked whether the post-draft checks should be a fan-out or a tool, and answered itself: an agent is only needed where the check is a reading.** Differential ordering and discriminator quality are readings and stay agents, spawned by `skills/practicum-case-study/SKILL.md` step 9. A reference list mostly is not, so it is this — #214's *both* arrangement arriving at the second half of the same skill: the rules are written out in full in `skills/practicum-case-study/SKILL.md` step 7's defect table, **and** a command grades them.

**How many rows is `reference_scan.KINDS`'s to say and is deliberately not restated here** — a count in prose that nothing re-derives is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143), and this section had one before the sweep that wrote it caught it. What is worth knowing is that **two of the rows exist because the renderer created the failure.** Since [#217](https://github.com/mshamblin5150-code/clinical-skills/issues/217) the heading is what *applies* the hanging indent, centers the label and breaks the page — so a wrong label is no longer only a grader's deduction, it silently changes the layout, and the failure is one a reader of the Markdown cannot see. And `docx_write.body_xml` sets **every non-blank line as its own paragraph**, so a hard-wrapped entry renders as two paragraphs and the second hangs on nothing. This parser reads the list the way the renderer will, which is what lets a wrap be reported rather than absorbed.

**That sentence read *exactly the way the renderer will* and was false when it was written, which is the finding worth more than the fix.** The parser treated a deeper heading as a note inside the list and `body_xml` ends the list on **any** heading, so a list split by a `### Note` was read as two entries and graded clean while the renderer set the second one flush with no indent — the silent layout failure the heading row exists for, passing as clean, under a sentence asserting it could not. And detection was a hand-typed list of labels rather than the import, so `References and Resources`, which the renderer *does* style, exited 2 as *no reference list found*. Both were found by the tracker sweep on [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137) — whose subject is exactly a generalization made from the files a pass had open — and both were re-derived by **rendering a document and counting the styled paragraphs**, not by reading the renderer's source. A test now asserts the two agree on where a list ends by running both.

**The heading matcher is imported from the renderer rather than restated**, and that is the load-bearing line. `docx_write.REFERENCE_HEADING` is a module constant now; a scanner holding its own copy of that rule could pass a document the renderer sets wrong, which is the one failure the row exists to catch. A test asserts the two are the same object.

**Rows are narrowed on purpose, and every narrowing is visible in the code.** *(This sentence counted them, and the count went stale in the commit below that added one — [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s shape at the shortest range this file has yet recorded, caught by `/code-review` rather than by a check.)* A retrieval-date finding requires committed metadata that classifies the work as stable. Merely including a DOI proves neither stability nor archival status, and a URL whose destination was not resolved leaves the work's mutability unread, so that direction stays a reading. And the database name is matched as a **word and never as a hostname**: `uptodate.com` in a URL is not the name being set in the entry. That second one was wrong first — the lookahead refused any following period, so `UpToDate. Retrieved ...`, which is the ordinary compliant form, read as no name at all and the italics row could never fire. Caught by the test written for it.

**A third row was keyed on the wrong half of the author string, and it failed in the expensive direction.** The `a`/`b` rows grouped entries on `Entry.key`, which is the **first surname alone** — correct for matching an in-text citation, where APA names one author and `et al.`, and wrong for section 3, which scopes the letters to *the same authors*. So `Hsu, K.` and `Hsu, K., & Khosropour, C.` in one year read as an author who had failed to letter two works, when APA requires neither to carry one and `(Hsu, 2026)` and `(Hsu & Khosropour, 2026)` already differ in text. **What makes it worse than a false alarm is that obeying it writes an APA error**: a run that trusted the command would stamp `2026a`/`2026b` onto two entries that must carry neither, so the checker refuses a correct list *and* teaches the next run to produce a wrong one. `Entry.authors` is the fix and `key` is untouched, because the two are different questions. **Found by pointing the command at a real draft** on [#215](https://github.com/mshamblin5150-code/clinical-skills/issues/215)'s re-run rather than by a fixture — `block_scan.py`'s and `threshold_sheet.py`'s lesson a third time, and the first time it has landed on a row that was *stricter* than its own sheet rather than looser.

**What no row here reaches** is source authenticity, claim support, or agreement between the page year and the entry year. The last is [#231](https://github.com/mshamblin5150-code/clinical-skills/issues/231), and upstream research settles it before drafting — `research_ledger.py` compares the page year an agent transcribed with the entry. Neither module sprouts a URL fetcher because a committed scanner does not fetch the source of a claim it grades — which [ADR 0134](docs/adr/0134-the-guideline-currency-check-is-per-society-reads-what-its-publisher-lists-and-refuses-to-repoint-a-sheet.md) ruling 7 leaves standing while moving a different act; separate research and refutation passes control access, including the required Authenticated route attempt. Matching locator metadata can establish existence even when that route stops before the full text. **A clean scan is not a checked reference list**, `skills/practicum-case-study/SKILL.md` step 7 says so beside the command, and a test asserts that sentence is still there.

**That list is `reference_scan.NOT_REACHED` now rather than a paragraph, and it is [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s repair arriving one artifact over** — [#241](https://github.com/mshamblin5150-code/clinical-skills/issues/241). It sat in this module's docstring *and* in [apa7.md](skills/_shared/reference/apa7.md) §7, and a **prose** edit to either failed nothing, so the reader who was misled was the one who checked the file nearer to hand. One object, and a test asserts the sheet names the same items in both directions. **How many rows is that tuple's to say and is deliberately not restated here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms. **That bind still cannot establish whether a row's verdict is true, so #323 drives a synthetic draft through the scanner for every current row and makes a new row fail until it gains a measurement.**

**#241's own row was ruled a permanent reading rather than left open, and the declined option is the part worth keeping.** A retrieval date belongs only on an unarchived work designed to change. Stable society-guidance PDFs, journal publications, USPSTF statements and textbooks therefore omit one, while the command refuses only where its own narrow source classifier settles a fixed form; a DOI by itself is not that determination. The proposal was to join each entry to its `research_ledger.py` record and read the `SOURCE` class off it, the only candidate needing no new authored data, since a record's `REFERENCE` field *is* the APA entry. **It was priced and declined on a measurement rather than on cost**: `peer-reviewed` and `society guideline` map onto that list cleanly, while `government` covers a USPSTF statement, which takes no retrieval date, and a public-health page designed to change, which takes one, and `tertiary reference` covers UpToDate and a textbook, which take opposite answers. **A row keyed on either of those two fails a correct entry**, which is `guidelines_catalog.py --draft`'s refusal to derive a population arriving at a second artifact — *a guessed answer here is worse than a blank one*. **How many of the classes settle it is `reference_scan.SOURCE_CLASS_SETTLES_RETRIEVAL_DATE`'s to say and is deliberately not counted here** — this sentence stated the number, and so did the sheet and the module's docstring, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the change whose subject is a list that had been copied into two. **The same change withheld the row count one sentence earlier on #143's terms and then stated this one**, which is the finding rather than the fix, and it was caught by `/code-review` and by the tracker sweep independently. ADR 0110 deliberately widened the closed vocabulary for deck runs and moved the equality to `research_ledger.SOURCE_CLASS_VOCABULARY`; each signed bar selects its permitted subset, so the new class does not silently loosen a clinical run.

**What makes that a ruling rather than a shrug is that the reading is graded, and the mechanism landed while the ticket sat.** [#240](https://github.com/mshamblin5150-code/clinical-skills/issues/240) put `checks_ledger.py` in front of `skills/practicum-case-study/SKILL.md` step 9's fan-out, and its `EXPECTED_CHECKS` already carried the row `the reference list, the part no command reaches` — so naming this direction in that row's reader column is a one-line edit that makes a run fail when it returns no verdict on it. #214's *what a written instruction cannot do is fail*, which is the objection option 3 had to answer before it could be closed rather than deferred. **A test pins the chain end to end** — the sheet names the reading, the step names it in the row, and the grader expects that row by name — because a rename in any one of the three would otherwise rot the arrangement in silence.

**Counts only by default**, on `research_ledger.py`'s and `block_scan.py`'s terms — and **`--show` output is safe to paste**, which is the only `--show` in `tools/` whose output may be pasted whole — every sibling scanner's is PHI, and `guidelines_recs.py`'s is restrained instead by copyright, *a line into a ticket, never a table*. Ruled by the clinician on 2026-08-19, #218's decision 1 and the last thing that ticket was open on; the provisional posture here was the stricter of the two taken whole, and it is retired.

**It is not a carve-out from standing rule 1; it is a statement about where the label attaches.** The subagent rule above attaches PHI to the *file* a subagent read. The scanner's case is different in a way that is checkable: **its output cannot contain patient data, because of what the code is able to draw from** — every finding detail is a reference entry, a heading, a date, or a cited author's surname and year. **That was measured rather than argued**, twice and against two different drafts: the clinician's own probe, a draft carrying an age, a last menstrual period, a temperature and a differential entry with every body line salted, and then the committed one — a draft built to fire **every row the module has**, every body line salted, run through `format_report(..., show=True)`. Zero occurrences of the marker in either. **The count is deliberately not stated and the test asserts a floor rather than an equality**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: a sixteenth row this draft does not happen to fire is not a reason for the suite to go red, and a number here would be stale the day it arrives.

**There is exactly one aperture onto the body and it is named rather than left implied**, because the unqualified form of the claim is a notch stronger than the measurement. The two citation rows emit a **citation key**, and a key is the first word of anything the body writes in the shape `(Word, 2024)` — so one capitalized token of the draft's prose does reach the report. It is a citation author by construction and never the sentence around it, which is the element the ruling blesses in as many words, and a test drives the marker through it and pins that what comes out is a token and a year.

**So the property is pinned rather than described, because the ruling rests on it.** `reference_scan.BODY_ROWS` declares the rows that read the draft's prose at all, and both directions are asserted against it: every declared row fires on the salted draft, and no `Finding(...)` in the module carrying a literal `"body"` is missing from the tuple. **A fifth body row cannot arrive quietly**, which is where the next author reads the ruling.

**The completeness half is an AST walk, and it is a walk because the first version was not.** Both directions were measured against *the rows one fixture happened to fire* — so a fifth body row that was neither declared nor written into that draft left every assertion green, a check that could not have seen the thing it was named for while reading as a settled negative. That is `test_console_codec.py`'s instrument adopted for `test_console_codec.py`'s reason, and it reads `where` positionally **and** by keyword, since either spelling builds the same finding. Caught by `/code-review` on the branch that landed the ruling, and mutation-tested in both spellings before it was believed.

**And it does not widen.** A reader spawned by [practicum-case-study](skills/practicum-case-study/SKILL.md) step 9 is a language model summarizing clinical prose in its own words, with no equivalent guarantee available, so it still reports **where and what** is wrong and never the sentence — ruled unchanged on the same day. `research_ledger.py` is untouched: a ledger record is a claim transcribed from faculty material about a patient. **Nor is `checks_ledger.py`, which grades those same readers' records** — the reader's own words, one file later, so the ruling that does not reach the reader does not reach the file it writes into either. **Nor `case_study_scan.py`, which grades the same skill's draft *body*** — [#277](https://github.com/mshamblin5150-code/clinical-skills/issues/277), and that is this ruling's own test being applied rather than a second exception being refused on instinct: what that module can draw from is the draft's own prose, since a bullet's finding is the bullet's text. Nor does it reach `block_scan.py`, `specificity_scan.py`, `differential_scan.py`, `anchor_scan.py` or `filled_vitals_census.py`, which all read note text or measured values directly; their `--show` output stays PHI.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a defect, **2 for every way of not having scanned**: no argument, no file, an unreadable `--as-of`, **no reference list found in the document**, and **a heading with nothing under it**. The last two print the report and a diagnostic before returning 2, so findings from the body rows still outrank the empty reference population. Those limbs matter because a draft whose list was headed something this cannot recognize would otherwise report zero defects and read as a clean list.

### APA manual coverage

Issue #976's signed-in manual audit is recorded beside the distilled sheet in
`skills/_shared/reference/apa7-coverage.md`. Each of its derived manual items carries primary
evidence, an independent refutation, the `apa7.md` sections it grounds, and a normalized digest of
those section bytes. The command grades that bind in both directions and always prints the
read-to-root, ruled-out, never-checked, and stale populations, including under `--quiet`.

```bash
python tools/apa7_coverage.py --quiet
```

It refuses structural drift, malformed states, missing substantive records, and missing schema
identity. A digest mismatch is reported as stale rather than silently treated as a current read.
Its permanent boundary is `apa7_coverage.DECLARED_LIMITS`; this artifact checker is deliberately
not a `run_grader` member because it grades a committed registry rather than a per-run survey.

### Reference-class census

The shared walk never enters child links. Every report states `links not entered`
and `subfolders unreadable`, including zero; an unreadable subfolder exits 2.

The account-wide companion to *Reference scan* measures which declared APA source-class buckets appear in working and finished coursework. It imports that scanner's document reader and classifier, so the per-run row and the corpus report cannot assign one entry to different buckets.

```bash
python tools/reference_class_census.py
```

**Its population follows ownership, not the checkout the command happens to stand in.** It reads `scratch/` under every checkout returned by `scratch_census.worktree_roots()` and reads `output/` only from the owning checkout returned by `repo_root.output_root()`. A separate clone has a separate registry and is invisible, and material outside every checkout is outside the walk. The report always states checkouts enumerated, roots read, roots unreadable, and the entry denominator.

**It has no `--show`.** The report contains only declared bucket names, the derived `clean`/`finding`/`undecidable` state, and integers; no corpus entry, filename, or path is printed. Exit 0 means no populated finding-state bucket, 1 means at least one appeared, and 2 means the complete registered population was not scanned. An undecidable bucket is counted and never becomes a finding.

**`--as-of` is the exam date and a missing one is exit 2**, which is `research_ledger.py`'s dateless-ledger arrangement rather than a new rule. One row needs it — the retrieval date must be on or after the day the paper is written — and the window is measured against that day and never against the clock, so a draft graded twice a year apart grades the same both times. **Where a defect and a missing exam date both hold, 1 wins**, on `differential_scan.py`'s ordering, and the banner prints beside it so the finding reads as a floor.

Covered by `tools/test_reference_scan.py`, which builds synthetic drafts in that file and a temp directory — **there is no committed case study and there will not be one**, because a finished draft lives under `output/` and is written about a patient, which is `differential_scan.py`'s position exactly. The one thing it reads from the tree is **the skill's own worked reference list, which it runs the scanner over**: a documented list the scanner would refuse teaches the next run to write one that fails, and every substring test in that class would still be green.

### Render scan

`tools/case_study_render.py` produces the retained page evidence for a `practicum-case-study` run,
and `tools/render_scan.py` grades it. The producer accepts the clinician's PDF or XPS only on a
rerun after the bounded automated route exits 2; it has no expected-page override because a DOCX
declares no page count.

```bash
python tools/case_study_render.py <a run directory> --docx <the case study .docx>
python tools/case_study_render.py <a run directory> --docx <the case study .docx> --clinician-export <PDF-or-XPS>
```

The grader reads
`<run-directory>/render/pass-N/`, where `N` is an ASCII positive integer with no leading zero.
Each pass keeps one Word-exported PDF or XPS and the PNG pages rasterized from it. The export's own
page count is the denominator and the count of PNGs that decode as one readable image is the
numerator, so neither half is a line a reader self-reports. A missing pass number is counted in
every report and never changes the exit status.

```bash
python tools/render_scan.py <a run directory> [--show]
```

[practicum-case-study](skills/practicum-case-study/SKILL.md) step 9's automated Word export is
attempted under a process bound before the named clinician escalation. **That bound is a safety stop
and not a timing measurement or evidence that the route
works.** A call that reaches it goes directly to the clinician export; only a PDF attempt that
returns a failure inside the bound proceeds to the bounded XPS attempt.

Only the last pass is graded for completeness. An earlier pass may stop when its reader finds a
layout defect; the report gives each pass's readable-image and exported-page counts without failing
that historical short pass. A measurable final pass short of or beyond its exported page count is
exit 1. Missing render evidence, a pass with no single readable retained export, or no numbered pass
is exit 2. A gap is reported and never graded, including when another condition sets the status.
Default output is counts only; `--show` adds only fixed `pass-N` labels and finding detail, so both
forms are pasteable.

This is coverage, not the visual judgment. The limits of what a clean run establishes are declared
in `render_scan.DECLARED_LIMITS`. The separate, substantiated `the rendered document` record remains
owned by `tools/checks_ledger.py`, and
[practicum-case-study](skills/practicum-case-study/SKILL.md) step 9 requires both commands' halves.

Covered by `tools/test_render_scan.py`, which uses synthetic retained exports behind a fake
PyMuPDF public interface and temp run directories. The suite therefore exercises PDF and XPS page
counts, readable image validation, pass-name grammar and gap reporting, per-pass reporting,
historical short passes, final short coverage, missing evidence, exit precedence, report redaction,
the shared grader contract, and the module-docstring and **Render scan** section pointer bindings
without requiring Word or PyMuPDF.

### After-action review

`aar_scan.reversal_candidates_path` resolves the required per-submission, per-round reversal list.
The extract includes it as `reversal-candidates`, outside transcript cursors. A refused-round
rebuild requires that same file unchanged. Review records answer each nonblank line through
`## CANDIDATE: N` / `ANSWER:`; a correction identifier or reasoned rejection is required.
New rounds also prove a successful issue search before each tracker landing. Historical rounds
retain their grade under `aar_scan.REVERSAL_CANDIDATES_CUTOFF`.

Transcript and memory discovery report links not entered and unreadable subdirectories.
Unreadable subdirectories and unread transcripts are named parts of the unread remainder.
The shared walk's boundary belongs to `tree_walk.DECLARED_LIMITS`.

`tools/aar_scan.py` is the deterministic half of `/AAR`, required by [#814](https://github.com/mshamblin5150-code/clinical-skills/issues/814) for every skill in `aar_scan.SCOPED_SKILLS` at a submission's terminal step. `aar_scan.COMPLETION_GRADERS` is the complete skill-to-grader pairing; this section copies neither set.

```bash
python tools/aar_scan.py <run-directory> --submission <key> --memory-index <MEMORY.md> --extract
python tools/aar_scan.py <run-directory> --submission <key> --memory-index <MEMORY.md> --extract --rebuild-round <number>
python tools/aar_scan.py <run-directory> --submission <key> [--show]
```

The extract fixes the candidate population by transcript entry shape: user turns, assistant text, subagent results, and tool names and statuses. Each user row is split into envelopes and the Clinician's words; approval checks compare each piece of his words whole. The first piece keeps the row identifier, and later pieces append `#2`, `#3`, and so on. Both readers use the single envelope list in `aar_scan`; [ADR 0387](docs/adr/0387-the-clinician-s-words-are-read-apart-from-every-envelope-and-one-envelope-list-serves-both-readers.md) owns the splitting rules. Every extract prints its recognized injected-instructions count. It scans every main Claude and Codex transcript whose tool calls name the run directory, including archived Codex rollouts, and excludes drone transcripts. A fresh adversarial reader classifies observed corrections and sustains; the command grades population coverage, the watermark, the closed disposition vocabulary, landing evidence, and corrections placed on extractor-written entry kinds. Exit 0 is clean, 1 is a review finding, and 2 means no population was scanned or an unread remainder remains. Counts-only output is safe to paste. `--show`, the extract, record, and baseline are private working material.

Each scoped completion grader declares the same expected row, `the after-action review`, and enables it with `--submission`. Earlier drafting and preflight invocations report it as not graded. The terminal invocation fails when the submission-keyed record is absent or malformed.

Discovery is bounded before parsing: transcripts older than the run directory's platform creation time by more than 24 hours are skipped where that time exists, and the remaining files are parsed only when their raw bytes contain the run key. The extract reports the found, time-skipped, byte-skipped, and read counts. A grading run re-scans and reports later sittings without changing status. Legacy `orphaned-*.json` pointers are moved aside under the run's `aar/` directory on first contact and are never deleted.

An AAR-sourced tracker body is written under `<run>/aar/publications/`. `tracker_publish_hook.py` then refuses a normalized copied span at its measured floor, except for a stretch already published on the local `origin/main` reference, while ordinary tracker bodies remain unchanged. The gate checks quotation, not identity or PHI, and its ceiling belongs to `tracker_publish_hook.NOT_REACHED`.

The complete scanner boundary belongs to `aar_scan.DECLARED_LIMITS`, and the extract-entry vocabulary belongs to `aar_scan.ENTRY_KINDS`; this section copies neither object's rows.

The AAR reader's cause pointers and the one-way cause overrule follow ADR 0396 and `aar` steps 2–4.
Unverified causes land through the warning-bearing tracker body-file route, and reports count them
per round separately from candidates answered `not shown`. The command grades the recorded
pointers and publication evidence; the reader still decides whether the extract shows the claimed explanation.

### Draft revision change list

`tools/change_list.py` compares two retained Markdown showings and prints the sentence changes.
The four scoped coursework skills reach the procedure in
[revisions.md](skills/_shared/reference/revisions.md). Its comparison boundary belongs to
`change_list.DECLARED_LIMITS`; this section copies none of its rows. Covered by
`tools/test_change_list.py`, including retained-copy isolation against each skill's loader.

### Post-draft checks

The reference scan reads a `practicum-case-study` draft. This one reads **the record of the readers who read it** — `scratch/runs/<course>-<module>-case-study/checks.md`, the second fan-out's file — and it is [#240](https://github.com/mshamblin5150-code/clinical-skills/issues/240).

```bash
python tools/checks_ledger.py <a checks file>
```

Before every `practicum-case-study` step 9 reader round, the Grader handoffs rerun over the placed draft and keep their
raw output. The walks-only handoff needs no reader verdicts or output document:

```bash
python tools/checks_ledger.py <a checks file> --walks-only
```

It grades only the pre-review walk records, using their existing start dates and shape contracts.
Exit 0 is clean, 1 is a walk finding, and 2 means it did not scan; a read population prints the shared
`unread remainder` line. Missing or malformed walks are repaired before readers see the draft.
The full command before the go-ahead is unchanged; this mode supplies no check verdicts.

**The ticket is an asymmetry rather than a defect, and that is the whole argument for building it.** That skill has two fan-outs and they are one mechanism: N agents, one record each, into one Markdown file, headings written first, one writer. **[practicum-case-study](skills/practicum-case-study/SKILL.md) step 3's fan-out got a grader on [#214](https://github.com/mshamblin5150-code/clinical-skills/issues/214) and [practicum-case-study](skills/practicum-case-study/SKILL.md) step 9's did not**, so the second one's record shape was held by exactly what the first one's was held by before `research_ledger.py` existed — a sentence saying so, and a line in a by-eye checklist. #214's *what a written instruction cannot do is fail* transfers whole, and it transfers to the fan-out with **less** protection.

**Two cheaper answers were priced first and both were refused.** Extending `research_ledger.py` shares no record contract with it, so the module would have to dispatch on which file it was handed, and its exit-2 *no `## CLAIM:` record* limb would stop distinguishing an unreadable ledger from a checks file. The recognized field set and its row-specific ownership belong to `checks_ledger.FIELD` and the skill's worked records; this section copies neither. Declaring the absence in `SKILL.md` on [#164](https://github.com/mshamblin5150-code/clinical-skills/issues/164)'s terms costs one sentence and leaves the three silent-pass shapes standing. The clinician ruled the tool, 2026-08-19.

**One of its rows is stronger than anything `research_ledger.py` has, and how many rows there are is `checks_ledger.KINDS`'s to say rather than this paragraph's.** That grader has no expected count and says so, so three records where eight claims went out grade clean. Here the check table in `skills/practicum-case-study/SKILL.md` step 9 **fixes the set**, so a reader nobody spawned is a finding rather than a hole. The rest are the sibling's arguments arriving one file later: no check recorded twice, every heading carrying a `VERDICT`, `VERDICT` one of two words — a third is a failure because the field picks which rows run — a `defect` saying what and where, which is `specificity_scan.py`'s substance test, and since #255 a `clean` saying what it walked on the rows `SUBSTANTIATED_CLEAN` names. **That sentence read *the other four* and enumerated four while the tuple held five**, which is why it now names none: an enumeration in prose is a count wearing a disguise, and #255 added the sixth row one paragraph above the sentence declaring the count was not this paragraph's to state.

**The vocabulary is held in the module and derived in the test**, because a run directory is not a checkout and nothing at run time can read `SKILL.md`. `tools/test_checks_ledger.py` parses that table and asserts the tuple is it, which is `spelling_scan.py`'s arrangement with the conventions table and is there for its reason: a scanner holding a different answer than the file a reader opens is worse than none, because it reads as agreement.

**One shape the ticket named is deliberately not a row, and [#255](https://github.com/mshamblin5150-code/clinical-skills/issues/255) is what happened to it.** `VERDICT: clean` with an empty `FINDINGS` is [#182](https://github.com/mshamblin5150-code/clinical-skills/issues/182)'s *a block satisfies the gate by existing*, and no string test reaches it — a check that ran and found nothing writes what a check that reported nothing writes. #240 concedes it in the word *indistinguishable*, and **declining to grade it was right**: the only thing that reaches it is requiring a `clean` to say what it examined, which is a change to what the step asks a reader to write rather than a grader of what it already asks, and #240's brief was a grader. **That line is the one thing this whole directory is careful about, so the question went to the clinician instead.**

**It came back ruled on 2026-08-19, and it came back narrower than it was filed.** #255 offered all six rows or nothing and priced a third option; the clinician took the third. A `clean` says what it walked on **differential ordering** and **MDM completeness** — the ones where a wrong one is most expensive — and everywhere else the shape is still exactly what #240 declared, reachable only by the by-eye walk in [practicum-case-study](skills/practicum-case-study/SKILL.md) step 9. `filled_vitals_census.py`'s arrangement, and **the report names the graded rows on every run** rather than only when the row fires, because *say which is which* is the clause a report drops in silence. **[#299](https://github.com/mshamblin5150-code/clinical-skills/issues/299) added a third on 2026-08-20** — `the dose against the record that sourced it`, on the ground #255 could not weigh because the reading did not exist then: a wrong `clean` there is a **dose**. **Which rows and how many is `checks_ledger.SUBSTANTIATED_CLEAN`'s to say**, and this sentence named two of them as a closed set for one merge after that stopped being true. **How many rows there are now is `checks_ledger.KINDS`'s to say and is deliberately not restated here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms.

**`the reference list` staying out is the part of the ruling worth keeping**, and the ticket did not weigh it. That row is graded by `tools/reference_scan.py` rather than by a reader, so its `clean` is a command's exit status and there was never a reader to have walked anything — requiring it to narrate one would be asking a run to describe a tool. A test asserts that row is among the ones left alone, so widening the tuple has to answer for it in a diff. **That sentence stated the number until #277 added `the house style` and made it wrong** — how many are left alone is `checks_ledger.SUBSTANTIATED_CLEAN`'s to say against `EXPECTED_CHECKS`, and a count in prose beside a tuple in code is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) waiting for the next row.

**What the row buys is a shape and not a reading, and that was priced rather than glossed.** A lazy reader satisfies it with one stock sentence — `specificity_scan.py`'s R2 limit, which every substance test in this directory inherits. What changes is that the records on the rows `SUBSTANTIATED_CLEAN` names stop being unfalsifiable and become checkable by eye. **The report label got that distinction wrong first**: `clean_graded` counts the rows that *must* say what they walked and never the records that did, and a line reading `saying what it walked` reported bare cleans as having done the one thing they had not. Caught by rendering the report over a file of bare cleans rather than by reading the code, which is `block_scan.py`'s and `threshold_sheet.py`'s lesson a third time.

**Counts only by default and `--show` is PHI**, on `research_ledger.py`'s terms — the file lives under `scratch/` and a finding describes a draft written about a patient. **The one thing the default report names is a missing check**, and the string comes from the module's own tuple rather than from the file, so it draws on nothing the run wrote; a heading **outside** the table is counted and never named, because that string is the run's own text. That is `reference_scan.py`'s *what the code can draw on is bounded* used at the narrowest width it has been used at, and it is not this tool's `--show` becoming safe to paste.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a violation, **2 for every way of not having scanned**: no argument, no file, and **no `## CHECK:` record in it**. That last limb is `differential_scan.py`'s reasoning, and there is no dateless limb here because nothing in this file is measured against a date — the one row of `research_ledger.py`'s arrangement that does not transfer.

**The complete coverage boundary is `checks_ledger.DECLARED_LIMITS`.** This section points to that object without copying its rows; `practicum-case-study` step 9's inventory is the by-eye brief. **A clean scan is not a checked draft**, `skills/practicum-case-study/SKILL.md` says so beside the command, and a test asserts that sentence is still there.

Covered by `tools/test_checks_ledger.py`, which builds synthetic checks files in that file and a temp directory — **there is no committed checks file and there will not be one**, on `test_differential_scan.py`'s position: a reader's findings describe a draft written about a patient. The one thing it reads from the tree is **the skill's own worked record, which it runs the scanner over**.
### Case study house style

The post-draft checks read the *record* of the readers. This one reads the **draft itself**, and it is [#277](https://github.com/mshamblin5150-code/clinical-skills/issues/277) — the clinician read the first rendered Module 1 submission, returned seventeen findings, and asked the ticket in his own words: *"is there some machine checkable way to get this right every time... this prevents me from using this skill for future work."*

```bash
python tools/case_study_scan.py <a draft .md>
```

**Five of the seventeen were renderer defects and are fixed; twelve were house style, and every one of them is in the body.** `reference_scan.py` grades the reference list, `research_ledger.py` and `checks_ledger.py` grade the two fan-out records, and **nothing graded the case study's house style** — the rules landed as prose in `skills/_shared/reference/style.md` §1a and §8, which is exactly the arrangement [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220) ruled insufficient. [#214](https://github.com/mshamblin5150-code/clinical-skills/issues/214)'s *what a written instruction cannot do is fail*, arriving at the same skill a third time.

**The ticket's own premise sentence was wider than its measurement and its first comment says so** — *"nothing reads the body of the draft"* is false, `spelling_scan.py` walks tracked Markdown; *nothing grades the case study's house style* is the honest form and is what every row is about. Recorded because a claim wider than its measurement is the shape this repo re-derives wrongly later, and this one was in the premise.

**How many rows there are is `case_study_scan.KINDS`'s to say, and what they are is stated once — in [practicum-case-study](skills/practicum-case-study/SKILL.md) step 9, which is where a run reads them.** This paragraph enumerated all of them too until `/code-review` priced it: **an enumeration in prose is a count wearing a disguise**, which is this file's own ruling on `checks_ledger.py` one section down, and two hand-kept copies of a set held in code is [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220) with no test between them. There is a test between them now — `ROW_PHRASES` in `tools/test_case_study_scan.py` is keyed on the module's tuple and asserts each row has a sentence in the skill, so a tenth row cannot arrive as a rule only the scanner knows.

**It reads the Markdown and not the rendered `.docx`, ruled 2026-08-19**, and the blind spot that buys is named rather than hidden: most of the renderer defects the first submission shipped were invisible in the `.md`. What makes the reading honest anyway is that **it holds no parser of its own.** `docx_write.render_body` used to carry the Markdown loop inline while its own docstring named the risk — *a second pass over the same Markdown is a second parser to keep in step* — so the loop is `docx_write.blocks` now and both the renderer and the scanner consume it. **A line this calls a bullet is a `ListParagraph` in the document**, and that is a fact about one function rather than a claim about two. `reference_scan.py` importing `REFERENCE_HEADING` is the precedent, at the width of one heading; this is the same argument at the width of the whole parse. **The extraction moved no rendered output**, checked by rendering every tracked Markdown file plus a document written to carry the awkward shapes — fences, separators, nested lists, an escaped pipe in a table — through both versions and comparing, rather than by reading the diff. **The count is deliberately not stated**: the pre-extraction function is reachable only through `git show`, the population is whatever the tree held that hour, and a figure nothing re-derives is [#275](https://github.com/mshamblin5150-code/clinical-skills/issues/275) — which is where a sweep subagent found this sentence with a number in it.

**A fenced code block is not an escape, and that falls out of the parse rather than being decided here.** The renderer opens nothing on a fence, so a bulleted line inside one is a bullet in the finished document — which is why `spelling_scan.py`'s mention-versus-use rule deliberately does **not** transfer. The one rule this repo has that reads a backticked form as a mention is a rule about files describing rules, and a draft describes nothing.

**Some behavior is deliberately not a row, and that is the load-bearing half of the ticket.**

**The em dash is counted and never graded.** His words: *"generally I prefer not to use em dashes, just saying, though I do use them sometimes."* That is a preference with a stated exception, and a row keyed on it would refuse a document he would have written himself — [#215](https://github.com/mshamblin5150-code/clinical-skills/issues/215)'s own defect a third time, that ticket existing because a five-year recency filter cut a correct claim for a property the rule did not care about, and its closing comment recording the same mistake made again inside the fix. The count prints on every run; nothing fails on it.

**Authored numbering surprises are counted and never graded.** A numbered section that does not open at `1.` may deliberately continue the prior list. A drafted `1.` starts another sequence; only a different nonconsecutive transition is counted. The counts put both shapes in front of a reader without rejecting a correct document. [#402](https://github.com/mshamblin5150-code/clinical-skills/issues/402).

**And anything the run has to *reason* about.** A wrapper instruction inherited from a pediatric case does not apply to a 26-year-old, and the correct behavior was to fold the applicable substance into the section that already owns it and write no heading. **A row that approximated that would fire on a document that got it right.**

**#215's defect then arrived inside the row that is not about it, which is the finding worth the most here.** `no-stop-criterion` fires on a continuing order carrying no endpoint, and its first `ENDPOINT` pattern knew only *day* and *week*. So `Metformin 500 mg PO BID for 3 months`, `Alendronate 70 mg PO weekly x 6 months`, `for 1 year`, `x 72 hours` and `for 10 more days` were every one of them **failed for having no stop criterion while stating one** — a false alarm on a correct order, which is the outcome the whole em dash ruling exists to refuse. **A `PRN` order was the same defect one step further out**: a symptomatic order's endpoint is its indication, so asking one for a duration fires on every correct PRN analgesic, and `PRN` closes an order now with what that narrowing costs declared in `NOT_REACHED`. **All six were found by running the pattern over a set of realistic orders rather than by reading it** — `block_scan.py`'s and `threshold_sheet.py`'s lesson, which is that both of those parsers' bugs were caught by pointing them at real material and neither by a fixture.

**The scaffolding set is closed, and that is a ruling rather than a gap.** `Using OLDCARTS` and `Ordered, not assumed` were both invented by a run and there is no general shape for *"this sentence narrates the skill's discipline"* — a pattern that tried would fire on prose that reads perfectly well. `NOT_REACHED` owns the cost of a future phrase outside that set. **`Ordered, not assumed` is the sharpest of them because it is this repo's own idiom leaking into a graded document**, and it appears in no skill file at all.

**The skeleton is held in the module *and* checked against `SKILL.md` from the command**, which is #277's decision 1 answered with the third option its own comment recorded rather than either of the two it offered. `checks_ledger.py` holds its vocabulary and derives it in the test, because a run directory is not a checkout; `guidelines_catalog.check_legend` parses the published Markdown **in the command**. **A test binding fires for whoever runs the tests and never for the run writing the document**, which is the person the skeleton is written for — so `check_skeleton` runs on every scan.

**At most one recognized section is open at a time, and that sentence is in the code because the arrangement that was not cost a row.** Every name the scanner reads is a *peer* — no skeleton section nests inside another, and the three intake subsections sit inside a skeleton item that is never written as a heading. The first version kept a nesting stack and gave a label paragraph a level deeper than any heading so it would close a sibling label; against a **real** heading it therefore closed nothing, so `### Review of Systems` followed by `**Physical Examination:**` put the examination inside the Review of Systems and every one of its lines into both. **A draft whose ROS carried no closer and whose examination carried one reported `ros-no-closer` zero** — the row the clinician asked for, passing in silence on exactly the shape it exists to catch, and reachable only through the mixed-depth spelling no fixture happened to write. Found by the spec axis of `/code-review`.

**Counts only by default, and `--show` output is PHI**: read it, do not paste it. **Deliberately not `reference_scan.py`'s exception**, and it is that ruling's own test applied rather than refused on instinct — that module's output is bounded by what its code can draw from, and this one's is bounded by nothing, because a bullet's finding is the bullet's own text. **The measurement was taken anyway rather than argued**, on `reference_scan.py`'s salted-draft method: a marker driven through a draft built to fire the prose-quoting rows reaches `--show` and reaches no default report, and both directions are pinned.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a defect, **2 for every way of not having scanned**: no argument, no file, **no section it recognizes in the document**, **a skeleton disagreement**, and **a `SKILL.md` it could not read at all**. The third limb is `differential_scan.py`'s reasoning — a draft whose headings are written in a shape this cannot read would otherwise report zero defects and stand where a graded document should. The fifth is a claim about the *check* rather than about the rows, which all still ran. **Where a defect and a not-scanned limb both hold, 1 wins**, on that module's ordering, and the banner prints beside it so the finding reads as a floor — **and it took a second pass to make that banner true**, because it read *nothing here was graded* while printing a finding beside it, which is the wrong half of an honest report being the false half.

**A row in [practicum-case-study](skills/practicum-case-study/SKILL.md) step 9's check table is what makes it fire**, and it is the point rather than integration tidiness. `checks_ledger.EXPECTED_CHECKS` fixes the set, so a run that never scanned leaves a heading with no verdict and the ledger fails — the written instruction acquiring the thing a written instruction cannot do. It sits first because it is the **command** row for the whole draft; #306 has since added a separate clinical reader over that draft and the faculty material. **Adding the command row broke one sibling test, and what it broke is worth keeping**: `test_the_two_reference_rows_are_not_one_check` found its pair by index into the vocabulary, so a new row at the head of the tuple failed a test whose subject has nothing to do with position. It searches for the prefix property now, and covers a second such pair rather than the one that exists.

**What no row reaches** is written in `case_study_scan.DECLARED_LIMITS` and exposed in its original order as `NOT_REACHED`; [practicum-case-study](skills/practicum-case-study/SKILL.md) step 9 is asserted against that derived view in both directions — [#241](https://github.com/mshamblin5150-code/clinical-skills/issues/241)'s repair adopted at the outset rather than after the two copies drifted. **#323 puts the evidence disposition on each row rather than maintaining a second classification list**: the welded-drug blind spot is re-derived through `survey`, and whether a dose was sourced is re-derived through `research_ledger.prescription_findings`; the clinical, applicability, authorship, and rendered-page judgments remain declared readings. That is not a claim that a mandatory reader owns them; the separate ownership gap remains [#306](https://github.com/mshamblin5150-code/clinical-skills/issues/306). **The two findings in the clinician's list that mattered most clinically are both on it**: whether the ceftriaxone order's endpoint is the *right* endpoint, and the growth and development section that should not have existed. The first is [#289](https://github.com/mshamblin5150-code/clinical-skills/issues/289)'s and stays split from this deliberately.

Covered by `tools/test_case_study_scan.py`, which builds synthetic drafts in that file and a temp directory — **there is no committed case study and there will not be one**, because a finished draft lives under `output/` and is written about a patient, which is `test_reference_scan.py`'s position exactly. Three classes read committed files and each for its own reason: the skeleton is **derived** from `SKILL.md` rather than retyped, `NOT_REACHED` and the row set are bound to the step that names them, and the scanner is **run over the shapes `style.md` itself publishes** — a documented form the grader would refuse teaches the next run to write a draft that fails, and every substring test would still be green. The #323 class also runs every behavior-disposition limit and gives each a positive control proving its path is live. **Both completeness walks are AST walks**, on `test_console_codec.py`'s instrument and for its reason: this module's docstring names every row it has, so a text search for a row's name is satisfied by the prose explaining it.

**Both of those walks were wrong first, and both were found by feeding them a mutant rather than by reading them.** The row walk accepted a `Finding` built from a **local variable** — an `ast.Name`, so the assertion meant to refuse an opaque row passed one; it requires a module-level constant now. And the no-own-parser walk called `ast.literal_eval` on the first argument, so a pattern assembled by **concatenation** raised `ValueError` and took the test down rather than reading it, and one assembled from a named constant was invisible. `ENDPOINT` is built both ways today, which is how the ceiling became a live case rather than a hypothetical. **What is still out of reach is a pattern assembled at run time**, and that is `test_ls_files_coverage.py`'s ceiling declared rather than closed.

**One test was wrong in the way this repo keeps recording.** The class binding `NOT_REACHED` to the skill compared against the raw file and reported three of six items missing from a file that named all six — every item is long enough to be **hard-wrapped**, and a phrase broken across two lines is invisible to a substring search. That is `test_run_record_claim.py`'s finding arriving on a new check, and the comparison is against a whitespace-normalized block now.

### The corpus a voice model is built from

The case study house style reads the finished draft. This one reads the **corpus the voice behind it is modeled from**, and it is [#388](https://github.com/mshamblin5150-code/clinical-skills/issues/388) — [#213](https://github.com/mshamblin5150-code/clinical-skills/issues/213) built `scratch/voice-model.md` from 46 supplied documents, and the clinician's own ChatGPT export is roughly forty times that size.

```bash
python tools/voice_corpus.py <conversations.json>
python tools/voice_corpus.py <export> --match "improve this"
python tools/voice_corpus.py <export> --pairs --match "improve this"
python tools/voice_corpus.py <export> --open-search
```

**[voice.md](skills/_shared/reference/voice.md) §3 argues for that corpus directly**: it asks for *writing that already exists*, on the ground that *a sample written in order to demonstrate a voice is a performance of one* and *the tics that identify a person are the ones they are not watching*. **Nobody proofreads a prompt.** The 46 documents were all the second kind of writing — pasted, finished, watched — and the export is the first.

**It is a `tools/` module because a throwaway script got it wrong inside an hour**, which is #388's decision 1 ruled by the clinician on 2026-08-20. That pass took a user node's **immediate child** and gave up unless it was an assistant message with text; an export interleaves system, tool and reasoning nodes, so the reply is frequently a grandchild or deeper. **The figures are the module's to state and are deliberately not restated here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms — they are counted against one large file on one machine that nothing committed re-derives. **Its size is deliberately not stated either**, and that was a review finding rather than the draft: a byte count reads two ways depending on the convention, and this file already records two published figures for one artifact from exactly that.

**The failure direction is why it earned a test rather than a correction.** There was no error, no unparsed remainder, and every record the short walk found was correct — a complete-looking floor with nothing announcing it as one. That is `voice.md` §7's own subject and this file's extractor-coverage rule: **a matcher never gets to turn a partial read into a clean whole.** Had the first figure not been re-derived, the model would have been built from a fraction of the pairs while its own §5 section reported the corpus exhausted.

**The population is counted off the mapping walk and never off what the matcher recognized.** Every node carrying a message, by role, is the denominator; then every user message is filed into exactly one class and the classes sum to it, so the unread remainder prints on every run. **An unrecognized `content_type` is a named class rather than a silent drop, and it is a finding** — a rule that cannot recognize a member cannot count it as unread, so its own row is the only honest place for one.

**Two classes the ticket's own figures had pooled, and the split is load-bearing.** A **dictated** message is his words in a *transcriber's* sentence boundaries, so folding one into a rhythm measurement would put a machine's punctuation into a claim about how he writes; the **custom instructions** blob is a standing directive rather than writing to a reader. Both are counted and neither is prose. **Only typed messages are unwatched typing**, which is the whole §3 argument, and the report says which is which.

**`create_time`, and there is deliberately no fallback.** #388's trap 5: a previous pass dated conversations by decoding the conversation UUID's leading hex as a Unix timestamp, validated it against dates written inside messages, and reported the disagreements as explicable. It is right for about four in five and wild for the rest — a 2024 conversation decoding to 1979 — and **every drift claim in that pass rested on it.** A conversation with no stamp is reported **undated** rather than dated another way.

**That prohibition survived its first mutation and had to be re-earned, which is the finding worth more than the rule.** Reinstating the UUID decode left the whole suite green: the test written for it used a conversation id that is not hex, so the fallback failed by accident rather than by refusal, and a test passing for the wrong reason is what a green run hides. **The discriminating case is a conversation with no stamp and a decodable id**, it is written down as one, and it is [#253](https://github.com/mshamblin5150-code/clinical-skills/issues/253)'s *write the discriminating cases before the fix* arriving on a date instead of a keyword.

**The unit is a distinct conversation and both figures print.** #388's trap 2: one memoir passage recurs about twenty times, so a message count reads a single paste as twenty attestations — `voice.md` §4's two-sample rule satisfied by one document. Neither figure is printed alone.

**A pair is a mechanical floor and the qualification prints on every run rather than only when it fires**, on [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s ruling. The join is a matched message and the nearest assistant text below it; **deciding whether that response genuinely reworks the prompt requires a reader**, and #388 measured the gap — most records carrying both halves are the model answering a question, ghost-writing, or **imitating a voice it had been trained on**, which is `voice.md` §5's own warning that such a pair is the build grading its own imitation. **The hop distribution prints beside the count**, so a one-hop regression is visible rather than silent. **And his characters print against the reply's**, which is #388's first comment asking for the direction of a smoothing pass to be *measurable* per pair rather than only readable — a character count is a count, so putting it behind `--show` would have left it readable only.

**The same walk then had the mirror of its own defect, and it is the one worth copying.** It descended through an intervening **user** node, so where a turn's assistant message was empty it joined the request to the answer to the *next question* — a pair whose generic half is a different claim, which is what `voice.md` §5 forbids in as many words. The one-hop walk was **partial coverage reading as complete**; this was **over-reach reading as coverage**, and it is worse, because a missing pair is visible as a floor and a wrong pair is visible as nothing at all — nothing counted it, and its hop number was indistinguishable from ordinary interleaving. **The rate was measured against the export before the rule was changed rather than after**, and the figures are the module's to state. Found by the spec axis of `/code-review`, and **the discriminating case needs an assistant node carrying no text** — with a reply in that slot the walk stops there anyway and the rule is never exercised, which is this module's UUID-dating mutation arriving a second time.

**Counts only by default, and `--show` is PHI**: read it, do not paste it. **Deliberately not `reference_scan.py`'s exception** — that module's output is bounded by what its code can draw from, and this one's is bounded by nothing, because the export is whatever anybody typed for three years and a working nurse's chat history carries patient material. A `--out` target must be under `scratch/` or outside every checkout, on `name_index.refuse_target`'s rule and for its reason. **A refused write is not a refused read**: the run read the whole export, so the refusal is a note on stderr beside the report rather than instead of it.

**The open search has no seed list.** It counts phrases recurring across distinct conversations and
prints its conversations read and exact shared `unread remainder N` line on every run. Before those
figures are believed, planted normalized conversations pass through the same message reader,
classification, conversation grouping, and phrase counter as the supplied export. A nonzero open
remainder exits 2 unless a finding already establishes exit 1. `--show --open-search` prints the
candidate phrases and is private working material; counts remain the default.

**Exit status distinguishes not having read from having found nothing** — 0 clean, 1 for a finding, **2 for every way of not having read**: no argument, no file, a payload that is not a JSON list of conversations, no conversation in it, **no user message in any of them**, a `--match` that will not compile, **`--pairs` with no `--match`**, **`--show` with neither `--match` nor `--open-search`**, and a nonzero open-search unread remainder. The flag limbs are the module's own subject rebuilt inside it — a flag that silently did nothing, printing the coverage report and exit 0 — and the spec axis of `/code-review` found the original pair; issue #1427 widened `--show` only for the open mode that supplies its own selection. The no-user-message limb is `differential_scan.py`'s reasoning — an export holding only the machine's side would otherwise report a clean partition over nothing. **Two things are findings rather than not-read limbs** — an unrecognized `content_type`, and a conversation carrying no `create_time` — because both are things the module read and could not account for. *(This sentence claimed 1 wins over the undated banner on that module's ordering until both axes of `/code-review` priced it as **vacuous**: undated already returns 1, so there was no 2 for it to outrank, and the test beside it passed on whichever limb happened to be live. The limbs are driven one at a time now.)*

**What no row reaches is `voice_corpus.NOT_REACHED`, and this section deliberately copies none of it** — [#241](https://github.com/mshamblin5150-code/clinical-skills/issues/241)'s repair adopted at the outset rather than after two copies drifted, and a test asserts both this file and the module docstring point at the object instead of listing it. The sharpest limb is about **whose words a pasted paragraph is**, and the object states it — a matcher reads a message by who sent it, so the corpus's split into typed chat and pasted documents stays a reading rather than a row. *(A first draft of this sentence quoted that limb verbatim, which is the copy the rule forbids, and the test caught it rather than a reader.)*

Covered by `tools/test_voice_corpus.py`, which builds synthetic exports in that file and a temp directory. **The real export is deliberately not a fixture and there will not be one** — it is one file on one machine, it carries patient material, and its mined output is gitignored, which is `test_differential_scan.py`'s position exactly. **No count taken against it is asserted anywhere in that file.** Both of the module's load-bearing rules were driven red by mutation before they were believed: the one-hop walk, and the UUID dating fallback.

### Voice model shape

The section above reads the corpus a voice model is built **from**. This one reads the **model**,
and it grades shape alone.

Every line beginning `**` at column zero inside the pairs body is a pair candidate. A candidate outside the strict pair reader enters the shared unread remainder.

```bash
python tools/voice_model_scan.py [<voice-model.md>] [--show]
```

**With no path it reads the account-owned model through `repo_root.canonical_voice_model()`**, which is the
owning checkout's — a worktree has no model of its own and asking for one there is how the corpus
census used to fail before #93.

**It grades whether the model has the shape a model must have, and never whether it sounds like its
clinician.** That second question has no mechanical form and the module says so rather than
approximating it; `voice_model_scan.NOT_REACHED` owns the complete inventory and this section copies
no row from it.

The whole-writer section candidates are counted independently of their strict fixed-heading reader.
A duplicated fixed section is a shape finding; a near-miss heading enters the shared unread
remainder, so neither can disappear behind the three-record count.

**Counts only by default. `--show` prints finding detail from private working material and must not
be pasted.**

**Exit status distinguishes not having scanned from having found nothing** — 0 for clean reached
rows, 1 for a shape finding, 2 for every way of not having scanned, which the module enumerates in
`EXIT_2_LIMBS` rather than in prose. **A finding wins over incomplete coverage**, on
`differential_scan.py`'s ordering, so a malformed tail cannot hide a defect already established in a
register the command could read.

Covered by `tools/test_voice_model_scan.py`.

### Coursework voice-model identity

Immediately before drafting, the scoped coursework readers run
`python tools/voice_model_identity.py <run-directory> --write`. The command writes the canonical
path, digest, and existence state to its purpose-named run record. Their existing completion
graders enable the shared identity row with `--submission`: a noncanonical declared path is a
finding, while a digest that moved at the canonical path is incomplete coverage, and a finding
wins when both apply.

The complete ceiling belongs to `voice_model_identity.DECLARED_LIMITS`; this section copies no
row from it.

Covered by `tools/test_voice_model_identity.py`.

### Recorded image match

`tools/recorded_image_match.py` is Required before the first prose in the five coursework skills.
The shared [Recorded image match](skills/_shared/reference/voice.md#recorded-image-match-before-drafting)
owns its keyed handwritten record and invocation. The command checks the central point declaration
and selected whole recorded image against the canonical model before drafting; the six terminal
artifact graders also check that a selected image appears in the artifact. Missing or invalid
records and absent named images are findings (exit 1); an unreadable canonical model is incomplete
coverage (exit 2). A finding wins when both occur. A clean pre-draft check exits 0. Only the existing
absent-model banner preserves the shared voice rule's unmodeled drafting route; another exit 2
does not establish absence, and unmodeled drafting does not establish mechanical verification.

The model observation is shared by match, voice and imagery readers. Their model failures contribute
one model member to the host's unread total, separately from image-answer transcript observations.
Retained frozen grades bypass new model reads, and each current or unknown key uses its own dated
checks. The complete ceilings belong to `recorded_image_match.DECLARED_LIMITS` and
`voice_model_observation.DECLARED_LIMITS`; this section copies no row.

Covered by `tools/test_recorded_image_match.py` and `tools/test_recorded_image_hosts.py`.

### Coursework voice read

After a scoped coursework draft is final and before the go-ahead, one fresh context plants a
single generic rewrite in a copy and a separate fresh reader compares that copy with the canonical
model. The scoped completion graders enable the shared voice-read and model-owned profanity rows with
`--submission`; keyed records keep sequential discussion replies independent. Missing or malformed
records, an unflagged plant, an incomplete pair population, a real sentence placed on a generic
half, or moved identities are findings. A recorded no-subagent run and an unreadable model are
incomplete coverage rather than clean.

The complete ceiling belongs to `voice_read.DECLARED_LIMITS`; this section copies no row from it.

`tools/voice_read.py` also exposes the reader's quote-check command. Its inputs and exit statuses
are defined in [the Voice reader protocol](skills/_shared/reference/voice-read.md#3-the-voice-reader).
It uses the completion grader's sentence predicate without reading the planter's answer key.

Covered by `tools/test_voice_read.py`.

### Coursework imagery proposals

When none of the clinician's recorded images fits, the five coursework skills may propose one new
image from a domain evidenced in the canonical model. The working draft marks it; a separate
image stop after drafting and before the first grade, carrier, render or reader shows its paragraph,
domain and real behavior. A deck's completed PowerPoint is its draft. The
private `imagery-proposals.json` records `proposed`, `proposed-and-approved`, or
`proposed-and-removed`.

The six graders enforce that stop without `--submission` as well as at approval preparation.
The record carries the clinician's verified whole reply and time against the shown-draft time;
an unreadable transcript reports not verified. An approved image changed during repair is counted
before submission and reconfirmed at the final go-ahead (Gate 1 for an assignment). A yes updates
only its record; a no edits the draft and repeats its affected build, render, reads and ask. The
proposal-only stop is not the first full showing under Revisions. The graders report proposed,
approved, unresolved and changed counts, preserving one combined unread total per host.
They refuse an unresolved proposal, a domain without exact model evidence, an approved image absent
from the artifact, and a removed image still present. Approved text is returned by
`imagery_proposals.harvest_exclusions` and cannot become later voice-model attestation. The complete
ceiling belongs to `imagery_proposals.DECLARED_LIMITS`; this section copies no row from it.

Covered by `tools/test_imagery_proposals.py`.

### LMS attachment identity

`tools/lms_attachments.py <run> --submission <key[,key]>` checks the attachment appendix of
the sitting snapshot against its retained local copies. Exit 0 is clean, 1 is a record or
identity finding, and 2 is an invocation or run-directory refusal. Without `--submission`,
the row is not graded. The five coursework completion graders inherit the same row.
Before retrieving files, read [LMS attachments](skills/_shared/reference/lms-attachments.md).
The complete ceiling belongs to `lms_attachments.DECLARED_LIMITS`; this section copies no row.

### Case video capture

`tools/case_video.py` prepares private video and slide frames, then transcribes narration locally
with two model sizes after the slides have been read. Follow
[Case video capture](skills/_shared/reference/case-video.md) for the separate environment and the
keyed confirmation record. Only `practicum-case-study` and `peer-critique` inherit its completion
gate. Exit 0 completes a stage or a clean review, 1 is a review finding, and 2 means the capture
or invocation could not complete. The complete ceiling belongs to `case_video.DECLARED_LIMITS`.

### Coursework project context

Before recording a first draft observation, the context and voice-model identity
writes use the shared walk. An unreadable subfolder exits 2 without saving the
observation; restore read access and rerun. Links are not entered, and their
count prints at write time without changing the saved observation.

Before first prose, the five coursework skills write and confirm the purpose-named
`project-context.md`, retrieve every place owed by the account registry at
`repo_root.project_registry()` (`scratch/project-registry.md`), and run
`python tools/project_context.py <run-directory> --write`. The gate hashes opened file bytes and
supplied service text, stores only service identifiers and hashes, and writes one context digest.
Missing or duplicate owed places, incomplete search evidence, and unwaived unreadable or absent
places are findings. An unavailable registry or unregistered project is incomplete coverage and
stops for the clinician's answer.

Before each go-ahead, `python tools/project_context.py <run-directory> --go-ahead <submission-key>`
rechecks opened files for a read-only notice. Show every moved place and added memory-index
line before asking for approval. The memory index compares a multiset of nonblank line fingerprints
with trailing whitespace stripped; added lines are shown, while edits and removals are moves.
Other files retain whole-file comparisons. Both coursework approval paths repeat the check and
record a move as an incomplete pre-post grade. The saved result is bound to that approval revision;
showing a later notice preserves the result the clinician approved.
The same five completion graders enable the shared row with `--submission`. After recorded posting,
they carry forward the go-ahead result and name moves approved over by the clinician. A posted
approval predating the check is named, counted, and passes on this row. An unposted key keeps the
whole-file completion recheck, except that the memory index and its subject lists are compared by
lines (ADR 0391 ruling 8). Service text is not retrieved again, and a finding wins.
Their shared heading read binds `CONTEXT-DIGEST` to the items retained when the read was taken.
Edited or removed items, or added places or opened items, break it; appended memory-index lines
preserve it. A posted item's read is not rebound. It permits only `agrees`, or `none`
on a confirmed `none` run. The complete ceiling belongs to `project_context.DECLARED_LIMITS`; this
section copies no row from it.

Covered by `tools/test_project_context.py` and `tools/test_heading_read.py`.

`heading_read` checks reader-written ITEM quotes against the exact recorded source path and
digest through `project_context.recorded_item_sources`. The source reader selects the context
digest named by the read, including retained populations. File bytes are hashed before reading;
Word extraction is followed by a second hash. Each host carries the shared item report and
includes unread source members once in its existing total. Approval-based starts protect earlier
items. `heading_read.DECLARED_LIMITS` owns the text, absence and service-item boundaries.

### Discussion post grading

`discussion-post` produces one graded initial post. This grades it against the bar that post was
signed to.

A reread record whose posting is not recorded in the approval record is a shared unread remainder. With no recorded posting route, the posted-reading rows remain `not graded` rather than becoming a candidate population.

```bash
python tools/post_html.py <the Markdown> <the HTML submission>
python tools/discussion_post_scan.py <a run directory> --draft <the Markdown> [--html <the submission>] [--docx <the archive>]
```

**The HTML command writes the exact submission bytes loaded into Canvas's raw editor.** It consumes
`docx_write.blocks` and the shared format-neutral inline splitter rather than implementing another
Markdown parser. A Canvas-box pass retains that exact HTML and readable captures in a new
`render/pass-N/`; the scanner derives the reading denominator from the shared block path rather
than trusting the record. The complete load, capture, fallback, and two-gate contract is published
in `skills/discussion-post/SKILL.md` rather than copied here. `discussion_post_render.py` remains the
reader for historical Word-page passes and is not part of the active submission route.

**The source is a run directory and the draft is named separately**, because the two live apart: the
provenance record under `scratch/runs/<course>-<module>-discussion/` and the handoff under
`output/discussions/`. The rows, their vocabulary and their gated sets are
`discussion_post_scan.ROWS`, `KINDS` and `GATED_ROW_SETS`; the coverage boundary is
`DECLARED_LIMITS`. **This section points at all four and copies no row.**

**`--html` and `--docx` are independent gates rather than extras.** HTML owns the graded submission
rows and retained Canvas-box evidence. DOCX owns only the reported archival paragraph-text parity
count. Without the corresponding input those rows print `not graded` rather than `0`, which is
[#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s ruling: an absent input
never masquerades as a passing count.

**Counts only by default; `--show` includes finding detail and is private working material.**

**Exit status distinguishes not having scanned from having found nothing** — 0 for passing
mechanical rows, 1 for a finding, 2 when the run could not be completely scanned.

Covered by `tools/test_post_html.py`, `tools/test_discussion_post_render.py`,
`tools/test_discussion_post_scan.py`, and `tools/test_discussion_post_skill.py`.

### Peer critique grading

`peer-critique` produces one graded eight-heading peer clinical critique of a classmate's case
study. This grades it.

Every roster post is a candidate for one `AUTHOR` read. A post without that field enters the shared unread remainder.

```bash
python tools/peer_critique_scan.py <a run directory> [--show] [--submission critique.md]
```

The artifact is `critique.md` and the roster is every `posts/*.md` carrying one `AUTHOR:` line;
another post layout is unread and the command says so. Its rows, their vocabulary and the complete
coverage boundary are `peer_critique_scan.ROWS`, `KINDS` and `DECLARED_LIMITS`. **This section
points at all three and copies no row.**

The posted-reading check requires `POSTED`, `READ`, the current critique fingerprint, and a
recognized verdict with substantive detail. It checks that `LEGACY-DISPLAY` opens with `expected`,
`differs`, or `unreadable` followed by a reason; the observed display remains outside grading.
An unreadable record reports did-not-scan with exit 2.

**The word ceiling is reported and never graded, and that is the house rule rather than a
concession.** The course spec states a range; a floor is a finding because a critique under it has
not answered eight headings, and a ceiling is a count because no stated maximum is honored. The
clauses a ceiling removes first are the ones that bound a claim.

**The literal ampersand is counted because the posted reading has one exact comparison to make.**
The stored comment text is compared with the source, including its ampersand count. The 2026-09-12
Bluefield observation found that Canvas stored a literal `&` correctly and its formatted HTML
carried it correctly, while the legacy peer-review page displayed it as `&amp;`.
[ADR 0204](docs/adr/0204-a-peer-critique-posts-to-the-peer-review-comment-and-its-ampersand-is-typed-literally.md)
records that observation and [#991](https://github.com/mshamblin5150-code/clinical-skills/issues/991)
is its build. That dated display behavior is accepted and remains outside the grader, so the source
count is reported rather than graded.

**Counts only by default; `--show` names classmates and is private working material.**

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a
finding, 2 for every way of not having scanned, which the module enumerates in `EXIT_2_LIMBS`
rather than in prose. **A finding wins over incomplete coverage**, on `differential_scan.py`'s
ordering.

`python tools/post_text.py <critique.md> <critique.txt>` builds the plain Canvas comment
through `docx_write.blocks` and `inline_spans`. It preserves prose, paragraph spacing, list
markers, reference URLs, and literal ampersands while removing supported Markdown formatting.
Unknown shapes refuse with exit 2 and a source line; exit 0 writes the build. The refusal is a
floor over recognized syntax, not proof that every possible Markdown construct is detected.
The peer-critique grader rebuilds an existing `critique.txt` byte for byte and refuses a difference;
a posted agent route with no build is a finding. Stored-comment comparison remains reader-owned.
Covered by `tools/test_post_text.py`.

Covered by `tools/test_peer_critique_scan.py` and `tools/test_peer_critique_skill.py`.

### Claude output access

`python tools/claude_output_access.py` reads user-level Claude Code settings for a directory entry
resolving to `repo_root.output_root()`. Exit 0 means the saved entry is present; exit 1 means it is
absent and prints machine-specific JSON for the clinician to merge by hand; exit 2 means settings
could not be read or parsed. The command never writes settings. Its module docstring owns the
boundary: saved configuration establishes neither browser access nor Codex permissions.

### Clinical credential settings

`python tools/clinical_credentials.py` reads the owning account profile's
`SIGNATURE-CREDENTIALS` and `PRESCRIBING-CREDENTIALS` pair.
After the clinician answers, `--signature "<answer>" --prescribing "<answer>"` saves both
values while preserving unrelated profile settings. Exit 0 means both saved choices were read;
exit 2 means an unread profile, missing or ambiguous choice, or invalid answer pair.
The skill owns asking once and saving missing answers before drafting; the command supplies
no credential defaults. Signature credentials describe the clinician as themselves;
prescribing credentials describe the role assigned by a case study's prescription block.
Tests in `tools/test_clinical_credentials.py` exercise silence, persistence, and refusal.

### Course assignment artifact grading

`bar_signatures.py` signs all five coursework bars with `--skill <skill-name>` and `--reply`
carrying the whole clinician answer. Each grammar is checked before the shared mechanism writes
`SIGNED:`, retains the signed version and records its digest and verified reply. The four additional
skills' completion graders and the research ledger compare the bar with the latest signature;
a reused post bar is checked, never re-signed by a reply ranking. `checks_ledger` also binds a
case-study bar walk's `bar_sha256` to that latest signature. A pre-command hand-dated bar reports
not graded through the completion-check registry. Changed lines are shown before re-signing;
the reader-owned reach and current lock posture belong to `bar_signatures.DECLARED_LIMITS`.

`assignment_bar.py` signs a deck or DOCX bar after clinician confirmation:
`python tools/assignment_bar.py <run-directory> --reply "<whole confirming reply>"`.
It writes `SIGNED:`, retains every signed version, and binds the signed bytes and reply in
`bar-signatures.json`. It uses `approval_record`'s whole-message verification; matching words
does not prove their subject. An unreadable transcript is recorded as `not verified`.
Exit 0 means the bar was signed; exit 2 refuses an unreadable bar or an absent reply.
The dispatcher and submission gates refuse changed signatures and missing current signatures;
the completion-check registry supplies the legacy boundary.

`title_page_credentials.py` reads or records the account's `TITLE-PAGE-CREDENTIALS` choice in the
owning checkout's profile. Run `python tools/title_page_credentials.py` to read it or
`python tools/title_page_credentials.py --record "<answer>"` after the clinician answers; `none`
omits the line. Exit 0 means a unique saved answer was read, and exit 2 means an unread profile,
silent or duplicate setting, or invalid answer. It preserves other profile fields, refuses
duplicates instead of selecting one, and applies no APA default. The course-assignment workflow
uses the answer for Word title pages and deck title slides.

The assignment family in `docx_word_probe.py --assignment-word` measures the producer's title,
caption, embedded figure, and figure-note shapes with installed Word. Its dated record is
`skills/course-assignment/references/assignment-word-calibration.json`, guarded by the Word-free
shape equality tests in `test_docx_word_probe.py`; full `--word` includes the same family.

`course-assignment` produces one PowerPoint deck or rich Word document under a discriminated signed
bar. `course_assignment_scan.py` reads the common envelope once and dispatches to the deep deck or
DOCX grader; direct deck commands remain accepted for existing runs.

```bash
python tools/course_assignment_scan.py <a run directory> --artifact <the deck or DOCX>
python tools/deck_scan.py <a run directory> --pptx <the PowerPoint deck>
python tools/deck_render.py <a run directory> --pptx <the PowerPoint deck>
python tools/assignment_docx.py <the assignment JSON> <the Word document> [--force]
python tools/assignment_docx_scan.py <a run directory> --docx <the Word document>
python tools/assignment_docx_render.py <a run directory> --docx <the Word document>
python tools/course_assignment_scan.py <a run directory> --artifact <the deck or DOCX> --submission <artifact stem>
```

The package scan owns its mechanical rows in `deck_scan.ROWS` and its reader-owned coverage
boundary in `deck_scan.DECLARED_LIMITS`; this section points to those objects without copying
their contents. The scan reads slide faces for container limits and slide faces plus speaker notes
for claim tracing. Counts print by default, while `--show` exposes artifact text and remains private.
Exit 0 is clean, 1 means a finding, and 2 means the input population was not completely scanned.
Referenced SmartArt and chart members that cannot be read enter that same shared unread remainder,
along with unread heading-read records.
At completion, the package scan also joins the run's `rendered.md` record to the highest retained
pass and invokes the grader paired in `aar_scan.COMPLETION_GRADERS`; the full record contract stays
in `skills/course-assignment/SKILL.md` rather than being copied here.

The render command asks a newly owned PowerPoint process for one page-faithful PDF and rasterizes
that export to one PNG per slide in a new `render/pass-N/` above the highest retained number. It retains a pass only after
every page is readable. If PowerPoint export is unavailable, `--clinician-export <PDF>` accepts the
clinician's export through the same raster and retention checks. The complete route, escalation,
and visual comparison obligations live in `skills/course-assignment/SKILL.md`.

The DOCX producer owns configurable title-page metadata, native styles, and an optional command
matrix and accessible system-relationship figure, each written only when the spec supplies it. Its grader owns `assignment_docx_scan.ROWS`; its renderer
asks a newly owned Word process for PDF and then XPS, retains the page-faithful export and page
pixels, and binds the highest pass to the canonical raw `.docx` through its SHA-256. The complete
DOCX production, visual-reading, two-gate Canvas, and by-eye limits live in
`skills/course-assignment/references/docx.md`; that branch binds the reader-owned boundary in
`assignment_docx_scan.DECLARED_LIMITS` rather than copying it here.

Covered by `tools/test_deck_scan.py`, `tools/test_deck_render.py`,
`tools/test_assignment_bar.py`, `tools/test_assignment_docx.py`,
`tools/test_assignment_docx_render.py`, `tools/test_assignment_submission.py`, and
`tools/test_course_assignment_skill.py`.

### Discussion reply grading

The post grader reads one initial post. This reads a run's **replies**, and the difference that
matters is the roster: a reply is addressed to a named classmate and the grader checks that the name
is one the run actually read.

Reference candidates dropped by `_valid_references` enter the shared unread remainder rather than silently shrinking the graded reference population. Roster posts without a readable `AUTHOR` field enter the same remainder while readable neighbors remain gradeable.

```bash
python tools/discussion_reply_scan.py <a run directory>
```

**Its coverage ceiling is stated rather than implied**: every `posts/*.md` carrying one `AUTHOR:`
line. Another post layout is unread, and the module says so. The rows and the complete inventory of
what a clean run does not establish are `discussion_reply_scan.ROWS` and `NOT_REACHED`.

**`--show` may name classmates**, so its output is private working material and must not be pasted —
a stricter reason than the sibling's, and one `reference_scan.py`'s pasteable exception does not
reach, because what this command can draw on is not bounded.

**Exit status distinguishes not having scanned from having found nothing** — 0, 1 for a finding, 2
when the run could not be completely scanned.

Covered by `tools/test_discussion_reply_scan.py`.

### Scratch work

`tools/scratch_work.py` is the one producer for agent working material under the `scratch/sessions/` namespace. A ticketed Session calls `python tools/scratch_work.py ticket "$TICKET_NUMBER"`; ticketless work calls `python tools/scratch_work.py sweep "$(date +%F)"`. Both forms resolve through `repo_root.scratch_root()`, create the selected child, and print its path. The ticket form prints a Ticket directory; the sweep form prints its named sibling. Neither can return a path at the scratch top level.

**It deduplicates a destination and enforces nothing.** Every documented tracker harvest calls it so none computes a mutable branch key; `scratch_census.py` remains the gate for material written outside the accounted namespace. A follow-up Session on one ticket deliberately reopens its predecessor's Ticket directory and finds the work. The unresolved concurrency and worktree-removal boundaries live in `scratch_census.DECLARED_LIMITS` rather than being copied here.

### Tracker population

`tools/tracker_population.py` derives the three-file manifest that bounds a
full tracker harvest. It reads the kept GraphQL issue/pull-request totals and
the two kept `per_page=1` HTTP comment probes; it opens no socket. The GraphQL
text passes through `github_graphql.read_response` with no declared absences,
so any complaint makes the population not derived. A comments
probe with `rel="last"` contributes that last page, while a probe without the
header must carry zero or one JSON row and contributes its array length. Any
other probe shape exits 2 without writing the manifest. Run these probes before
the paginated harvest so tracker growth cannot produce a false complete result.
The shared payload reader's boundary belongs to
`github_graphql.DECLARED_LIMITS`; this section copies none of its rows.

### Tracker scan

Every tool above reads a file somebody can point at. This one reads **what a public flip publishes that a file scanner does not**, and it is [#212](https://github.com/mshamblin5150-code/clinical-skills/issues/212)'s remaining surface made runnable. `phi_scan --all` walks `git ls-files`, which is the tip and nothing else; #212's ruling comment was blocked on issue and pull-request text, pull-request diffs, and commit messages, and [#104](https://github.com/mshamblin5150-code/clinical-skills/issues/104) records the last of those as scanned by nothing.

```bash
: "${TICKET_NUMBER:?set TICKET_NUMBER to the current ticket number}"
H=$(python tools/scratch_work.py ticket "$TICKET_NUMBER")
mkdir -p "$H"
gh api graphql -f owner=OWNER -f name=REPO -f query='query($owner:String!,$name:String!){repository(owner:$owner,name:$name){issues{totalCount} pullRequests{totalCount}}}' > "$H/tracker-issues-population.json"
gh api --include "repos/OWNER/REPO/issues/comments?per_page=1&page=1" > "$H/tracker-comments-population.http"
gh api --include "repos/OWNER/REPO/pulls/comments?per_page=1&page=1" > "$H/tracker-reviews-population.http"
python tools/tracker_population.py "$H/tracker-issues-population.json" "$H/tracker-comments-population.http" "$H/tracker-reviews-population.http" --write "$H/tracker-population.json"
gh api --paginate "repos/OWNER/REPO/issues?state=all&per_page=100" > "$H/tracker-issues.json"
gh api --paginate "repos/OWNER/REPO/issues/comments?per_page=100" > "$H/tracker-comments.json"
gh api --paginate "repos/OWNER/REPO/pulls/comments?per_page=100" > "$H/tracker-reviews.json"
python tools/tracker_scan.py --harvest "$H/tracker-issues.json" "$H/tracker-comments.json" "$H/tracker-reviews.json" --population "$H/tracker-population.json"

git config --add remote.origin.fetch "+refs/pull/*/head:refs/remotes/origin/pr/*"
git fetch origin
python tools/tracker_scan.py --commits --history --paths
```

`--history` follows ADR 0415 ruling 7: blobs use their labeled file path for
declared date positions, and any committed fixture-content path keeps a blob's
dates graded. Other blob dates are counted per top-level area; `--show` reveals
them. The report counts blobs committed under multiple paths. Commit messages,
path records, and tracker records keep their existing grading.

**History verdicts bind one immutable file version.** The ledger's
`blob_findings` rows use the full blob id, line, rule and containing-line digest;
`--draft-verdicts` produces blank candidates without matched text. Before ruling
a historical finding, follow [Finding verdicts](docs/agents/issue-tracker.md#finding-verdicts)
and ADR 0438: agents classify only blobs marked origin-reachable in `--show`.
Every surface with a corpus-name finding prints `phi_scan.review_hint` when
unreviewed names remain; that pointer is a review route, not a finding verdict.

**The recurring trigger is the tracker event, owned by Actions.** Issue and
pull-request titles and bodies, issue comments, review bodies and review
comments run [.github/workflows/tracker.yml](.github/workflows/tracker.yml) when
they are created or edited. The workflow scans the **changed record**, not a
fresh copy of the whole tracker: replaying the historical surface would repeat
#264's already-triaged findings on every comment until a new finding became one
more line in an always-red report. Creation and edit are the publication events,
and an edit scans only the title or body named in GitHub's `changes` object, so
cleaning one field does not replay an unchanged finding in the other. The
incremental boundary loses none of the current text a full harvest can read.
GitHub's retained pre-edit revisions remain outside the API on the ruling below.

For issue and pull-request titles, the changed-record host runs PHI shape, the
two title-scoped integrity predicates, coordinate accompaniment, and branch
path triggers. Measurement and Filed-from remain body-only. An `opened` event
grades both fields; a title-only edit does not re-grade the unchanged body.

**It is a shape layer run and says so on the check.** `scratch/` must never
reach a runner, so Actions passes `--allow-no-corpus`, preserves the scanner's
dead-layer banner in the step summary and claims no patient-name coverage. The
maintainer's clone remains the owner of a full harvest or git-surface run, where
the corpus layer is live; if its name index is present but short,
`tracker_scan` prints the same shortfall and remedy as `phi_scan`. A pre-push
hook was declined as the trigger: a comment is published without a push, and a
push can happen before the finishing sweep writes its comments. This is #260's
ruling, 2026-08-20. The separate pre-publication path is documented under
**Tracker publish hook** below; it is not the git hook #260 declined.

**A publication whose text the hook cannot read is refused**, on every kind in
`UNREADABLE_REMEDIES` and only on a route in `PUBLISH_ROUTES` -- an
unrecognized command is untouched. That is
[ADR 0096](docs/adr/0096-an-unreadable-publication-is-refused-and-expansion-is-reconstructed-from-the-command-as-typed.md),
ruled on [#745](https://github.com/mshamblin5150-code/clinical-skills/issues/745):
the gate returned *allow* whenever it could not parse its own input, so the one
limb that refuses was absent exactly when the hook could least vouch for the
text, and the message read as advice about a missing file rather than as **this
publication was not scanned**. **It cost two recorded escapes** -- a
non-conforming branch-state block on #745's own sweep, and a dead citation on
#708's, four publications going out ungraded in that second session alone.

**What it reads is the command as typed rather than the shell's expansion of
it.** An inline body or title is readable only when every segment is
single-quoted or an outside-quote escaped character, so the hook can reproduce
what the shell will deliver. Body-file resolution is reconstructed:
assignments made in the same command are substituted, including where a
variable names only the leading part of a path, and a Git Bash `/c/...` path is
also tried in its Windows spelling. **A form it cannot reconstruct is refused
rather than guessed at.** The kinds and their remedies are
`UNREADABLE_REMEDIES`'s to say, and what a clean run does not establish is
`NOT_REACHED`'s; neither is listed here.

**When a denominator-graded full harvest last really ran, what population it
covered, and what it found is what
`python tools/tracker_scan.py --harvest` records and prints; the bare
`python tools/phi_scan.py` commit path states that marker's age** -- ADR 0077
ruling 7, on
[#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms.
The date, per-file population and ruled/unruled finding counts live only in the
committed marker and the command's report; this paragraph carries none. This
paragraph used to carry the result
itself and it went stale in the direction nobody notices. **The carrying
record and the finding ticket are two records four days apart, and a first
draft of this sentence merged them into one**:
[#498](https://github.com/mshamblin5150-code/clinical-skills/issues/498) was
published four days after that harvest and carries the very finding class the
prose reported absent, and
[#646](https://github.com/mshamblin5150-code/clinical-skills/issues/646) found
it nine days after the harvest rather than four. A dated result in prose reads
as a current property of the tracker, and no edit to a sentence fails.

**`tracker_scan` opens no socket**, which is `research_ledger.py`'s ruling adopted whole rather than a fresh one: the fetch is a documented `gh` command whose output is a file, so the scanner stays offline, stdlib-only and testable, and the harvest is a thing a reader can keep and re-scan.

**The refspec configuration is once per clone, and it is persistent on purpose.** A one-off fetch creates `refs/remotes/origin/pr/*` without teaching the remote where they came from, so `git fetch --prune` deletes every one and an ordinary fetch never refreshes them. With the refspec in `remote.origin.fetch`, prune preserves live pull heads and every ordinary fetch refreshes them. `tracker_scan` refuses the git surface when the configuration is absent even if old pull-head refs remain, because presence alone cannot distinguish current refs from stale ones. [#294](https://github.com/mshamblin5150-code/clinical-skills/issues/294).

**Into `scratch/`, and that is not tidiness.** The harvest is the tracker's entire text, so a finding is *in the file you just wrote*. `scratch/` is the firewall's own directory — gitignored, and `phi_scan`'s path layer refuses to commit from it even under `git add -f`. Anywhere else in the tree it is a file full of tracker prose one `git add -A` from being tracked with no net under it, which is [#176](https://github.com/mshamblin5150-code/clinical-skills/issues/176) and [#223](https://github.com/mshamblin5150-code/clinical-skills/issues/223)'s subject arriving on a file this tool tells you to create.

**The inputs do not map one-to-one to #212's surfaces.** `--history` reads every **blob** reachable from a ref, and that is the pull-request limb: a merged pull request's diff is made of blobs, every one reachable once the merge lands. It is also the limb `phi_scan` cannot reach at all, because a file deleted or rewritten five commits ago is not in `git ls-files` — **which is why #212's own scan had to be hand-written and why the figures it published were re-derivable by nothing.** `--paths` is an additional surface #212 never asks for; it is here because a filename is published too and costs one `rev-list` to read.

**A record cannot exempt itself and a file can, which is the one asymmetry here that is not `phi_scan`'s.** `scan_lines` was split out of `scan_file_text` for it. A blob **was** a file that somebody reviewed, so `--history` honors a `phi-scan: synthetic` declaration exactly as `phi_scan` does; an issue body was typed by whoever opened the issue and may not. The argument is not hypothetical — **the finding this tool was built to catch is a ticket about the `dob` shape that quotes a real one**, so the record most likely to carry an identifier is exactly the record that would have carried the pragma. `Record.is_file` is which, and it is the only thing that field decides.

**Reachability is the boundary of publication, and it cuts both ways.** #212's scan walked `git cat-file --batch-all-objects` — every object in the local database, including ones no ref reaches. Those were never pushed, so a finding in one is not an exposure, and here the unreachable set carries findings the reachable set does not. **And the same walk under-reads**: a pull request whose branch was deleted after merging keeps its head at `refs/pull/N/head` on GitHub, which an ordinary clone does not fetch. **So a default clone is wrong in both directions at once and both directions are silent** — which is why `--commits` and `--history` refuse until the persistent pull-head refspec is configured and a pull-head ref is present, printing the setup commands, and why `--history` prints the unreachable blob count beside the reachable one. **The figures are deliberately not restated here**: they are what the command prints, they move on the next commit and on the next `git gc`, and one such number copied into prose is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) and [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180) at once. A first draft of this section stated them and was caught in review.

**What it cannot reach, named rather than left to be discovered, and two limbs of it have already cost something.** A commit pushed and then force-pushed away is reachable by SHA on GitHub and by nothing here. A harvest goes stale the moment anybody comments. **GitHub keeps a previous revision of every edited issue and comment and serves it to anyone with read access, and the API exposes no way to read or delete one** — so a redaction this tool prompts is not the same as the text being gone, which was found *after* the flip and ruled acceptable by the clinician on 2026-08-19. Date rewriting was a third limit when this scanner found one real corpus day only as an ordinary shape hit: the corpus held a dashed two-digit-year literal and two commit messages used slashes and a four-digit year. **#261 moved that responsibility to `phi_scan`**, which now normalizes parseable corpus dates across US numeric, written English and ISO forms. Renderings outside those declared families still escape unless the shape layer recognizes them. **Writing the literal into this paragraph was the first draft and the hook refused the commit**, which is `differential_scan.py`'s #153 and `spelling_scan.py`'s homoglyph map a third time: describing the defect reproduced it.

**Counts only by default**, on `phi_scan.py`'s terms and for its reason: a finding here is a patient identifier. **`--show` output is PHI**: read it, do not paste it. Deliberately **not** `reference_scan.py`'s exception — that module's output is bounded by what its code can draw from, and this one's is bounded by nothing, because it reads whatever anybody typed.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a finding, **2 for every way of not having scanned**: no surface named, a harvest file absent or not a JSON list, no record in any surface, a git command that failed, no persistent pull-head refspec, no pull-head ref without the acknowledgment, and no corpus without `--allow-no-corpus` or `clinical.phiAllowNoCorpus`. **Where a finding and a not-scanned limb both hold, 1 wins**, on `phi_scan.py`'s own ordering — and **the first version got that backwards for the corpus limb**, returning 2 before scanning at all, so a real `dob` hit was suppressed and reported as *did not scan*. Its own test class stubbed the corpus check out, so nothing in the suite could see it; `/code-review` found it. A `git` failure gets its own exception for the same reason: `for-each-ref` returning nothing because it failed reads exactly like a repository nobody has fetched the pull heads into.

Covered by `tools/test_tracker_scan.py`, which builds synthetic harvest files and throwaway checkouts in a temp directory on `test_skills_mirror.py`'s arrangement. **The real tracker is deliberately not a fixture** — it is fetched over the network and changes every time anybody comments, and #212 carries three sweeps whose surface figures disagree with each other for exactly that reason. A test keyed on it would be measuring the day it ran, so no count of issues, pull requests or blobs is asserted anywhere in it.

### Tracker records

`tools/tracker_records.py` owns the six-value `TrackerRecord` and the adapters
for GitHub Actions events, parsed `gh` publications, and GraphQL readback.
Container and surface remain separate axes; consumers add their private
provenance fields around this record rather than rebuilding webhook envelopes.

### Tracker branch scope

`tools/tracker_branch_scope.py` reads one GitHub event record and the checked-out
default-branch tree. It grades the dated branch provenance and repository-path
citations required by `docs/agents/issue-tracker.md` without printing the
record body. Exit 0 means the record is scoped or outside the gate, 1 means a
branch-state or path-citation rule failed, and 2 means the event could not be
graded.

The tree is read through `git ls-tree -z` as bytes, split before
`surrogateescape` decoding. A citation join tries both the authored raw path and
its UTF-8 URL-decoded form, without normalizing the tree side; membership,
tree-directory resolution, and near-miss detection share that rule. If the
tree read fails, citation resolution reports `NOT GRADED` and publication
continues unless another branch-scope rule independently refuses it.

Its positive scope form — `this text rests on main at <commit>` in the exact
documented block — is accepted only when that commit is an ancestor of
`origin/main`. A failed fetch accepts the form with an explicit unverified
declaration rather than turning a stale local ref into a false refusal. A
bold-only scope attempt gets a blockquote-limb diagnostic without its body.

A clean run establishes only what that bounded event and tree can establish.
The complete boundary belongs to `tracker_branch_scope.NOT_REACHED`; this
section points to the object and copies none of its rows.

Covered by `tools/test_tracker_branch_scope.py`, which drives synthetic issue,
pull-request, comment, and review events through the public grader and uses
throwaway trees for path resolution. It opens no live tracker record.

### Tracker merge receipt

`tools/tracker_merge_receipt.py` reads the pull-request JSON already fetched by
the workflow, grades the explicitly authored ticket plan, and emits one bounded
receipt row per accepted binding. In normal mode, exit 0 means a binding or a
reasoned no-ticket declaration was found, 1 means the plan is empty or contains
a declined reference-shaped line, and 2 means the input cannot establish a
completed merge into `main`; `--check-plan` applies the same plan verdict before
merge.

After a merge, `--publish-plan` reads every bound ticket's live labels and
comments, builds the same `issue_comment: created` event the public tracker
would expose, and runs the shared tracker-event check set over every receipt
before any tracker mutation. A refusing receipt leaves every planned comment
unposted and every `in flight` label present. A canonical receipt naming the
same pull request and claim is already landed regardless of author; it is not
posted again, and its label is still removed.

`parse_merge_receipt` is the branch-scope workflow's production reader. Its
full-body match is deliberate: the bot can publish the immutable receipt while
the ticket still carries `in flight`, then the same merge loop discharges that
label; prefixing the receipt onto other prose is not an escape.

A clean run establishes only the bounded plan verdict above. The full boundary
belongs to `tracker_merge_receipt.NOT_REACHED`; this section points to the
object and copies none of its rows.

Covered by `tools/test_tracker_merge_receipt.py`, which builds synthetic pull
request and commit JSON and round-trips the canonical receipt grammar. It
publishes no tracker comment.

### Tracker event checks

`tools/tracker_event_checks.py` is the single dispatcher for one GitHub tracker
event. It selects the check set formerly expressed by per-step workflow
conditions, runs each selected command, and writes one step-summary section per
check. Each heading names `CLEAN`, `FINDING`, or `DID NOT SCAN` from the
command's exit status, and the section carries both standard output and standard
error. The PHI shape layer remains advisory because a runner has no PHI corpus;
every other selected check refuses on a nonzero exit. Both the ordinary
`changed-record` job and the merge-receipt pre-publication path use this seam.
The complete boundary belongs to `tracker_event_checks.NOT_REACHED`; this
section points to that object and copies none of its rows.

Covered by `tools/test_tracker_event_checks.py`, which drives comment, issue,
pull-request, and title/body edit event shapes through the public command seam
and selection function.

### Tracker publication correspondence

`tools/tracker_publication_correspondence.py` describes which publication host
each writer reaches in `tracker_publication_correspondence.WRITER_REACH` and
the rule posture at each host in
`tracker_publication_correspondence.POSTURE_ROWS`. Neither host imports the
object; `tools/test_tracker_publication_correspondence.py` drives both public
boundaries and checks the description against behavior. The complete boundary
belongs to `tracker_publication_correspondence.DECLARED_LIMITS`; this section
copies none of its rows or either correspondence table's rows.

### Tracker freshness

`tools/tracker_freshness.py` fetches `origin/main` without trusting a cached
remote-tracking reference, then asks whether the current `HEAD` contains the
fetched commit. The complete workflow contract remains in
`docs/agents/issue-tracker.md`. The complete coverage boundary belongs to
`tracker_freshness.NOT_REACHED`; this section points to the object and copies
none of its rows.

**Exit status distinguishes not having checked from having checked and found
nothing wrong**, on the convention every graded command here states — 0
`FRESH`, **1 `STALE`**, 2 `DID NOT CHECK`. A stale base is the gate having run
and found the one thing it exists to find, so it is a finding and not a failure
to look. [#744](https://github.com/mshamblin5150-code/clinical-skills/issues/744)
ruled the earlier collapse of both non-zero limbs into 2 a defect: a caller
following the house rule would read a genuinely stale base as *the check could
not run, proceed with a banner*, which is what
[#320](https://github.com/mshamblin5150-code/clinical-skills/issues/320) built
this gate to prevent, reached through the status rather than through the fetch.

**Every route to 2 checked nothing, and splitting the statuses is what made
that load-bearing.** A failed fetch is the documented route; an unrunnable
`git`, a `rev-parse` that fails after a successful fetch, and a `merge-base
--is-ancestor` that neither confirms nor denies ancestry all reach it too.
Before #744 those three escaped as an uncaught traceback and exited **1** —
harmless while 1 was unused, and indistinguishable from `STALE` the moment it
was not. Repairing only the `STALE` limb would have made the module worse,
which is why the two edits are one change.

A clean run neither rebases the branch nor reruns evidence gathered before the
check. It establishes the base relationship only at the moment it runs, which
is why the tracker sweep invokes it again immediately before publishing.

Covered by `tools/test_tracker_freshness.py`, which uses throwaway Git
repositories to exercise fresh, stale, and failed-fetch states without reading
the live tracker.

### Tracker readback

`tools/tracker_readback.py` is the offline half of the publication-time record
readback. It extracts one citation set from the title and body together, adds
the record being published to when that record already exists, and formats
already-fetched GitHub records as current state, labels, update time, and body
length. It never fetches, returns body text, asserts drift, or changes the
publish decision. The publish hook owns the single batched GraphQL request,
passes its result into this module, and separately reads the target issue's
current body text for Filed-from preservation without reporting that text.

`tracker_scan.records_from_github` splits title and body so its finding names
the field to edit. A readback names records rather than editable fields, so
that reason does not transfer and the two fields form one citation set here.

A completed read reports unresolved numbers rather than dropping them. A
text-bearing create that supplies no number reports the unbounded aggregate
class explicitly. A text-free issue create stops at the fixed-position filing
gate; every other text-free publication does not run the readback and stays
silent. The complete boundary belongs to `tracker_readback.NOT_REACHED`; this
section points to the object and copies none of its rows.

Covered by `tools/test_tracker_readback.py`, which drives invented publication
text and fetched-record dictionaries through the parser and formatter without
opening a socket.

### Grilling guard

[`docs/agents/grilling.md`](docs/agents/grilling.md) is the one tracked format for a grilling
question. `python tools/install_grilling_guard.py` places that text in a marked block in the
user-level Codex `AGENTS.md`, preserves every other line, registers `tools/grilling_stop_hook.py`
beside existing Stop hooks by the owning checkout's absolute path, and replaces an existing Claude
memory file named `grill-one-question-at-a-time.md` with a pointer to the tracked source. Repeating
the command replaces its own block and hook registration instead of appending another copy.

Every Codex hook installer refreshes its registration where it stands through
`install_grilling_guard.register_in_place`, whose docstring owns why a hook's position matters to
Codex trust and the hand-edited shapes where positions still move. Each installer takes no
arguments: `--help` prints usage and any other argument exits 2, both before a user file is written.

The Stop hook grades only the interval between a load of a `grilling`, `grill-me`, or
`grill-with-docs` skill file and an assistant reply carrying the format's fixed closing line. It
retracts a bundled, incomplete, or out-of-block question after display, suppresses its own retry,
and reports a stale installed format block. The complete detection boundary belongs to
`grilling_stop_hook.DECLARED_LIMITS`; this section points at that object and copies none of its
rows.

### Approved run status guard

The shared walk treats a named run as touched when a subfolder cannot be listed
or a listed file cannot be checked for changes. The usual keyed `Run status:`
line is then required. Child links are not entered; this hook has no report
surface for their count, so its limits object names that boundary.

`tools/run_status_stop_hook.py` enforces one keyed terminal `Run status:` line per touched approved
run. Its `RUN_KINDS` table names each posting skill's durable approval record and terminal grader;
the approval record names the skill, so shared discussion directories and clinical run prefixes do
not identify it. The hook retracts missing, duplicate, unkeyed or early-complete lines, a reasonless
`stopped`, and a waiting status that tries to reopen the same stopped approval. The complete detection
boundary belongs to `run_status_stop_hook.DECLARED_LIMITS`; this section points at that object and
copies none of its rows.

ADR 0346 freezes each approved item at its first clean terminal grade in the run's
`frozen-grades.json`, keyed to that item's approval revision. A new revision grades fresh.
Completion counts a frozen item without rerunning its grader; one line names its freeze date
and reports a change to its own approved sources as a note. Shared context is not compared.
All terminal commands and posted-reading consumers use `tools/frozen_grade.py`.

After the build lands in the owning checkout, run `python tools/frozen_grade.py <runs-directory>`
for each account run location. It adopts items covered by retained `complete` results as graded
clean, and other recorded postings with both a retained reading and review as
`frozen at adoption, never graded clean`. The command names and counts both kinds and retains
its one-time adoption result; later command use also adopts eligible historical items lazily.
The complete boundary belongs to `frozen_grade.DECLARED_LIMITS`.

`reference/completion-check-starts.tsv` is the single start-date and comparison-moment table.
`tools/completion_checks.py` applies it before status is computed and reports later checks as
`not graded`. Its `DECLARED_LIMITS` owns the source derivation boundary; the suite refuses a
derived check missing from the table. Existing extraction, confirmation and ledger moments stay
in force. New checks use the item's approval time.

Claude Code registers the hook in `.claude/settings.json`. After this change is present in the
owning checkout, `python tools/install_run_status_guard.py` installs the same hook beside existing
user-level Codex Stop hooks by absolute owning-checkout path. Repeating the command replaces only
its own registration, in place, and the command refuses arguments as *Grilling guard* describes.

### Unreadable hook payloads

The command guards and end-of-turn checks read harness payloads through
`hook_payload.read_payload` under ADR 0392. Each guard declares its raw trigger
and unreadable posture in its own limits object; the shared reader's boundary
belongs to `hook_payload.DECLARED_LIMITS`. A guard added later joins through that
reader. `tools/test_hook_payload.py` drives the installed command entry points
with planted unreadable payloads. Host display of the emitted warning fields
requires a live harness observation; command output alone does not establish it.

### Browser tab hook

The browser-tab `PreToolUse` hook is registered without an `if` condition in
`.claude/settings.json` for both shared browser tool families and implemented
by `tools/browser_tab_hook.py`. It refuses a direct page action, or any inner
page action in `browser_batch`, when that action names no tab, and gives the
owner-preserving remedy. Page actions are derived from the reviewed tool-schema
slice by the presence of its singular tab-id property, excluding tools marked
with the management role in that same family schema. The complete
boundary belongs to `browser_tab_hook.DECLARED_LIMITS`; this section points at
that object and copies none of its rows.

### Tracker publish hook

ADR 0436 adds an independent closing-hazard refusal for PR create/edit titles and
bodies, through `gh pr` or REST. The `gh pr merge` route reads `-t`/`--subject`,
`-b`/`--body`, and `-F`/`--body-file`; REST merge reads `commit_title` and
`commit_message`. Only the closing-hazard rule runs on merge, with no tracker
readback. Unreproducible merge text refuses under ADR 0096.

On `gh pr create` and `gh pr edit`, a whole-ticket binding naming a `grilling`
ticket is refused as a premature close, using the existing batched readback.
Use `Part of #N` on its own line after checking whether another session holds
`in flight`; if the grill is over, remove `grilling` first. The rule's boundary
belongs to `tracker_publish_hook.NOT_REACHED`.

The AAR quotation check uses the shared walk and denies publication if a run
subfolder cannot be listed or a compared file cannot be read. Its report gives
unread subfolder and file counts, never names, and says to restore read access
and retry. `links not entered` prints on the same report; links do not deny.

The pre-publication `PreToolUse` hook is registered in
`.claude/settings.json` and implemented by
`tools/tracker_publish_stub.py` and `tools/tracker_publish_hook.py`. The stub
decodes each Bash payload and returns an empty response only when its command
text contains no `gh` substring; an undecodable payload fails closed into the
full hook. The full hook uses `command_reader.extract` to read publishable title and body
fields from one `gh` command and reads current cited-record metadata in one request. Both
fields receive PHI shape, coordinate accompaniment, and branch-path grading; a
title receives only the two title-scoped integrity rows, while a body receives
every integrity row, measurement grading, and the applicable Filed-from rule.
For an issue body edit, Filed-from compares the proposal with the current body text from readback;
when that read fails it reports the rule `NOT GRADED` and does not refuse on it.
`command_reader.PUBLISH_ROUTES` owns command classification; the stub is only a cost guard.
`fetch_readback` passes the batched GraphQL stdout through
`github_graphql.read_response` and declares `NOT_FOUND` only at each requested
`issueOrPullRequest` alias; every other complaint becomes that context-blind
read failure.

`command_reader.COMMAND_TOOLS` is the shared roster of command-bearing
tools and the shell each carries. `Bash` and `Monitor` carry the modeled bash
grammar and use the precise reader; `PowerShell` is unmodeled. One anchor-free
loose classifier finds a literal `gh` route with a publication flag, including
a literal argv list. On the modeled path, a loose publication the precise
single-call reader did not reach is refused as an **unreproduced publication**;
on an unmodeled path every loose publication is refused unread. A false refusal
costs a retype through one top-level Bash `gh`, while a missed publication
cannot be withdrawn. The precise reader's route and method judgment wins for
the call it reaches, so read-only `gh api` calls and flag-free edits remain
untouched. No registration carries an `if` condition; Bash
alone invokes the stub, while PowerShell and Monitor invoke the full hook.

`tools/command_tool_roster.py --session-end` is a separate `SessionEnd` hook.
It reads every command-bearing tool name in the supplied transcript, including
subagent transcripts, and compares that population with `COMMAND_TOOLS`. A
complete read exits 0 and writes the independently counted command-field
denominator, readable member count, and unread remainder to hook debug output.
An unreadable transcript, partial extraction, or unregistered command tool
exits 2 and writes the same coverage plus its finding to stderr; `SessionEnd`
displays that finding but cannot block termination or prevent a publication
that already occurred. This is a completeness report, not a roster-enforcement
gate. Its complete boundary is `command_tool_roster.DECLARED_LIMITS`; this
section points to that object and copies none of its rows.

One row advises and never denies on a **retired citation**: a paragraph stating
the correct-in-place rule beside `#436`, which rules nothing about corrections.
[ADR 0191](docs/adr/0191-a-carried-claim-is-corrected-where-it-stands-and-436-never-ruled-it.md)
ruled it reported rather than refused, because a record discussing the defect
quotes the pairing on purpose and tracker prose has no mention-versus-use
exemption. The unit is the paragraph rather than a character window, measured
rather than chosen. How narrow the row is belongs to
`tracker_publish_hook.NOT_REACHED`; this section copies none of it.

The hook protocol returns exit 0 with an allow-or-deny decision in its JSON
response. Its manual `--command-file <path>` mode reads an exact Bash
publication command and runs the same extraction, tracker readback, policy
analysis, missing-body check, and AAR quotation gate as the hook. It prints
report lines without the command text and returns 0 when no refusing finding
exists, 1 when one does, and 2 when the command file or publication is not
scanned. The manual mode never writes the hook marker. PHI findings remain
advisory; the branch-scope posture follows
[ADR 0083](docs/adr/0083-the-pre-publish-hook-grades-the-record-rather-than-the-body-and-the-branch-scope-rule-refuses-per-trigger.md).
A clean response establishes only the verdicts reported for that run. The
complete boundary belongs to `tracker_publish_hook.NOT_REACHED` and
`command_reader.NOT_REACHED`; this section points to those objects and copies none of its rows.

The hook writes one counts-free, date-only record per checkout under
`scratch/runs/tracker-publish-hook/`, with the filename derived from the resolved
checkout path. The stub writes before its `gh` filter and the full hook writes
before parsing its payload, so a read-only command, an unmodeled-shell refusal,
or an analysis failure still records that the registered entry point ran. A
failed record write never changes the hook response, and manual `--command-file`
pre-grading writes no record. The bare `python tools/phi_scan.py` commit path
states the exact age of this checkout's schema-versioned record, distinguishes
never from an invalid record, names no threshold, and never refuses. The retired
shared `scratch/runs/tracker-publish-hook.json` file is neither read nor changed.
[ADR 0246](docs/adr/0246-the-publish-marker-records-a-hook-run-per-checkout.md)
records the mechanism and its limits.

Covered by `tools/test_tracker_publish_marker.py`,
`tools/test_tracker_publish_hook.py`, and `tools/test_tracker_publish_stub.py`,
which drive distinct checkout identities, synthetic command strings, and hook
payloads through the marker, cost guard, extractor, grader, and JSON protocol
with temporary files. They perform no publication.

### Tracker publish marker

`tracker_publish_marker.py` is the dependency-light shared seam between the
cheap Bash stub, the full pre-publication hook, and the commit-path notice. It
derives the resolved checkout root from its own module location, normalizes and
hashes that identity into a filename, and stores the schema-versioned date-only
record in the owning checkout's accounted `scratch/runs/` tree. This separation
lets the stub record its invocation without importing `phi_scan` and lets the
notice locate exactly the same checkout record. Marker I/O remains best-effort
at both registered entry points; it never changes a publication decision.

### Tracker Filed-from line

`tools/tracker_filed_from.py` owns the fixed-position Filed-from parser and the
single UTC cutoff in `FILED_FROM_CUTOFF`. The publish hook uses its issue-create
and issue-edit policy before publication. Its `--github-event` mode reports the
same loss after an issue open or body edit, and its `--harvest` mode lists open
post-cutoff issues missing the line. A harvest that reaches its supplied cap is
not complete and exits 2.

The event and harvest commands read caller-supplied JSON and open no socket.
Exit 0 means a complete clean grade, 1 means findings, and 2 means the requested
grade was not completed. Reports name rules and record URLs but never print a
body. The harvest reports its records read, eligible post-cutoff issue count,
and unread remainder on every run. The complete boundary belongs to
`tracker_filed_from.NOT_REACHED`; this section points to the object and copies
none of its rows.

Covered by `tools/test_tracker_filed_from.py`, which drives synthetic event and
harvest JSON through the public functions and command boundary.

### Tracker bodies

The tracker scan reads the tracker's PHI shapes. This one reads **whether publication text landed intact**: bodies receive the full row set, while titles receive only the raw C0 and flanked-carriage-return rows. It covers [#130](https://github.com/mshamblin5150-code/clinical-skills/issues/130)'s lost bodies, [#155](https://github.com/mshamblin5150-code/clinical-skills/issues/155)'s two encoding mechanisms, and [#723](https://github.com/mshamblin5150-code/clinical-skills/issues/723)'s raw C0 control-character row. **How many there are is what the command prints**, and is deliberately stated nowhere in prose: nothing committed re-derives it, the harvest it is counted from is gitignored, and the next one to arrive moves it. That the #130 count *was* eight on 2026-08-19 is stated once below, because the finding beside it needs the denominator.

```bash
: "${TICKET_NUMBER:?set TICKET_NUMBER to the current ticket number}"
H=$(python tools/scratch_work.py ticket "$TICKET_NUMBER")
mkdir -p "$H"
gh api graphql -f owner=OWNER -f name=REPO \
  -f query='query($owner:String!,$name:String!){repository(owner:$owner,name:$name){issues{totalCount} pullRequests{totalCount}}}' \
  > "$H/tracker-issues-population.json"
gh api --include "repos/OWNER/REPO/issues/comments?per_page=1&page=1" > "$H/tracker-comments-population.http"
gh api --include "repos/OWNER/REPO/pulls/comments?per_page=1&page=1" > "$H/tracker-reviews-population.http"
python tools/tracker_population.py \
  "$H/tracker-issues-population.json" "$H/tracker-comments-population.http" \
  "$H/tracker-reviews-population.http" --write "$H/tracker-population.json"
gh api --paginate "repos/OWNER/REPO/issues?state=all&per_page=100" > "$H/tracker-issues.json"
gh api --paginate "repos/OWNER/REPO/issues/comments?per_page=100" > "$H/tracker-comments.json"
gh api --paginate "repos/OWNER/REPO/pulls/comments?per_page=100" > "$H/tracker-reviews.json"
python tools/tracker_bodies.py \
  "$H/tracker-issues.json" "$H/tracker-comments.json" "$H/tracker-reviews.json" \
  --population "$H/tracker-population.json"
```

**It opens no socket and writes into `scratch/`**, both on `tracker_scan.py`'s terms and for its reasons: the fetch is a documented `gh` command whose output is a file, and that file is the tracker's entire text.

**The ticket's decision 2 was answered in prose four days before it was asked, and the bodies kept being lost.** `docs/agents/issue-tracker.md` has carried `--body-file -` and the read-back since 2026-08-11; #130 was filed on the 15th, and comment 17 records four *more* bodies destroyed on 2026-08-19 through a second door — `gh api -f body=@-`, where `-f` takes a literal and only `-F` resolves `@`, so `gh` writes the two characters and exits 0. That is [#214](https://github.com/mshamblin5150-code/clinical-skills/issues/214)'s *what a written instruction cannot do is fail*, arriving at the tracker. **Decision 3 — is a body ever legitimately empty — was ruled by the clinician on 2026-08-19: it is not**, so an empty body is a row rather than a counted-and-passed line.

**The three #130 rows are one question asked three ways: did text land.** The literal `@-`; an empty, whitespace-only, absent or JSON-null body; and a body that is one bare `@token`, which is what `--body @notes.md` writes. **The third row has zero instances across the tracker** and is grounded in the trap `issue-tracker.md` documents beside `@-` rather than in a measurement — which is exactly why it is the narrowest of the three and fires only when the *whole* body is one token, leaving `@someone please look` alone. **#155 adds the fourth row:** UTF-8 decoded through cp1252 or a literal `\uXXXX` escape left undecoded. It counts affected records rather than raw sequences, so the two mechanisms share one comparable unit. **#723 adds the fifth row:** a C0 control other than tab, line feed, or carriage return. That row reads the raw, unstripped body and keeps code spans because a raw control character cannot be a mention. A created or changed title is its own event record and receives this C0 row plus #777's flanked-carriage-return row; all other integrity rows remain body-only.

**Reading the `issues` REST payload rather than `gh issue list` is the ticket's own finding, and it is the reusable part.** That command **excludes pull requests**. Two of the eight the command found on 2026-08-19 are pull requests — #98 and #71 — so **every sweep that ran #130's own reproduce command re-derived *six, not eight*, and concluded the ticket's title was stale.** How many sweeps is deliberately not stated — a draft of this sentence said *thirteen comments say so* and no reading of that ticket re-derives it, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the paragraph naming #143's own instrument. **The count half of the title was right and the *three are still open* half was genuinely stale**, which is why every sweep reading the title as wholly stale had a reason to; the instrument could not see two of its members and had no way to report that it could not. This repo's recurring shape once more — a search that could not have worked, answering like a settled negative — arriving on the tracker rather than on a file, and surviving longer than any other instance of it here because each re-derivation *agreed with the last*.

**`tracker_scan.records_from_github` cannot be reused, and a test asserts why rather than the docstring claiming it.** That parser drops a body that is empty or whitespace — correct for a PHI scan, since there is no text to find — and that is precisely the record this module exists to report. So the duplication stays justified rather than merely inherited, and if the sibling ever starts keeping those records the test says so.

**No `--show`, and the report is safe to paste.** A finding prints the row's own name and the record's URL and never the body. The encoding row reads prose but reports none of it; a shape inside inline or fenced code is a mention and does not fire on that row. The control-character row deliberately reads those same code spans. The no-body property is **pinned by driving a marker through every aperture rather than argued**, and `format_report` is asserted to take no parameter that could widen it. **The first version of that assertion was a substring search for `--show` over the module and failed on the docstring paragraph explaining why there is no `--show`** — `spelling_scan.py`'s mention-versus-use problem arriving on a test instead of on prose, which is the third time describing a rule has broken the thing checking it here.

**Each branch of `grade` names its own row rather than assigning one to a variable**, which looks like repetition and is what makes the row set checkable: the completeness walk in the test reads `Finding(...)`'s first argument by AST, and a local variable is opaque to it. The first version assigned, so the walk went green on a set containing nothing but `None` — a check that could not see the thing it was named for, caught before it merged and mutation-tested in both the positional and the keyword spelling.

**What it cannot reach belongs to `tracker_bodies.NOT_REACHED`.** This section points at that object and copies no row or dated tracker figure. **A clean scan is not a body worth reading**, `docs/agents/issue-tracker.md` says so beside the command, and a test asserts that sentence is still there.

**Exit status distinguishes not having scanned from having found nothing** — 0 clean, 1 for a failed body, **2 for every way of not having scanned**: no argument, an incomplete GitHub-event pair, a harvest or event file absent or unreadable, a payload that is neither a JSON list nor a JSON object, and **no record in any file read**. That last limb is `differential_scan.py`'s reasoning: an empty payload would otherwise report zero failures and read exactly like a tracker that has none. **One unreadable file among several is 2 and not a partial scan**, on the same grounds.

**It is also the read-back, and that is one accepted shape rather than a second mode.** It takes a single JSON object as well as a list, so `gh issue view <n> --json number,body,url` piped in grades one record — which catches what `--jq '.body | length'` does not, since a lost body has a length of 2 and reads as a number rather than as a failure. Its separate `--github-event <path> --event-name <name>` mode reads the body on body-bearing events, both title and body on `opened`, and only the fields named in an `edited` event's `changes` object.

**The publication-host relationship is described, not restated here.** Writer reach belongs to `tracker_publication_correspondence.WRITER_REACH`, and surface-, trigger-, rule-, and condition-qualified posture belongs to `tracker_publication_correspondence.POSTURE_ROWS`. The hook's publisher boundary remains in `tracker_publish_hook.NOT_REACHED`.

Covered by `tools/test_tracker_bodies.py`, which builds synthetic harvests and GitHub events in that file and a temp directory. **The real tracker is deliberately not a fixture**, on `test_tracker_scan.py`'s position: it is fetched over the network and changes every time anybody comments, so a test keyed on it would be measuring the day it ran. **No count of issues, pull requests or lost bodies is asserted anywhere in it**, on the same grounds as the paragraph above. One class reads `docs/agents/issue-tracker.md` and asserts the rules it checks are still written there, on `test_spelling_scan.py`'s reasoning.

### Tracker coordinate accompaniment

`tools/tracker_coordinates.py` requires every tracker line coordinate to carry
an anchor in its paragraph or in the quoted block immediately beneath it. The
pre-publication hook refuses an unanchored coordinate and names the repair;
the tracker workflow reports the same changed record after publication. With
no arguments, the command grades tracked ADRs forward from its declared cutoff
using each committed record's own last-touching commit. An indexed ADR with no
commit is eligible and graded in the same walk. Exit 0 is clean, 1 is a
finding, and 2 means the requested population was not scanned completely.

The complete boundary belongs to `tracker_coordinates.DECLARED_LIMITS`; this
section copies none of its rows.

### Tracker measurements

`tools/tracker_measurements.py` owns the exact, record-level `**Measured at:**
<full commit SHA>` declaration and its forward cutoff. The publication hook
refuses a stale or malformed declaration through both tracker-writing routes;
the tracker workflow reports the same changed body after publication. Titles
are outside the declaration surface at both hosts. The
pre-commit hook runs `python tools/tracker_measurements.py --staged-adrs` and
refuses a staged ADR whose declaration names neither that checkout's pre-commit
`HEAD` nor its first parent (ADR 0425). The annotation-only exemption tries both
bases at commit time too. `tools/hooks/post-commit` runs the advisory
`python tools/tracker_measurements.py --commit HEAD` report over only the ADRs
the new commit touched, against its first parent; it never refuses the commit.
With no arguments, the command audits committed ADRs at or after its cutoff
against each record's last-touch parent so CI can reproduce the publication
decision. ADR 0334 permits supersession-only maintenance that preserves the
historical declaration and findings, proved against the actual prior Git bytes
at both ADR seams; tracker publications keep their existing grade. Exit 0 is clean, 1 is a finding, and 2 means the requested population
was not scanned completely.

The complete boundary belongs to `tracker_measurements.DECLARED_LIMITS`; this
section copies none of its rows.

### Skills mirror

`.claude/skills/` is how Claude Code loads these skills natively. Each named skill and the shared
instruction directory are **junctioned to the matching directory under `skills/`** so the mirror
cannot hold a different answer than the tracked tree does. It is gitignored, so Git cannot inspect
the mirror itself.

```bash
python tools/skills_mirror.py            # report; exits 1 if unlinked, 2 if no skills were found
python tools/skills_mirror.py --repair   # relink everything
```

**Read the mirror and you may be reading a retired rule.** A junction that has become a copy looks exactly like a working install — same names, same files, same frontmatter — and it answers with whatever the skill said the day the copy was made. `.claude/skills/clinical-note/SKILL.md` in one worktree still carried *a known hypertensive seen for a productive cough gets a hypertensive pressure and a raised respiratory rate* after #23 removed it, and had no drift row 14. An agent that opened it instead of `skills/clinical-note/SKILL.md` would have followed the rule the ticket existed to delete.

**Worktree sessions have two configuration sources.** Desktop sessions read hooks and skills
from the main checkout; bridged sessions run their worktree's hooks and can fall back to the main
checkout's skills when their own mirror is absent at startup. The desktop app's measured copy
kept real folders and left an empty folder for a junction. `post-checkout` recognizes the null previous object id Git supplies for a new
worktree and runs `skills_mirror.py --repair --quiet` there. Ordinary branch switches do nothing.
The pre-commit hook still runs the advisory report; neither hook changes a successful Git
operation's exit status.

Claude Code also invokes `skills_mirror.py --session-start` from the tracked
`.claude/settings.json`. The payload's `agent_id` keeps every subagent read-only; the main session
records the full pre-repair report under `.claude/skills-mirror-reports/`, repairs the mirror, and
returns its result through `hookSpecificOutput.additionalContext`. A clean run contributes one
population-derived line. A broken run contributes the full report plus its relink and drain lines.
Mirror-only files are moved, never deleted, to
`.claude/skills-orphaned/<name>/<UTC stamp>/` before the entry is relinked. Both locations are
per-checkout and gitignored. The settings test proves registration only; silence still means the
hook did not fire rather than that another check established the mirror was clean. [#820](https://github.com/mshamblin5150-code/clinical-skills/issues/820).

For a linked worktree named by the payload's `cwd`, both session kinds also contribute the
**Worktree skills** line defined in `skills_mirror.py`. It reports the guarded main-checkout
refresh and the worktree-to-served-file comparison, with a redirection warning on differences.
The main checkout retains that same line and the session worktree path in its mirror report.
The existing mirror repair continues to act on the checkout running the script.
The live-text probe is recorded in [the build measurement](docs/agents/worktree-skill-live-text-probe.md).

The same session-start context reports **Base distance** in both directions against the cached
`origin/main`. Its population is the raw commit distance; its finding is the subset touching
`skills/`, `reference/`, `AGENTS.md`, or a non-test `tools/*.py` path those instructions name. That
tool subset is derived on every reading from the files Git lists under `skills/`, tracked or new
but not ignored. A file that is not clean UTF-8 is read with replacement; its ASCII tool citations
still contribute. The line names files read with replacement and files that could not be opened
when either count is nonzero, alongside the distances and when the cached ref last moved. It never
fetches, never prints a clean verdict, and never changes the advisory exit status.
The mirror's retained pre-repair record remains about the mirror; the base line is context only.
[#979](https://github.com/mshamblin5150-code/clinical-skills/issues/979).

The command's complete boundary belongs to `skills_mirror.NOT_REACHED`; this section points at that
object and copies none of its rows.

**`copy-stale` says which kind of stale, and that is [#198](https://github.com/mshamblin5150-code/clinical-skills/issues/198) — ruled by the clinician on 2026-08-19.** The comparison is byte-exact, so a mirror copy made before anything rewrote a skill file with `\n` reads `copy-stale` on carriage returns and nothing else. **That is the one word this repo cites as evidence a retired rule has already been followed** — [#93](https://github.com/mshamblin5150-code/clinical-skills/issues/93)'s first comment reasons from an instance in a worktree that is gone, so it can no longer be told apart from three carriage returns, which is the cost rather than the false alarm. **Normalizing the comparison was option 1 and was declined**: a copy that differs on disk is still a copy, and a byte check is the thing that cannot be argued with. So the check is untouched and the report names the reason — `content` or `line endings only` — with **both counts on every run**, whether or not each fired, on `checks_ledger.py`'s precedent.

```
  WARN clinical-note          copy-stale (1 file(s) differ: 0 content, 1 line endings only)
         differs (line endings only): HP.md
  WARN setup-clinical-skills  copy-stale (1 file(s) differ: 1 content, 0 line endings only)
         differs (content): SKILL.md
```

**Both rows were printed by the command against this tree, and both were induced** — which is the honest form and is not what a first draft of this paragraph said. 2026-08-19, in a worktree holding copies of all five skills: one mirror copy was rewritten with `\n` and one had a line appended, and no real drift of either kind was standing here to be found. So the block demonstrates the classifier and is **not** a field instance — neither a second [#223](https://github.com/mshamblin5150-code/clinical-skills/issues/223) and not the ticket's own table either. **The first draft claimed it re-derived that table exactly and had the LF side on the wrong tree**: the ticket's `skills/` copy is the LF one, and here it was the mirror. The direction is immaterial because the comparison is symmetric, which is exactly why the claim was easy to make and worth withdrawing rather than patching. The byte figures are the ticket's and are deliberately **not** restated here, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: they were measured in a worktree, nothing committed re-derives them, and a first draft copied all three.

**Option 3 stays ruled out by the ticket's measurement** and nothing here tries to fix the cause: git normalizes on the way *in*, so a working copy written with `\n` is permanent and says nothing about drift.

**The rows were the easy half; the sentence under them is [#198](https://github.com/mshamblin5150-code/clinical-skills/issues/198)'s actual harm.** *An agent reading the mirror may follow a retired rule* is the line a skimming reader reads, it prints under every finding, and it is the claim a CRLF-only difference cannot support — so a report whose differences are **all** line endings now says so beside it, and **one content difference anywhere withdraws that**, because the sentence is about the whole report rather than a row. Naming the reason per file and leaving the conclusion un-narrowed would have fixed the evidence and left the skim intact, which is what the ticket says trains the reader. Found by the spec axis of `/code-review`, not by the first draft.

**The reason under-claims rather than over-claims, deliberately, and `skills_mirror._normalized` is the only authoritative statement of the rule** — this sentence describes that line rather than restating it, on [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s terms. A file the copy does not hold at all reads as `content`, because it is not carriage returns, which is the whole question the split answers. **The partition is two-way so the two counts sum to the total** — a third reason would make the summary line stop adding up, which is the one thing a reader checks it against.

It reports paths and status words, never file contents, so its output is safe to paste. `--verbose` names the differing files and still prints none of them; the reason beside one is a fixed string held in the module and never anything read out of the file. Covered by `tools/test_skills_mirror.py`, which builds throwaway checkouts in a temp directory and never inspects or repairs the real one. **The one thing it reads from the tree is this section**, because the reason words are stated in the module docstring *and* here, and [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s lesson is that a prose edit to either copy fails nothing — so a test derives both words from the module and asserts this section names them.

### Spelling scan

Folder mode uses the shared walk and always prints `links not entered` and an
unread count. A subfolder it cannot list or a source file it cannot open exits 2;
spelling findings still print. Links are not entered. Other modes keep their
existing populations and statuses.

Standing rule 4 — American English, always — with a command in front of it. The table lives in [clinical-note](skills/clinical-note/SKILL.md) under *Conventions*; `tools/spelling_scan.py` is that table made runnable, and `tools/test_spelling_scan.py` parses the skill's copy and asserts the two agree, so the scanner cannot start holding a different answer than the file a reader opens.

```bash
python tools/spelling_scan.py --all      # tracked .md/.py contents and filenames
python tools/spelling_scan.py --record   # the preserved run record, form by form
```

**A form inside backticks is a mention; a form in running prose is a use.** That is the whole exemption mechanism, and it is deliberately not `phi_scan`'s: the unit is the span rather than the file, so **nothing can exempt itself by explaining the rule** — which two files once did to `phi_scan` merely by documenting its pragma near the top.

**One directory is exempt by path**: `fixtures/filled-anchor/notes/case-*.md`, which is day-b run 1 byte for byte **apart from two site names, redacted** — [the set's README](fixtures/filled-anchor/notes/README.md) states that edit once, with the count, and it is the whole of it. Its British spellings are the evidence for [#73](https://github.com/mshamblin5150-code/clinical-skills/issues/73) and are counted rather than refused — **the number is `--record`'s to state and deliberately not restated here**, because it moved twice on 2026-08-18 while the record stayed byte-identical — `--record` is what the set's README cites instead of restating, and the totals are pinned by a test so a tidy fails rather than quietly voiding the argument. The set's own README is **not** exempt: it is prose about the record, so it takes the mention rule like any prose.

**Advisory in both spelling hooks**, alongside `skills_mirror.py` and on the same reasoning: `pre-commit` checks staged source and filenames, and `commit-msg` checks the message Git is about to record. A spelling is not worth refusing a commit over, so both warn and return success.

**The spelling scanner is advisory and cannot refuse a commit.** The current inventory of checks
that can refuse, with their provenance and staging conditions, lives in `tools/hooks/pre-commit`.
This sentence and two others once said *"standing rule 1 remains the only thing that refuses a
commit here"* for one merge after that stopped being true, which is
[#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s shape applied to a rule
rather than a figure: the branch that changed the hook posture did not sweep the prose that
described it.

It prints a path, a line number for content and its own table's entry — **never the text it matched** — so its output is safe to paste, and there is no `--show`. Since [#104](https://github.com/mshamblin5150-code/clinical-skills/issues/104), it reads Markdown and Python contents plus filenames, and the local `commit-msg` hook reads the commit message. Ticket and PR text remain the clinician's explicit manual surface. Python mentions use a counted `# spelling-scan: mentions N` immediately above the exact AST statement; a stale count fails rather than widening the exemption. The other limit remains: it holds the table rather than the language, so a clean scan means no *listed* form was used.

**Both of those limits are on the page now, and the second one is [#278](https://github.com/mshamblin5150-code/clinical-skills/issues/278).** [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258) put the walked **population** beside every clean line — which files were read. That is one axis of what a clean result covers, and this scanner is weakest on the other: it holds a table, so the honest form of a clean run is *no form on the table appears in the walked set*, and what it reads as is *American English*. `vocabulary_covered` states it, on its own row, in every mode — **and in `--record`, where the instance is recorded rather than hypothetical**: that view's tally moved three times in one session while the twelve notes did not move at all, and only the skill's prose said why. **Both renderers call the one object and an AST walk asserts they do**, which is `reference_scan.py` importing `docx_write.REFERENCE_HEADING` rather than restating it, for that reason — and the walk is the instrument because the obvious test is not: asserting the printed line *equals* the object catches a copy that has drifted and passes a copy that agrees today, so a typed literal lands green and goes stale on the next form added. Mutation-tested in that exact direction, and the first attempt at the mutation patched the wrong function because its anchor matched both. **The number is read off `_PATTERNS`**, the tuple `_matches` iterates, so the printed figure cannot disagree with what ran; a literal beside a table that grows is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) with a schedule, and **the count is deliberately not restated here** for the same reason the run record's is not. **It names its own composition rather than printing a bare total, and that was a review finding rather than the design**: the table a reader opens holds fewer rows than this set has patterns — the stem changes and the drug names are not rows of it — so a bare total is a figure the file a reader counts disagrees with, which is the two-files-two-answers failure the parity test exists to close. The parts are read off the same dicts, a test asserts they reconcile to the total, and a second asserts the table's share is the row count the skill publishes. **The first draft printed the total and called it what the table holds**, and both axes of `/code-review` found it independently.

**The finding is two forms in one commit, minutes apart, and the scanner reported one.** `licence` was on the table; `manoeuvres` was not, and was found only by going and looking by hand afterwards. **`manoeuvre` is on the table now** — that is the growth rule the table already runs on, which is **evidence and not families**: it was written in this repo, the way `neighbour` and `judgement` arrived. `foetal` and `oesophag-` stayed off, because nobody has written them here. The clinician settled that vocabulary question on 2026-08-19: six of the eight medical forms proposed for addition **were already on the table**, and every productive suffix rule priced — `-ise`, `-our`, `-re` — fires on a correct word, so a scanner that refuses `seizure` and `figure` is worse than one that says what it holds. **Declare the coverage rather than widen the instrument**, which is [#254](https://github.com/mshamblin5150-code/clinical-skills/issues/254)'s ruling arriving at a vocabulary instead of a walk.

**A second round landed on 2026-08-20, and it is the half of that ruling nobody had exercised: declaring the coverage does not stop the table growing on evidence.** Four forms went on — `counselling`, `millimetre`, `hypoxaemia` with `hypoxaemic`, `immobilisation` — every one of them written in this repo before it was listed, so this is the growth rule firing rather than the declined families arriving by a side door. **They came by three routes and the spread is the finding.** `counselling` was **live in tracked Markdown prose in a skill a consumer reads**, `skills/clinical-note/HP.md`'s own template — and unlike `licence`, whose instance this file records as costing a real finding because the staged scan had crashed and `--all` could not yet see the file, **neither net was broken here**. The staged scan ran, `--all` ran, the file was tracked, and the form was simply not on the table. That is the honest worst case for a scanner that holds a vocabulary, and there is no version of the declaration that closes it. Three were in the preserved run record, the way `neighbour` and `judgement` arrived. And **`millimetre`'s four instances were all in `.py`**, which this scanner did not read at the time — so a form went on the table on evidence the instrument holding it could not have produced, which is [#104](https://github.com/mshamblin5150-code/clinical-skills/issues/104)'s surface limb handing a row to this one's vocabulary limb. **Both limbs then landed in the same window and the claim is now historical**: #104's local surfaces reached `main` while #278's second round was in review, so `.py` is scanned today. That is worth keeping rather than deleting, because it is the only recorded case of one limb of a ticket supplying evidence the other limb could not see.

**Three of the four were already in the preserved record, so `--record`'s figures moved a third time.** The twelve notes did not move and cannot. **The tally is stated once, in `skills/clinical-note/SKILL.md` under *Conventions*, and deliberately not here** — that sentence tells a reader to re-derive it with `--record` rather than quote it, so a copy in this file would be the paragraph citing [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) doing what #143 is about. **How far it moved is not stated here either, and a first draft stated it in three files** — a comparative is a figure wearing a disguise, it decays exactly as an absolute one does, and nothing re-derives it. That home is bound by a test now rather than merely designated: `test_spelling_scan.py` parses the skill's sentence and fails when it disagrees with the scanner, which is the half of [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220) the first draft left off and a reviewer found by mutating the figure to one the record has never held. **What #278 is still open on is unchanged**: the *fold* against #104 is the clinician's, and widening the table settles nothing about it.

**What the ticket found next door was a false claim in the docstring it proposed rewriting**, and it is fixed here rather than left for the branch that claimed it: `tools/spelling_scan.py` asserted *standing rule 1 stays the only thing that refuses a commit in this repo* — **false since #83**, and the fourth surviving copy after `AGENTS.md` and `CLAUDE.md` corrected theirs. The argparse description carried it a second time in the same module. **That was re-derived against the tree rather than believed, and the re-derivation went stale inside the same day** — #278's comment credited `claude/adoring-bassi-dd7377`, which was on no remote and no ancestor of `main` when this branch measured it, and which merged as part of #293 while this branch was in review. So **both branches repaired the same bullet independently**, and git conflicted rather than merging quietly, which is the safe direction and is [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s *the merge is the unguarded moment* arriving a fifth time. The merge kept the other branch's account of the bullet, which is the fuller one — it names both refusers and records the pre-commit hook's third copy. **The argparse description is the half that did not collide**: no other branch touched it, so it carried the same false claim a second time in the same module and nothing but this change reaches it.

**Parity with the skill was one-directional and #278 is what exercised it.** The test asserted every row of the skill's table is covered by the scanner and never the reverse, so adding a form to `TABLE` left the whole suite green with the file a reader opens never mentioning it — the `.claude/skills/` mirror problem again, two files holding two answers. The reverse assertion is there now, and it was mutation-tested by dropping the row before it was believed. **`STEM_CHANGES` and `DRUGS` stay outside it deliberately**: the skill names those in prose rather than in the table, and the drug half already had its own reverse check.

### Closing keyword scan

ADR 0436 makes closing hazards refusing at both the pre-publication hook (PR
create/edit and supplied merge messages) and the local `commit-msg` hook. Any
nonzero closing-scan exit refuses a commit; spelling stays advisory. With no
Python, the hook prints `SKIPPED` and allows. The scanner owns its grammar and
messages; the hook and reader own their respective `NOT_REACHED` boundaries.

The separate **Premature close scan, pull request** CI step runs
`tracker_merge_receipt.py --check-premature-close` over the title, body, and
commit messages. It refuses whole-ticket bindings on `grilling` tickets and
turns red when labels cannot be read. The scanner remains offline; the new
command's boundary belongs to `tracker_merge_receipt.NOT_REACHED`.

GitHub treats its measured closing grammar as an instruction without reading prose intent. [#183](https://github.com/mshamblin5150-code/clinical-skills/issues/183) records the resulting accidental closes; [ADR 0073](docs/adr/0073-the-closing-scan-grades-the-measured-github-grammar-plus-a-declared-margin.md) records the live parser measurement and the deliberately wider margins. `tools/closing_keyword_scan.py` grades the artifact text before GitHub acts on it, and its full boundary is named in `closing_keyword_scan.DECLARED_LIMITS` rather than copied here:

```bash
python tools/closing_keyword_scan.py .git/COMMIT_EDITMSG
gh pr view <number> --json title,body,commits | python tools/closing_keyword_scan.py --github-json -
```

**The allowed closing form is deliberately narrow:** `Closes #N` owns its line and is used only when the whole ticket is done. A possessive qualifier after the number is still a finding because GitHub ignores the qualifier and settles the whole ticket. Receipt bindings also accept `Part of #N` and a partial `Implements` form whose declared noun vocabulary is `decision`, `decisions`, `option`, `options`, `lead`, and `leads`, followed by a number, range, or list. Every binding owns its line: terminal punctuation, matched Markdown emphasis, ordered or unordered list decoration, blockquote decoration, and a comma-separated list of further references are allowed; prose before or after the binding is not. `Binds no ticket: <reason>` owns its line in a pull request body or commit message. The advisory pre-merge receipt-plan check reports an empty plan or a declined reference-shaped line; clean means only that a plan was declared, not that it names the right ticket.

**Three surfaces, three times.** The local `commit-msg` hook grades the proposed commit message. A pull-request CI run grades the PR title, body, and every commit message returned by `gh pr view`, and an `edited` event reruns it when the PR text changes without a new commit. A push to `main` grades every commit in the pushed range, including a server-created merge message. That final check is detection after GitHub may already have acted; it is not presented as prevention.

**The enforcement posture follows when the result can still prevent the action.** The command returns 1 for a finding and the local hook refuses the commit on any nonzero scan exit (ADR 0436). Pull-request CI keeps that nonzero verdict visible; the push-to-`main` step uses `continue-on-error` because GitHub has already acted. Neither is a required status check under ADR 0002. Findings print the artifact field, line, keyword, and ticket number, never the surrounding text.

### The run record's one exception

The claim the section above rests on — `fixtures/filled-anchor/notes/` is day-b run 1 byte for byte — was written unqualified across a dozen committed files, and the exception was stated in exactly one of them. `tools/test_run_record_claim.py` is [#221](https://github.com/mshamblin5150-code/clinical-skills/issues/221) made runnable: **every block that makes the claim must also say two site names were redacted.** No command; it is a test only.

**The count and the command that re-derives it live in [the set's own README](fixtures/filled-anchor/notes/README.md) and deliberately nowhere else**, which is why every qualifier this added names the redaction and not a number. Restating a figure in a dozen new places while repairing a claim copied into a dozen would be [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside its own repair, which is what `7fa8041` did one merge earlier.

**How wide the surface was is stated in the module's own docstring and deliberately not here**, for a reason the first draft of this section demonstrated: it published *sixteen blocks in twelve files*, and **this section's own paragraphs are blocks about the set**, so the figure needed mental subtraction the moment it was written and moves again on the next qualifier added. That is [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180) inside the repair for #221 — caught by review, not by a check.

**The instrument is the finding here, and it is #221's own thesis landing on #221.** That ticket counted five files by grepping one spelling in one file type; a comment re-derived fifteen with `git grep -ln`. Both undercount, because a `git grep` for a phrase cannot see it **hard-wrapped across a line** — `tools/test_filled_vitals_census.py` opens with one — and cannot see it **split across two string literals**, which is how `spelling_scan.py` prints it to stdout, where no edit to a Markdown file reaches. So the comparison is against a whitespace-and-quote-normalized **block** rather than a line, and the real surface was wider than either count.

**A bare `run 1` was in the subject test and had to come out.** It matched `test_differential_scan.py`'s *"hedged-dx run 1's case 2 … it is a byte-for-byte run record"* — a **different** set, which commits no notes at all, so nothing was ever redacted from it and the claim there is true as written. What it cannot reach is written in the module docstring: a block naming neither `filled-anchor` nor `day-b` is invisible, two such blocks existed, and both were rewritten to name what they are about.

### A cited step has to exist

A skill's steps are numbered headings — `### 4. Draft the body` — and reference sheets, other skills and `tools/` docstrings cite them **by number**. Insert a step and every one of those citations is wrong, silently, and a reader following a cross-reference lands on a different step and gets a coherent, wrong answer. `EveryCitedStepResolvesToADeclaredStep` in `tools/test_skill_agreement.py` is [#233](https://github.com/mshamblin5150-code/clinical-skills/issues/233) made runnable. No command; it is a test only, on `test_run_record_claim.py`'s terms.

**Two renumberings in a week and only one was clean**, which is the argument for it. `setup-clinical-skills`'s silently redirected `reference/voice.md`'s citation. `practicum-case-study`'s on #214 moved seven citations across five files and all seven re-derive correct **because the author went looking with a `grep`** — nothing required that, and nothing would have failed if one had been missed.

<!-- unresolved-step-citations: 1 -->

**The resolver has three limbs and every one was forced by a real line.** A skill named immediately before the words wins; otherwise a bare `step N` carries the subject of the citation before it, **unless another skill was named in between**; otherwise it is the skill whose directory the file sits in. **Both simpler rules were tried against the tree first and both fail** — nearest-name-anywhere fails two correct lines in `setup-clinical-skills/SKILL.md`, and adjacency with no carry fails `clinical-note/GLOSSARY.md`'s *"on the same terms as the voice model in step 8"*. That is `differential_scan.py`'s first version exactly: a positional guess that failed in both directions, and here a false alarm on a correct citation would be worse than no check at all.

**A citation with no skill named beside it, in a file outside `skills/`, is unresolved and is never failed.** `anchor_scan.py` cited `icd10-cpt` step 4 six times with no skill beside the words — **as it stood before #238, so do not go looking for it** — and no rule could know which skill it meant; guessing was the alternative. The counts per limb are pinned as **floors well under the measurement** rather than as figures, because a figure here is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) and would fail on the next paragraph anybody writes.

<!-- unresolved-step-citations: 1 -->

**`tools/` is out of that gap now, and the fix was prose rather than a parser change** — [#238](https://github.com/mshamblin5150-code/clinical-skills/issues/238). Naming the skill once per paragraph moved every unresolved citation in the directory into the `beside` limb, with **not one line of the resolver touched**; that is what the ticket meant by cheap, and it is also why nothing held it. `test_every_citation_in_tools_resolves` holds it, because a reword that dropped a name would put those citations back beyond reach in silence. **The cost is named beside it rather than discovered later**: a `tools/` docstring writing *step 2 of the rebuild* — a step of something that is not a skill — now fails with no remedy but a reword, and the rule is a bet that the next `step N` written there will be a skill's, as all of today's are. **That example is itself an unresolved citation**, and backticks would not have helped it either, since the resolver has no mention-versus-use rule the way `spelling_scan.py` does. It is left standing rather than reworded around — the cheapest demonstration of what the `tools/` rule costs is a sentence that would fail it — and since #246 the paragraph holding it **declares** it, which is the marker below.

<!-- unresolved-step-citations: 1 -->

**The rule earned itself at the merge, which is the one place nothing else was watching.** While #238 was open, another branch made the same repair in `research_ledger.py` in passing — `e36b5f4`, titled *three step citations named no skill* — and wrote it as ``` ``practicum-case-study``'s ``SKILL.md`` step 3 ```. **That form does not resolve.** The `beside` limb reads a skill name with only its own punctuation between it and the words, and there is a space here, so all three came back `unresolved` exactly as before. Nothing on `main` could have said so, because `main` had no test for it; the branch's own suite was green and so was `main`'s. **It surfaced only when the two trees met** — [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s *the merge is the unguarded moment*, arriving for the third time, and the first time on a rule built after that lesson was written down. The repair a reader should copy is the path form, ``` ``skills/practicum-case-study/SKILL.md`` step 3 ```, because a link or a path ending in the skill's own name satisfies the limb and an apostrophe does not.

**The `fixtures/` prose is deliberately not repaired, and that is the ticket's own scoping.** Several of those sentences name a skill **as it stood at run time**, so rewording one to resolve risks making a historical statement read as a current one — a judgment rather than a mechanical fix. **The repo root is no longer left with it** — see below. **No count of what is left is stated here**, on the class docstring's own reasoning: #233's first draft published *38 unresolved* and it was stale before it merged, moved by two tickets with nothing to do with it.

**What it cannot reach is the sharper half, and it is permanent.** It catches a citation to a step that **does not exist** — not one to a step that still exists and now means something else. Insert a step at the top and only citations at or above the old maximum come back missing: on #214, the four citations to `practicum-case-study` step 9 would have fired and the `step 5`, `6` and `7` ones would have resolved silently to the wrong step. **A green run is not a walked citation.** That #214 case is what the class asserts — the check is pointed at a renumbering that has not happened, because asserting the tree is clean today proves only that the walk found nothing.

**`fixtures/` is excluded bar its own `README.md` and `assertions.md`, and the reason is that a record cannot be edited to fix a stale citation.** A note under `fixtures/filled-anchor/notes/` cites the skill **as it stood when the run happened** — that is what makes it evidence — so grading one would refuse a faithful record and the only repair available would be to falsify it. The default under `fixtures/` is to exclude, so a new kind of record lands outside the check rather than inside it.

**The repo root is gated too since [#246](https://github.com/mshamblin5150-code/clinical-skills/issues/246), and the two documents are ruled apart rather than together.** That ticket put `AGENTS.md` and `CLAUDE.md` in one row of one table; they are not one kind of document. `AGENTS.md` is short and it is a contract — it tells a consumer which skills need which tools, every citation in it is a genuine cross-reference, and it takes **no escape hatch at all**, so nobody can quietly buy their way out of the one file a consumer reads. `CLAUDE.md` is an order of magnitude longer and is where every checker in this repo gets described, so it is structurally where *every* rule's mention-versus-use problem lands — and this file already records three earlier arrivals — `spelling_scan` died on the paragraph documenting its own homoglyph map, `differential_scan`'s #153 broke on prose describing the row it grades, and two files exempted themselves from `phi_scan` merely by explaining its pragma near the top.

**The ticket priced the repair as #238's and it was that for nine of twelve.** Eight were renamed for two words each and one was **de-cited** — *"a reader following a cross-reference"* says everything the bare number said, and that is the cheaper repair wherever the number was never the point. The other three are all in this section and every one is a **quotation**: `clinical-note`'s `GLOSSARY.md` line, quoted as the evidence for the `carried` limb; the *rebuild* example the paragraph above calls a deliberate demonstration; and the apostrophe form #238 caught at the merge, quoted **because it does not resolve**. **Naming the three without quoting them is itself the point** — this paragraph would need a marker of its own if it pasted them back, which is how cheap the de-citing repair usually is. Naming a skill beside any of them falsifies the quotation, which is `differential_scan.py`'s #153 arriving on a document instead of a parser.

**No figure is stated for that asymmetry, and a draft of this section stated two.** One counted this file's own lines, which the very commit writing it changed — and restating the pair here would be the same defect a third time. The other quoted a match count with no pattern beside it, so the two reviews re-deriving it reasonably got a different number than each other. Both are [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the change whose subject is #143, which is the third time that has happened in this file. `TheTwoRootDocumentsAreNotOneKind` pins the asymmetry as a **floor** instead and holds the pattern in code, so *describes a checker* means one thing rather than whatever a reader's `grep` happens to spell.

**So those three are declared rather than repaired**, with the narrow marker #246 itself named as the honest remedy:

```
<!-- unresolved-step-citations: 1 -->
```

**It declares a count, and that is the difference between an opt-out and an off switch.** A fourth citation wandering into a declared paragraph fails exactly as it would anywhere else; a marker left behind by a rewrite fails too, because it reports a count nothing meets. It sits **on its own line**, comment punctuation aside, on `phi_scan.py`'s pragma reasoning — a marker mentioned mid-sentence is not a marker, which is why this paragraph does not declare itself. It covers the **next paragraph only**, on `spelling_scan.py`'s: the unit is the span, so no document can exempt itself. A marker glued to its paragraph is not read as one at all, and the paragraph stays graded — the safe direction. And `: 0` exempts nothing, so the smallest number is not the widest license.

**`EXEMPT_CEILING` caps the whole hatch just above what is declared today**, deliberately close, so an exemption past the ceiling has to be argued for in a diff rather than typed. Without a ceiling the marker is a wholesale opt-out and the gate is theater.

**#246 refused the other candidate and the reason is worth keeping.** `spelling_scan.py`'s mention-versus-use rule reads a form inside backticks as a mention — which does not transfer, because this repo writes a backticked citation meaning a real one all over the tree, so adopting it would silently stop grading the citations most likely to be precise. A declared marker grades them all and lets a person name the exceptions.

**What it cannot reach is the same sharper half `tools/` has**, and `docs/adr/` is outside it — one citation in a ratified record, left where #238 left it.

### What a walk of the index covers

A cited step has to exist, and the check that says so walks `git ls-files`. So does standing rule 1's `--all` mode, and standing rule 4's, and two more tests. **An untracked file is not in the index**, so every one of them reports a clean result about a tree it cannot fully see. `tools/test_ls_files_coverage.py` is [#254](https://github.com/mshamblin5150-code/clinical-skills/issues/254) made runnable. No command; it is a test only, on `test_run_record_claim.py`'s terms.

**A green run over a new module is a run that never opened it**, and the interval that is true for is exactly the interval a new tool is written in. `tools/checks_ledger.py` landed on [#240](https://github.com/mshamblin5150-code/clinical-skills/issues/240)'s branch breaking [#238](https://github.com/mshamblin5150-code/clinical-skills/issues/238)'s rule — the rule was on that branch's base, the suite ran green three times, and the failure appeared only after `git add`. A review agent found it. **This is not [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s merge shape**: there was no merge, one clone would have caught it, and what nothing catches is the author's own loop.

**Three answers were priced and the clinician ruled the third, 2026-08-19: change nothing about the window, and make the walks state what they cover.** The one that would have closed it — widening the walk to `--others --exclude-standard` — was declined rather than deferred, and **its cost is measured rather than left open**, because #254's own objection was that nobody had priced it. The figure is stated in the module and deliberately not restated here. CI catches this at push and the next local run catches it after the stage; what it cost was one review cycle.

**So the deliverable is the honest form**: a clean result from a walk of the index means **no *tracked* file fails**, and it never meant *no file fails*. Every walk's own function says so now, and this is what makes that a ruling rather than a comment — [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s lesson is that **a prose edit to a claim fails nothing**. *This sentence closed with "so a sixth walk cannot arrive quietly" until `/code-review` priced it against the code: the predicate reads one call and never leaves it, so a command built by indirection is invisible to it. The honest form is a floor on the shapes in the tree, and the module says so.*

**The ticket named three walks and the AST found five, which is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137) arriving on #254.** The two it missed are the ones that are not tests — `phi_scan.scan_all`, which had no docstring at all and which CI runs, and what is now `spelling_scan.tracked_files`. Its predecessor, `tracked_markdown`, carried the qualifier in its **name** and nowhere else. **That walk has the recorded instance rather than the hypothetical one**: `licence` landed in a skill file with neither net catching it, because the staged scan had crashed and `--all` cannot see a file until the commit that makes it tracked. **How many walks there are is the module's to say**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms.

**By AST and not by substring, and here that is load-bearing rather than fastidious.** A text search for the subcommand over `tools/` returns far more lines than there are walks, and the rest are the rule being *described* — `phi_scan.py`'s comment about what `--all` cannot reach, the `returned too little to be a checkout` assertion messages, and `test_run_record_claim.py`'s docstring recounting the round it shipped red. All of them would satisfy a text check while proving nothing, and **`phi_scan.py`'s comment would have exempted the walk above it by explaining it** — which is the self-exemption shape two files already fell into with `phi_scan`'s own pragma. **No ratio is stated and a draft stated two**, which was true of the tree before this change and false of the tree after it: every paragraph explaining this rule contains the string the rule is keyed on, this one included. That is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) and [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180) arriving inside the change citing both, and it was caught by review rather than by a check. `test_console_codec.py`'s instrument, adopted for `test_console_codec.py`'s reason.

**The statement is required at the innermost enclosing function**, not the class and not the module, because a statement one scroll away is one the next author moves the walk out from under — and a module docstring would let a single mention vouch for every walk in the file. Two limbs, both required: either alone reads as complete, since *tracked* alone is what a name already said and *untracked* alone never says what a pass means.

**Two ceilings, both named rather than left implied.** A walk assembled by indirection — a module-level constant passed to `subprocess.run`, or a command concatenated at run time — is invisible to a predicate that never leaves the call. Both spellings this repo writes are caught, and the keyword form is caught only because a review found it was not.

**And what it cannot reach is whether the statement is true.** A docstring carrying both limbs over a walk since widened passes, and so does one whose limbs sit in unrelated sentences. It is a floor on having addressed it, not a reading of what was said. **And it does not close the window** — that was the ruling — including for itself: the module was untracked while it was being written, so its own walk could not see it either.

**The two walks that print now say it on the page, and that is a step past #254's ruling rather than part of it** — [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258), ruled 2026-08-19. The walks among #254's that are tests have one reader, somebody opening the file, so a docstring *is* the page — **how many there are stays `test_ls_files_coverage.py`'s to say**, on the ruling ten lines above and on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms. Naming the two that print is a derivation; a numeral beside them is not, and a first draft of this paragraph wrote one four times over, which is #143 arriving inside the section that forbids it. `phi_scan.scan_all` and `spelling_scan.tracked_files` are the two with **user-visible output**, and both originally printed an unqualified clean result while the honest form sat in a docstring. **The finding that made it cheap is that `phi_scan` was already printing the fact, attached to the wrong layer**: the `--all` path-layer row opened `--all walks tracked files`, spending the statement on why *that* layer is inapplicable rather than on what the two live layers covered.

So `layer_report`'s subject widens from *which layers ran* to *what was scanned* — a `scanned` row above the three layer rows, the header reading `phi-scan coverage` — and it prints on **every** `--all` run rather than only a degraded one, on this scanner's own *neither door buys silence* precedent. `spelling_scan` gets the same qualifier beside every clean line it prints. **Both modes of both scanners**, because a reader who has learned to read the `--all` qualifier reads its absence elsewhere as a stronger claim, which is the defect one level down — so a staged `phi_scan` run, which printed nothing at all, now prints its population row.

**Three things that were decided rather than fallen into.** The fact is stated **once, on its own row** — restating it on the path-layer row would put it back where it was unreadable, and two copies of one claim, each editable without failing anything, is [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220); a test asserts exactly one row in the `--all` report mentions the walk. The row is **lowercase**, because `PATIENT NAMES ARE NOT CHECKED` is shouted for standing rule 1 going unenforced and a scope statement at that volume spends the register that line needs. And `spelling_scan --quiet` **still prints nothing when clean**, on a reason narrower than the hook: what the ruling qualifies is a *printed clean result*, and that pair prints none, so there is nothing on the page for a reader to take as a claim about the tree. **The hook was the first reason written here and it is the wrong one** — it is true of the staged run only, and `--quiet --all` has no caller in this repo at all, so the argument cannot rest on who runs it; caught by the spec axis of `/code-review`. It does print beside a finding, because a finding is a floor rather than the whole. `--record` needed nothing and says so where it lives: its first printed line already names the one directory it reports on.

**The two scanners hold separate copies of the line rather than sharing one**, on `research_ledger.py`'s and `checks_ledger.py`'s terms: what transfers is the rule, and a shared helper would forbid the divergence two scanners with different populations are entitled to. **An unrecognized mode in `spelling_scan` is a `KeyError`**, on `research_ledger.py`'s unrecognized-`STATUS` ruling — the value picks which claim is printed, so a default would quietly print the exact unqualified line the ticket is about.

**And none of it closes the window**, which was #254's ruling and stays true: the statement is honest about a walk that still cannot see the file being written. What changed is only where the honest form is readable.

### What the allergy prose-figure gate reads

A walk of the index states what it covers. This is an **allergy-specific gate on figures written in prose**, and it was keyed on a single literal phrase while reading as though it covered a population — [#275](https://github.com/mshamblin5150-code/clinical-skills/issues/275), ruled by the clinician on 2026-08-19. No command; it is a test only, on `test_run_record_claim.py`'s terms — `TheFixturesStillPoseTheQuestion` in `tools/test_allergy_reaction.py`.

**The ticket named four options and the measurement falsified three of them, which is the part worth keeping.** Option 1 — widen the phrase set — **would not have graded either of the two sites the ticket was filed over**, because the figure they publish, the environmental-only share of the eight, matched no pattern in the table at all. The scope was the second hole and not the first. Option 2 — key on the quantity, so the numbers disambiguate rather than the words — **inverts the wrong way**: both of this gate's denominators are also the size of a population it is not about, so it fired across the then-two files on figures that were never stale. Option 3's allow-list would have been every digit-bearing sentence in those files. **Which denominators collide, and with what, is re-derived by `TheFixturesStillPoseTheQuestion` rather than stated here** — a first draft of this section named them, and named a count of the sites beside them that three separate re-derivations during review gave three different answers for, because the total depends on how loosely `N of M` is spelled and nothing pinned that. [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the gate built for #143.

**So the ruling was declare-and-close-the-named-hole**, which is [#254](https://github.com/mshamblin5150-code/clinical-skills/issues/254)'s and [#141](https://github.com/mshamblin5150-code/clinical-skills/issues/141)'s *declare the coverage* arriving on a prose gate, paired with a gate rather than left as prose — [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s lesson. `figures_published_in`'s docstring says which phrasings, spelled which ways, in which files are graded and that everything else is not; a test asserts **all three limbs** are still stated, because naming the phrasings alone is what the pattern table already said, naming the blind spot alone never says what a pass means, and naming neither file is what leaves the glob question invisible. **A docstring is the page here**, on [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258)'s reasoning: a test-only mechanism has one reader, and it is somebody opening the file.

**The filter is a measurement rather than a habit, and it is re-derived rather than described.** Dropping it admits only the corpus sentences that share a verb with a fixture figure, and a test reads the owner files and asserts exactly that set — so the claim the narrowing rests on fails when it stops being true, instead of sitting in a docstring nothing computes. `SHARED_WITH_THE_CORPUS` holds the keys, and a second test drives the files' **own** corpus sentences through **every** pattern and asserts the keys they match are exactly the keys the filter names. Both of those read the tree: the first version hand-typed the corpus sentence, so a reworded one would have opened a fresh collision with the guard green.

**Keyed on the claim rather than on a list of spellings.** `committed cases` and `fixture cases` are two ways of naming one population and a third is one rewrite away, which is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137)'s partial instrument; *name nothing but a seasonal allergy* is what the sentence is for and does not go stale when the noun moves. **The numerals had to be read as words** — both live sites spell the pair out, so a pattern reading only digits could not have seen either of them however the sentence was scoped.

**A capture group may only be a numeral, and that is a defect found rather than a precaution.** Written as a bare word class the `drug` pattern matched `SKILL.md`'s own **corpus** sentence, and the only thing keeping it out of the report was the numeral lookup missing on the word it captured. **A gate whose false positives are swallowed by a table rather than refused by its pattern is one addition to that table away from firing on a correct sentence**, and the table has to stay able to read a *wrong* figure or a stale one passes unread. `test_the_gate_refuses_rather_than_drops` holds it.

**One sentence is deliberately left ungraded and it is not an oversight.** `fixtures/day-b/assertions.md` preserves *"Three of the five name `seasonal allergies` alone"* as an account of what was found, and says in as many words not to correct it; a gate matching that would fail the suite on a sentence the file forbids fixing, and the only repair available would be to falsify the record. A test reads that sentence **out of the file** and pins that the pattern leaves it alone, so the exemption is a checked property rather than a coincidence of wording — the first version drove a hand-typed copy, which is the defect the corpus guard beside it had just been rewritten to close, surviving one method away.

**And that guard was passing for the wrong reason, which is the finding worth more than either fix.** `NUMERAL` was written case-sensitively, so it matched `four of the eight` and not `Three of the five` — **any figure opening a sentence was silently ungraded**, which is the exact class #275 is about, rebuilt inside #275's own fix. The quotation is sentence-initial, so what was keeping it out of the report was **case**, not the claim-keying its docstring credited. It was **latent rather than live** — no published figure in either file was being dropped — and it was invisible to the suite in both directions: reverting the case rule failed nothing, because every graded figure in both files happens to sit mid-sentence. So the pin is pointed at a shape the tree does not contain, on `test_skill_agreement.py`'s reasoning that asserting the tree is clean today proves only that the walk found nothing. Found by mutating a guard that was already green.

**The split it now grades is a reading, and the module says so rather than claiming a re-derivation.** No committed file says which kind an allergen is, and inventing a classifier here would be inventing a rule — so the drug and environmental-only counts are read off the two path sets, which `test_the_eight_split_four_drug_and_four_environmental_only` holds against the **re-derived** eight. A ninth fixture naming an allergen fails that test rather than quietly moving a denominator.

**[#318](https://github.com/mshamblin5150-code/clinical-skills/issues/318) ruled the file question artifact-locally.** The gate keeps an explicit list of documents that publish the allergy figures it owns; it does not become a repository-wide prose census. Every listed document must produce a graded figure, so an inert path fails instead of surviving as a hand-kept promise. Other useful current figures take equality-backed checks at their owning artifacts, while redundant figures are deleted. [#202](https://github.com/mshamblin5150-code/clinical-skills/issues/202)'s glob fits a homogeneous fixture-set registry; applying it here would mix current claims, historical fixture records, Markdown and Python docstrings under an unrelated allergy enumerator.

### Code-set database reader pins

`python tools/code_set_database_reader_check.py` walks local Python imports to derive every test
module that reaches either Code-set database lookup, runs that population with committed-database
opens refused, and compares the observed readers with the modules carrying a top-level digest pin.
It exits 0 when the sets agree and 1 when a reader is unpinned or a pin is stale. The report prints
the reaching population and the import-walk floor. The complete boundary is
`code_set_database_reader_check.DECLARED_LIMITS`; this section points to that object without
copying its row.

### ICD-10-CM code set

`reference/icd10cm-2026.sqlite` is **committed**, unlike everything else generated here, and that was decided rather than drifted into: `icd10-cpt` sits on the consumer's critical path, so a database that had to be built before the skill worked would make the skill's Markdown insufficient on its own.

Rebuild it from the CMS release zips — downloaded, left unextracted — when a new fiscal year lands:

```bash
python tools/icd10_build.py "C:/codeing/david_2/icd-10-cm-2027"
```

The path keeps its `2026` name because preserved run records cite it; `meta.release` says which release it holds. The builder prints the code and note counts on every run, so they are not restated here. `meta.release` names the zip the build read, because the tabular's own `<version>` is equally true of two revisions that code differently. An update zip names its date (`april-1-2026-...`); the FY2027 annual zips name none, so the builder writes the annual release's effective date, October 1 of the prior year, which `coding_freshness.py` reads back.

**`coding_freshness.py` is the staleness trigger.** It compares that release with the one CDC's files page lists for the service date and blocks a batch whose committed release is not the applicable one. CMS renamed every member between the FY2026 and FY2027 packages, so the builder finds members by kind with separators removed rather than by path. A rebuild moves `code_set_database_test_support.ICD10_DATABASE_SHA256`, and the modules that pin it are re-run against the new bytes before the constant moves.

**It holds the tabular and the index catalog.** In `tools/icd10_lookup.py`, `describe` and the notes walk verify a code, `--find` is a substring match over descriptors, and `--index` is an exact final-term match over one catalog built from the official alphabetic index, external-cause index, Neoplasm Table, and Table of Drugs and Chemicals. See `tools/icd10_lookup.py`'s module docstring for what `--find` and `--index` cannot establish.

Its parsers are covered by `tools/test_icd10.py`, which runs against the excerpts in `tools/testdata/` and **never against the shipped database** — a test that read the real one would pass for two reasons, one of them being that the builder and the test are wrong together.

### Procedure-code database

`reference/procedure-codes-2026.sqlite` is the committed, date-aware CPT and
HCPCS verification source used by `icd10-cpt`. `tools/procedure_codes_build.py`
joins the normalized licensed CPT import to CMS's quarterly Alpha-Numeric HCPCS
file, records both VitalSource editions as book authorities, and writes a
completeness flag for each system. `tools/procedure_codes_lookup.py` verifies a
candidate number, descriptor, modifier identity, and date status:

```bash
python tools/procedure_codes_lookup.py 12001 J1100 --on 2026-09-14
python tools/procedure_codes_lookup.py --modifier AB --on 2026-09-14
```

The lookup is not a coding-rules engine. It does not encode instructions,
parentheticals, cross-references, bundling rules, or what documentation earns a
code. A partial-system miss is reported as unread rather than absence; the
reader then opens the rendered destination in the corresponding authenticated
VitalSource book. The normalized licensed CSV is a rebuild input, not a second
committed copy of the code set.

The build refuses the stacked, `;;`, and colon-terminated descriptor shapes in any
CPT import and writes `meta.cpt_descriptors = verified` only from a two-reader
agreement record whose digest matches ([ADR 0269](docs/adr/0269-the-cpt-descriptor-set-is-rebuilt-by-two-readers-and-a-verified-flag-gates-it.md)).
`reference/procedure-codes-2026.md` owns the record contract; the boundary of a
clean or verified build is `procedure_codes_build.DECLARED_LIMITS`, and this
section copies none of its rows.

`python tools/cpt_descriptor_agreement.py [--write]` joins the two readings in the
owning checkout's `scratch/cpt-2026/` and writes the agreed CSV and that record. It
rewrites the settlement work list on every run, prints counts only, writes nothing
while its shared unread remainder is nonzero, and exits 0, 1 for a finding, or 2.
Its boundary is `cpt_descriptor_agreement.DECLARED_LIMITS`.

### CPT E/M MDM sheet

`tools/cpt_mdm_sheet.py` compares two independent rendered-book transcripts,
publishes the agreed grid and dependent E/M definitions to
`reference/cpt-em-mdm-2026.md`, and grades per-entry agreement dates and digests.
Its staged mode is the hook's edition-sheet check.
The print ISBN on the rendered copyright page differs
from the VitalSource ebook identifier in the database. The sheet does not
license or cover unrelated CPT instructions. The command's complete claim
boundary is `cpt_mdm_sheet.DECLARED_LIMITS`; this section does not copy it.

### Coding freshness

`python tools/coding_freshness.py <batch-codes.json> --receipt <batch-freshness.json>` is the fail-closed gate before a finalized
coding worksheet or Review sheet is rendered. The manifest names every encounter in exact order,
binds its normalized clinical-and-coding content by SHA-256, and carries its stated ED or office
setting and account-backed office status (ED status is not applicable)
with a SHA-256 fingerprint of the private identity-map, Medatrax, or recorded clinician-answer evidence for office encounters
and final code populations. On every batch the command derives the service-date-applicable release
from the live CDC page and the most recently published update from the live CMS page; its production
CLI takes no URL or as-of override. It checks the database's CPT edition coverage
and year-end boundary against the service date, requires a passing MDM sheet for
that service date whose line-ending-normalized content matches `HEAD`, checks selected codes against the committed
databases on the service date, and refuses missing, duplicate, or reordered encounters. Exit 0
writes the private technical receipt and prints
`coding-freshness: PASS`; exits 1 and 2 write no pass receipt.

The rendered artifact receives only the compact pass line. URLs, source and database fingerprints,
the as-of date, selected-code population, committed-sheet SHA-256, and status evidence stay in the private JSON receipt. The
gate's complete claim boundary is `coding_freshness.DECLARED_LIMITS`; this section points to that
object without copying its rows.

### E/M audit check-off

`python tools/em_audit.py <run> [--note N ...] [--submission KEY] [--write] [--docx]` renders the check-off for
`em-audit`. It reads the manifest through `review_manifest.validated_population`, the validation
approval uses, so a stale manifest or receipt refuses rather than rendering a packet that disagrees
with the records. Codes for entry come from the private worksheet through `worksheet_grammar`; its
icd10-cpt step 4 blocks are quoted. The E/M section renders the element block that
`worksheet_grammar.worksheet_em_block` reads and checks it against the selected code, the CPT MDM
sheet ids, read by `cpt_mdm_sheet.read_entries` from the committed sheet version the receipt
fingerprints, the pre-approval answers record, and the MDM level each code's verified CPT 2026
descriptor names in `reference/procedure-codes-2026.sqlite`; a worksheet without a block shows its visible
worksheet instead. The manifest build records a fingerprint of the whole private worksheet in its own
record beside the manifest, so approval never binds it, and a change refuses that note's check-off. A re-derivation record is compared element by element. `--write` writes each
check-off under the private `scratch/` run through `run_record_reader.update_tool_record`; `--docx`
renders the same text through `docx_write.write_docx` only into the main checkout `output/`, keeping its
overwrite refusal and setting the copied text literally (`literal=True`). The default output is
counts only with the shared unread remainder. Exit 0 is clean, 1 is a finding, and 2 is a refused
run, a refused Word copy, a Word option without `--docx` or an unread candidate.
`specificity_scan.em_audit_gate` grades the `the E/M audit check-offs` row through
`em_audit.completion_gate` at the icd10-cpt submission under ADR 0445, dated in `reference/completion-check-starts.tsv`; there a
stale record, or one the manifest was built from that changed or went missing, is a finding, and a
missing freshness receipt or an unreadable record is incomplete. The command and the gate read one
start row. `em_audit_scope`
holds that row's name and its two not-graded answers, so `specificity_scan` gives them without
loading `em_audit`. The
complete boundary belongs to `em_audit.DECLARED_LIMITS`. Covered by `tools/test_em_audit.py`, and
the element grammar and its worksheet-reader tolerance by `tools/test_em_elements.py`.

### Pre-approval answers record

`python tools/preapproval_answers.py <run> --note N --question TEXT [--level CODE ...] --reply TEXT`
adds one keyed entry to the private `pre-approval-answers.json` through
`run_record_reader.update_tool_record`. It matches the reply with
`approval_record.verify_clinician_reply`; an unreadable transcript records the entry as
unreadable, and an unmatched reply or a run carrying `delegated-answers.md` writes nothing. Exit 0
records or finds the entry; exit 2 writes nothing. Output names the entry id and reply check only. The complete boundary belongs to
`preapproval_answers.DECLARED_LIMITS`. Covered by `tools/test_preapproval_answers.py`.

### CDC BMI-for-age table

`reference/cdc-bmi-for-age-2022.csv` is committed for the same consumer-critical-path reason as the ICD database. It is CDC's public 2022 Extended BMI-for-Age data file, downloaded byte-for-byte from `https://www.cdc.gov/growthcharts/data/extended-bmi/bmi-age-2022.csv`: **438 data rows, 219 per sex**, plus its header. The source page is `https://www.cdc.gov/growthcharts/extended-bmi-data-files.htm`; SHA-256 at import on 2026-08-20 was `7F416A213157A5209BB6CBFD1B19292510248F3F31FE43C9FF63F6D8E39F7890`.

`tools/cdc_percentile.py` is the consumer interface:

```bash
python tools/cdc_percentile.py male 198 21.6
python tools/cdc_percentile.py female 16 21.6 --age-years
```

It uses CDC's LMS calculation through the 95th percentile and CDC's extended half-normal calculation above it, then maps the BMI against the file's `P5`, `P85`, `P95` and `pct120ofP95` cutpoints to `Z68.51` through `Z68.56`. CDC's childhood-obesity coding table supplies the paired diagnoses: `E66.3`, `E66.811`, `E66.812` and `E66.813`; the two lower bands have no BMI-derived `E66` code. Adult BMI cutoffs never enter this branch.

**A whole-year age is a filled input, not a stop.** `--age-years` selects the midpoint of that stated year, maps it to CDC's half-month row and prints the disclosure. The two clinical skills carry that filled month into their tier and source blocks. Where date of birth and encounter date are available, the caller supplies completed months directly.

Covered by `tools/test_cdc_percentile.py`, which tests the calculator against CDC's own selected percentile columns rather than recomputing the expected answer with the same formula. It also pins all six `Z68.5-` bands, the `E66` pairing, the midpoint-month rule and the 24-through-239-month boundary. Stdlib only, like the ICD consumer path.

### Guideline text extraction

The corpus producers and readers use the shared walk: child links are not entered,
their count prints on every walk, and an unreadable subfolder exits 2. Restore
read access and retry before treating a corpus build or comparison as complete.

The society guideline PDFs are the source for everything in the #80 series, and nothing downstream reads a PDF — they read the `.txt` this produces.

```bash
python tools/guidelines_build.py "C:/codeing/guidelines-src"
```

**The content-addressed command is the ordinary production entry point.** It hashes the source PDFs, the stage-specific producing code, relevant runtime versions, schemas, configuration and byte-changing options before it launches a producer. A verified hit returns immutable completed extraction, index and recommendation artifacts without parsing the PDFs again. The recommendation identity also hashes `reference/guidelines-uspstf.md`, because that committed table supplies one of its reader limbs. Extraction, indexing and recommendation reading have separate identities, so an index change does not force another PDF pass or recommendation sweep. The index identity includes a verified digest of its extraction's saved content; commit lineage inside the extraction manifest is deliberately normalized out because lineage is provenance, not content identity. The catalog is one atomically replaced JSON file under `CLINICAL_GUIDELINES_BUILDS`, or `<parent of the main checkout>/guidelines-builds` by default; completed builds have no automatic retention cleanup. A dirty checkout may consume a verified hit and may build private development output through the lower-level tools, but it cannot publish a catalog miss.

The selected builds are copied atomically to the established extracted-text and index paths and to a sibling `guidelines-recs/` sweep alias. The recommendation stage is on by default; `--no-recs` visibly skips it when the long PDF pass is not wanted, and `--recs-alias` selects a private publication path. Its manifest has one row and one `<doc_id>.json` record per PDF. A reader that yields nothing writes an explicit `nothing-found` record; `DidNotScan` refuses the stage. The CLI derives and prints documents read, records written and documents that yielded nothing from that manifest on both a fresh build and a verified hit. `threshold_sheet.py` and `threshold_draft.py` open the alias as a plain path, defaulted by `CLINICAL_GUIDELINES_RECS_ALIAS`, without importing or invoking the cache. The alias wins, the exact-name recs root fills gaps, and an explicit `--recs` entry wins over both. Each reader reports which root answered every source and distinguishes an absent alias, a listed record whose file is missing, a corpus document missing from an older manifest, and a source outside the corpus. These compatibility paths are never cache truth: each cache hit verifies the immutable artifact's SHA-256 inventory first. A missing or damaged catalog target is removed from selection and rebuilt, a damaged directory is preserved under the catalog root's `quarantine/`, and a completed artifact left behind by an interrupted registration is verified and registered on the next run. Publication and catalog mutation retain #276's nonblocking ownership and retry behavior.

The lower-level extractor remains available for development and a deliberately uncached rebuild:

```bash
python tools/guidelines_extract.py "C:/codeing/guidelines-src"
```

**The corpus stays outside the repo, and so does the output.** Source is mostly society-copyrighted ([#87](https://github.com/mshamblin5150-code/clinical-skills/issues/87)); output defaults to a sibling of it, `guidelines-text`. The script **refuses to write inside any git checkout**, walking up from the output directory for a `.git` entry rather than only comparing against its own repo root — run from a worktree, that root is the worktree and says nothing about the main clone's `reference/`.

**The shared output has an explicit owner: the clean producer that created it.** `manifest.json` records the commit and whether its checkout was dirty. A legacy artifact from an ancestor stays trusted only while its extractor is unchanged; a content-addressed artifact from an unrelated commit carries exact producer-file hashes and stays trusted only while those match. Every committed consumer refuses an unstamped, dirty, or mismatched manifest by default; the index records both its own producer and its source manifest's provenance, so rebuilding a database cannot launder a foreign extraction. `--allow-untrusted-provenance` exists for deliberate development work and carries the distrust into derived output. Its trace is a stderr line on every check, naming the flag, which no warnings filter can reach -- it was a `RuntimeWarning` alone until [#406](https://github.com/mshamblin5150-code/clinical-skills/issues/406), so `PYTHONWARNINGS=ignore` silenced it and the run exited 0. Under the flag, publication inside any git checkout is **refused**, which is [ADR 0010](docs/adr/0010-an-untrusted-read-may-not-publish-into-the-checkout.md) and lands on `uspstf_table` alone, the one flag-bearing command whose durable destination can be inside the repo. **What none of it reaches is `artifact_provenance.NOT_GUARDED`, and this paragraph deliberately copies no row of it.** This is [#184](https://github.com/mshamblin5150-code/clinical-skills/issues/184)'s ownership ruling as extended by #383's explicit producer identity. [#276](https://github.com/mshamblin5150-code/clinical-skills/issues/276) adds the concurrency half: extraction owns a nonblocking write lock for its whole run, and every committed extracted-text consumer takes a shared read lock before reading. Readers may overlap one another; a writer excludes every reader and writer. An index build also owns its destination until publication. A competing command exits 2, names the busy artifact and tells the task to retry; a crashed process releases its operating-system lock. Lock records are scoped by resolved artifact identity under an overridable root that stays outside every checkout, so reading an input inside a checkout writes nothing beside it. **The limits of that mechanism live in `artifact_lock.NOT_GUARDED`; this paragraph copies none of its rows.** The index is built under a process-specific `.building` name before `os.replace`, so one process never deletes another process's partial database.

**One of the three tools here that is not stdlib** — see *Corpus census* above:

```bash
python -m pip install -r tools/pdf-requirements.txt
```

That is affordable because it is maintainer-only and runs once per corpus refresh, and the script checks for the dependency once up front rather than once per document.

**It read the corpus with `pypdf` until #83, and this paragraph used to argue for that.** The argument was: *`fitz` is roughly six times faster and loses the spaces between words on the USPSTF files — whole sentences come back as `primarycarebecauseofitshighsensitivity`, and 90 of the 179 documents are USPSTF.* **The observation was true and the conclusion drawn from it was wrong**, which is worth keeping visible rather than quietly deleting. It was measured against `page.get_text()`, one of several things PyMuPDF will do, and the glued words are not lost information — the *geometry* still carries the boundary. On a glued USPSTF line the gap inside a word measures −0.036 pt and the gap at a word boundary measures 1.145 pt, at an 8.48 pt font.

So `rebuild_text` walks the per-character boxes and inserts a space where the gap **stands out against its own line's spacing**. The dated reader comparison and the four unrecoverable rows of its five-bucket classification live once in `guidelines_extract.ORPHANED_FIGURES`; this file deliberately copies no row. Their producers were deleted by [#404](https://github.com/mshamblin5150-code/clinical-skills/issues/404) because they measured the rule before [#178](https://github.com/mshamblin5150-code/clinical-skills/issues/178)'s second bar and [#172](https://github.com/mshamblin5150-code/clinical-skills/issues/172)'s operator repair. #178's corpus delta still re-derives: the second bar removes **2,809** inferred spaces and **creates no glued run**, measured 2026-08-19 by running `rebuild_text` twice over all 179 documents.

**Against the line and not against the font size, and that is the whole algorithm.** A typesetter who tracks a heading out widens *every* gap on it, so an absolute threshold reads each one as a word break: KDIGO's section header `contents` came back as `c o n t e n t s`. Measured on that line every gap is 1.475 pt with a spread of **zero**; on a genuinely glued USPSTF line the median is −0.036 and the maximum 1.145, a spread of 1.181. **Tracking shifts the whole distribution and a word break is an outlier within it**, so the rule compares a gap to its line's median. It is better on every axis than the absolute rule — 4,285 more words, 130 fewer glued, 1,694 fewer wrongly split.

**These figures replace a 14-document, 4-page-each sample, and the sample was wrong in the direction that matters.** It reported only 117 glued words for `pypdf`, far below the corpus total held in `guidelines_extract.ORPHANED_FIGURES`, and put the splitting cost at *"11 out of 11,522"* when the corpus figure is three orders of magnitude larger. Worse, **the tuning table it produced named 0.14 as the value that splits nothing — over the whole corpus 0.14 leaves 5,094 glued runs, which is worse than the library it replaced.** A reader trusting that table would have picked the one setting that loses to `pypdf`. It was published here and caught by being asked to read every document rather than a selection, which is [#137](https://github.com/mshamblin5150-code/clinical-skills/issues/137)'s shape one more time.

**Historical measurement, 2026-08-16.** The old `wrongly split` figure was a set difference from the now-deleted `reader_compare.py`, not from the five-bucket classifier that genuinely was never saved. Every split in that run was recorded as `run -> pieces` and classified against a lexicon built from tokens **the PDF itself delimited with real space glyphs**: no outside dictionary, and the inference under test did not define its own ground truth. The four orphaned bucket rows are therefore dated evidence in `guidelines_extract.ORPHANED_FIGURES`, not a current cost.

Run `python tools/split_census.py "C:/codeing/guidelines-src"` for the current shape and safety census; its module docstring owns the historical occurrence and distinct-shape totals. **The historical safety reading covered only the 390 `digit|digit` breaks.** That denominator is repeated here deliberately because the safety claim is about its measured population; `split_census.HISTORICAL_SHAPE_FIGURES` binds it to the docstring's evidence. Every distinct run in that narrow population was citation apparatus — a year, a supplement page range, or a superscript reference marker welded to its word. It did not examine the decimal-and-comma-adjacent shapes a damaged clinical quantity takes. The extractor now counts all five digit-adjacent boundary classes per document, records every quantity-shaped split in `manifest.json`, and prints a finding with the distinct shapes on every refresh.

**In that 2026-08-16 classification, 284 of the 696 were one running footer in one document, and [#178](https://github.com/mshamblin5150-code/clinical-skills/issues/178) finished that footer.** `span_baselines` exists because a rendered page showed that footer being split character by character — a line of three spans, one tracked tightly and one normally, where a single median across both made every normal gap look like a word break. It fixed the 16 pages where the footer is three spans and not the 142 where it is one. **Rendering the page is how that was found, and no text metric had reached it in three rounds of tuning**: `page.get_pixmap(dpi=140)`, then actually open the image. The same four renders showed that `c o n t e n t s` really is letter-spaced on the page, so the extractor had been faithful and the question was semantic rather than a defect.

**The 142 are fixed by `SPACE_ADVANCE_FRACTION`, and the lead #178 named is the whole of it: the line already carries real space glyphs.** On the one-span pages the per-glyph gaps run from −2.35 to 0.00 around a median of −1.36, so the top of the span's own spread clears any fixed offset from that median and no median-plus-offset rule can separate them. But that same line states, in its own geometry, that a word break is worth **1.056 pt** from one glyph's right edge to the next's — against the **0.003 pt** gaps that were being split. So a gap now has to clear two bars: stand out against the line's spacing, *and* reach a fraction of what the line charges for a space. The footer's surviving lines fall from **159 to 11 and the 142 letter-split ones to 0**; the 11 are the roman-numeral front-matter pages the margin rule cannot reach by design.

**The ticket's own constraint is met and it was measured rather than taken on trust.** *"This line has a space, so infer nothing"* is too blunt because **12,003** of the corpus's inferences happen on lines that already carry one — USPSTF sets a real space after a bullet and glues the words after it anyway — and the great majority are correct. So the rule is a floor on the gap, never a veto on the line, and a line carrying no space at all is outside it entirely: the **59,092** inferences made on such lines cannot be touched by it.

**The constant is the midpoint of a plateau, and that is the part worth copying rather than the number.** It was not chosen by finding the value that worked; it was chosen by measuring the interval over which the answer does not move at all, and taking the middle. **#83's failure was naming a value at an edge** — over the corpus that value was the one setting worse than not making the change at all. **The interval, the per-document breakdown and the nearest real cost are stated once, on `SPACE_ADVANCE_FRACTION` itself, and deliberately not restated here**: they are measured against 179 PDFs that live outside this repo, so nothing committed re-derives them and a second copy is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) waiting for the next re-measurement. What is load-bearing *here* is only the **2,809**, because the corpus totals below are reconciled with it.

**The last damaged paragraph is repaired.** The CDC opioid MMWR's extracted page 27 puts normally spaced prose and a heavily compressed middle in one span, so one median made the ordinary letter gaps look like word breaks. `glyph_baselines` lets real space glyphs bound those regimes for the measured font, and the paragraph now reads as plain text. The corpus-wide comparison and the rejected generic rule are stated beside `LOCAL_SPACING_BASELINE_FONTS`, where the boundary can be checked with the code that applies it.

180 documents, 7,749 pages, **39,480,071 characters**, 1 page with no text layer, no failures — re-derived 2026-08-30 from the content-addressed extraction selected after the corpus refresh. **Two branches first moved the preceding figure in the same window and it was the merge that produced their answer**: #178 removed 2,809 wrongly inferred spaces and [#172](https://github.com/mshamblin5150-code/clinical-skills/issues/172) recovered 40 characters `normalize` had been deleting. #178's final local-baseline pass removed 40 more false spaces, and the number above was re-measured rather than added up. `manifest.json` carries a per-document entry: page count, characters, codec, document class, and **the exact strings stripped from it**, so a removal can be read back rather than believed. **The four fields #84 reads all survived the switch, checked rather than assumed**: 180 documents, 147 with a title, 0 missing a society, and 84 `guideline`, 90 `recommendation-statement`, 3 `web-capture`, 1 `draft`, 1 `errata`, and 1 `scope-of-work`. **That last field used to read 176 and 3 in a vocabulary of its own**; see *The `class` vocabulary is one set* below.

**Since [#172](https://github.com/mshamblin5150-code/clinical-skills/issues/172) it also repairs two fonts that lie about their own encoding, and the reason it can is that this is the last place a font name exists.** A comparison operator set in `AdvPS_SSYB` or in three slots of `SymbolMT` comes back as a pound sign, a double dagger or a C0 control code — from `pypdf` and PyMuPDF alike, because the mis-encoding is in the PDF. `rebuild_text` substitutes per span; `normalize` could not, because by then the typeface is gone. **The table, the counts, the per-slot breakdown and the evidence live in `SYMBOL_FONT_OPERATORS` and are deliberately not restated here** — a first draft of this sentence stated the totals and disclaimed them in the same breath, and the four paragraphs below then restated six more. That is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the paragraph citing #143, for the fourth recorded time in this file, and it was caught by the standards axis of `/code-review` rather than by anything that fails.

**The evidence is a rendered page, which is the second time in this module that has been the only instrument that worked.** `GMBEDM+AdvPS_SSYB` declares `/Encoding /WinAnsiEncoding`, a text encoding on a symbol font; it ships no `ToUnicode`; and its embedded CFF subset names its two glyphs `sterling` and `daggerdbl`. All three statements the file makes are wrong, so the page had to be rasterized and looked at — `span_baselines`'s method, for `span_baselines`'s reason.

**#172 asked for a heuristic and the measurement retired it, which is why a `grilling` ticket could be built rather than re-argued.** The ticket proposed a unit-aware rule over the text — a pound sign, a number, a clinical unit — and this repo does not rewrite source text on a guess. Keyed on the font it does not have to: the corpus's two genuine currency figures are set in an ordinary text face and are untouched **by construction** rather than by a rule that mostly avoids them. The clinician ruled the substitution on that basis, 2026-08-19.

**The ticket was also understated threefold, and by looking at the wrong character — which is the finding worth more than the fix.** It recorded the greater-or-equal side as clean on *0 occurrences of the 0xB3 slot*, and that is true and is not what it reads as. **Most of the corpus's mis-decoded operators are `>=`**, and they landed on a double dagger, on two C0 control codes, and on 0xB3 exactly once but in the *private use area*, where a scan for U+00B3 cannot see it. So the rule the ticket priced would have reached **none** of them — the counts are the table's to state. This is the repo's own recurring shape again — a search that could not have worked, answering like a settled negative — and it survived three re-derivations of the 73 because every one of them re-ran the ticket's own scan.

**A part of them were deleted rather than mangled, which is strictly worse and is the case nothing downstream could ever have caught.** U+001E, U+001F and U+F0B3 all fall inside `_DISCARDED_RANGES`, so `COPD and FEV1 <=50% predicted` reached the corpus as `COPD and FEV1 50% predicted` — a threshold flattened into an equality with no character left behind to notice it by. `threshold_sheet.py`'s gate refuses a mis-encoded character in a value cell; here there was no character. **That gate was also reaching half its own subject**: it blocked `£` and a `³` the corpus does not contain, and not the double dagger where most of the greater-or-equal signs actually landed. It imports the extractor's table now rather than holding a copy, on `reference_scan.py`'s `REFERENCE_HEADING` precedent. **The destructive C0 slots need an earlier seam:** `str.strip()` counts U+001C to U+001F as whitespace, and `str.splitlines()` breaks on U+001E. Since #1861 the raw-sheet parser refuses every C0 character except LF or CR immediately before LF, plus DEL and U+0080 to U+009F, anywhere in the raw sheet; tab is damage. It names every damaged line, exits 1, and marks that sheet's other checks `not graded — damaged text` while grading other sheets normally. U+001E and U+001F retain their operator remedy; other controls direct the writer to the rendered page, usually to delete the invisible byte, or to write ASCII <= or >= if the page shows an operator. The recommendation reader keeps those bytes so this refusal forces the visual read.

**`symbol_glyph_census` is the half that outlives the five slots, and it is what makes this a mechanism rather than a fix.** The substitution repairs what somebody went and looked at. What it cannot reach is the next corpus refresh bringing a symbol font nobody has looked at — decoded however the PDF says, with every check downstream reading clean, which is the state this corpus was in for the whole of #83 and for #172's own three sweeps. So every unmapped glyph from a symbol face is counted per document into `manifest.json` and summed on the run summary, and a refresh leaves a diff somebody has to look at rather than a silence somebody has to think of. **The figures it prints are deliberately not restated here** — they move on the next corpus refresh, which is the whole point of them.

**Two exclusions in that census, and only one of them is the allowlist this repo refuses.** A space, because every symbol font sets them and means nothing by it. And a glyph that is already one of the table's own *replacements* — which is a statement about this module's output vocabulary rather than a judgment about what looks harmless, and it is not a nicety: `SymbolMT` renders correct operators in bulk elsewhere in the corpus, and they were two thirds of everything the census printed before the exclusion. **A report whose loudest line is the thing working has no usable baseline**, and *the same as last time* is the only reading anybody ever takes off one. Nothing else is filtered, because an allowlist of glyphs that look harmless is exactly what would have hidden U+001F.

**A third font sets the same operators in the same deleted slots and is deliberately not in the table, and that near-miss is worth more than the repair.** `MathematicalPi-One` puts comparison operators in two C0 slots `_DISCARDED_RANGES` removes, in 90 USPSTF documents. Every instinct says add two rows. **Rendered, the two slots are exactly inverted between two documents of the same society**: in `abdom-aortic-aneurysm-screening-final-rs` U+0002 is `>=` and U+0003 is `<=`, and in `osteoporosis-screening-final-recommendation` it is the other way round. A font-name-keyed row would have turned `>=90% of screen-detected AAAs` into `<=90%` — **inverting a threshold rather than losing one**, which is worse than the defect this whole ticket is about, and is the one outcome no gate downstream can catch, because what comes out is a well-formed operator in a plausible place.

**It was nearly missed and the instrument is the transferable part.** Four documents sampled at 400 dpi agreed and the fifth did not, and the disagreement was only legible at 700. Confirmed a second way by rasterizing every occurrence and hashing the glyph box: **no shape appears under both of `AdvPS_SSYB`'s two codes, and four shapes appear under both of `MathematicalPi-One`'s.** That hash cannot prove two glyphs are the *same* — it measures a rendering, so point size and subpixel offset move it, and it reports the sound font as several shapes too — but one shape sitting under two codes is a difference noise cannot manufacture, and that is the only direction it was read in. **A noisy instrument is usable in exactly one direction and the write-up has to say which.** Settling the font needs a *per document* decoding, which is a different mechanism; filed rather than folded in. `tools/test_guidelines_extract.py` names the font and asserts it stays out, so a later author has to answer for adding it.

**Three narrower mis-encodings are also left alone**, on the ground the table states rather than on this one: `AdvPSSym` renders the copyright sign as U+00AA, `SymbolMT` renders an up arrow as `n` and a down arrow as `p` in one KDIGO figure, and `Universal-GreekwithMathP` renders an equals sign in a deleted C0 slot. None is a character a threshold is written with — and mapping a **letter** would mean a font name that is ever wrong corrupts prose rather than one symbol. All of them stay visible in the census.
**Parallel since #83, and `--jobs 1` still runs in this process.** A pool of one is all of the overhead and none of the benefit, and serial is the mode a traceback is readable in. `map` yields in submission order so the manifest stays in source order and a rebuild diffs clean.

**`manifest.json` is also [#84](https://github.com/mshamblin5150-code/clinical-skills/issues/84)'s input, and its shape is a contract.** `tools/guidelines_index.py` reads four fields per entry — `doc_id`, `society`, `title`, `document_class` — and matches documents by `doc_id`, which is the source path with the suffix dropped. **Top-level `documents` must be the list of entries.** The first version of this writer emitted `"documents": 179` as a count, which `read_manifest` refuses outright rather than reading as empty; the run totals now live under `totals`. That refusal is the contract working, and `TheIndexerCanReadWhatThisWrites` in `tools/test_guidelines_extract.py` pins the handoff on this side, where the shape is owned.

`title` is the PDF's own `/Title`, verbatim and unfiltered — 147 of the 180 carry one and they are real guideline titles, re-derived 2026-08-30. The rest include the usual `Microsoft Word - ...` debris; curating that is the catalog's job (#81), and a junk heuristic invented here would be an unreviewable rule sitting between the PDF and the record.

**What it strips and what it cannot.** A line on 75% or more of a document's sampled pages goes, which catches `Downloaded from http://ahajournals.org by on August 12, 2026` on every AHA/ACC file. **Two rules run, and their figures have to be kept apart** — re-derived 2026-08-30 from the selected extraction manifest; the literal-only row comes from the same producer with `MARGIN_LINES = 0`:

| | documents | characters |
| --- | ---: | ---: |
| the literal 75% rule alone | **168** of 180 | **922,501** |
| with [#100](https://github.com/mshamblin5150-code/clinical-skills/issues/100)'s margin rule | **175** of 180 | **964,773** |

**Summing `chars_stripped` over `manifest.json` gives the second row and does not say so**, which is how the first row's figures came to be published as the second's — see [#184](https://github.com/mshamblin5150-code/clinical-skills/issues/184). The literal-rule row is re-derived by running this module's own functions over `guidelines-src` with `MARGIN_LINES = 0`, which is the only way to get it.

**That was 150 of 179 and 554,372 characters under `pypdf`, and the 17 documents it gained are the reader change showing up where it was predicted.** The old note said a running head with the page number folded into it differs on every page and is therefore invisible to the rule. `pypdf` did the folding; PyMuPDF keeps the folio on its own line wherever the typesetter set it there, so the head repeats verbatim and the rule sees it. **The ACIP captures are the worked case** — a capture contributed one page-repeated line and now contributes three, the stamp and the title and the URL each on their own.

**#100 is settled, and it settled smaller than it was filed.** Inside **2 lines** of either end of a page a line's digits are masked before it is counted; outside the margins nothing is masked, on the way in or on the way out. That adds **27 of 180** documents and **2,688 distinct lines** — 2,382 bare folios and 306 lines of the three welded running heads left in the corpus. Documents with nothing stripped by either rule fall from **12 to 5**.

**It read 2,649 and *two* heads until [#178](https://github.com/mshamblin5150-code/clinical-skills/issues/178), and the third head is that ticket's whole point arriving here.** The KDIGO transplant footer is boilerplate whose page range varies per page, so the literal rule never reached it and the margin rule could not either — the space reconstruction was setting each of its digits as a separate run, so the masked pattern differed by how many digits the range had and nothing repeated. Fix the spacing and the footer masks identically on every arabic-folio page: `American Journal of Transplantation #; # (Suppl #): S#-S#` is a recorded margin pattern for the first time, that document's `chars_stripped` goes from **516 to 9,793**, and **the 39 lines added are all that one footer with nothing removed anywhere**. Re-derived 2026-08-19. **#178 predicted the dependency ran the other way** — strip the footer first and the space rule has a smaller population to solve for — and its own first comment falsified that; the two had to meet, and the space rule had to go first.

**The restriction is the safety property and not a tuning knob, and the damage it avoids is measured rather than feared.** Masked corpus-wide, the rule takes 466 lines out of `KDIGO-2024-CKD-Guideline`, every one a cell in a risk table; it clears the contents page of `KDIGO-2021-Blood-Pressure-in-CKD`, whose `S3` and `S7` entries mask exactly like the `S37` folio at the foot of 87 pages; and it takes the axis labels off Figure 2 of the USPSTF colorectal statement. Restricted to the margins it takes none of them — a running head lives at a page edge and a table row does not, which is #100's own option 1 and what the clinician ruled.

**Two is measured, not chosen.** N=1 and N=2 remove bare folios and the welded heads **and nothing else at all** — **three of them since #178**, and this sentence read *two* for the length of that branch while the paragraph six lines above it was corrected to three. Two figures for one count, in the same section, one updated and its neighbor left: [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s shape at a shorter range than the *Console codec* section's own recorded instance, and caught the same way — by a neighbor sentence forcing the look. The count is `guidelines_extract.py`'s to state and is deliberately not repeated here a second time. N=3 removes 574 more lines across 11 documents, mostly real folios — but it flips `KDIGO-2013-Lipids-Guideline` from stripping nothing to stripping its own **figure axis**: page 23 opens `20 / 10 / 5 / 2` and N=3 takes the `20` and the `10`. N=2 over N=1 because `KDIGO-2009-Transplant-Recipient` and `USPSTF/idachildrenfinal` set the folio one line in from the foot. `tools/test_guidelines_extract.py` pins the boundary at N=2 **and** at N=3, in both directions.

**That boundary was published wrong once, and the mistake is the reusable part.** It first read *"N=3 begins taking `0000000000001122`, a DOI, out of the colorectal references"* — measured over the **already-stripped `.txt` corpus** rather than over the PDFs, so it answered a different question than the one it was quoted for and came out both wrong and plausible. It was quoted to the clinician in the table the N=2 ruling was made from. The ruling survives on the re-derived evidence, which is worse for N=3 rather than better; **the process failure is that a figure measured against the wrong input reads exactly like one measured against the right one.** Every figure in this section is now re-derived by running `guidelines_extract`'s own functions over `guidelines-src`.

**Both documents #100 names as true negatives stay true negatives** — the CDC opioid MMWR, a web-page print with no running head, and the 2-page `IDSA/ciab275` erratum. The other three of the five are `KDIGO-2013-Lipids`, `KDIGO-2017-Living-Kidney-Donors` and `USPSTF/rhrs`, whose folios sit deeper than the second line in.

**A folio set in roman numerals is not masked and will not be.** `GOLD-REPORT-2026` loses its disclaimer head on 236 pages and keeps it on the 10 front-matter pages foliated `i` to `x`, plus one page carrying no folio. Masking roman numerals means masking the letters i, v, x, l, c, d and m, which are letters in words; the residue is **11 lines of 247 in one document** and the cure is worse than it.

**The rule is narrowed in exactly one place, and it is not the margin question.** A line must also appear on at least 3 pages, because every line of a one-page document appears on 100% of its pages and the percentage alone would strip such a document to nothing and record it as clean. That floor is arithmetically inert above 3 sampled pages.

**A margin pattern that removed nothing is not recorded, and that is a reporting fix worth knowing about.** `© 2021 American Medical Association` clears the margin rule on 68 USPSTF files and the literal rule has already taken every member of it — within one document the year does not vary. Recorded anyway, it put **168 of 195** manifest entries against no removal at all, which reads as a rule doing seven times the work it does.

**A re-run overwrites and never deletes.** Rename a source and its old `.txt` stays behind, claimed by no manifest entry; the summary names orphans and leaves them, because #84 will index the directory rather than the manifest and would otherwise pick a stale copy up.

Its parsers are covered by `tools/test_guidelines_extract.py` against committed `.txt` page excerpts in `tools/testdata/`, never against a PDF — `*.pdf` is globally gitignored and stays that way. `rebuild_text` is testable there too because it takes PyMuPDF's `rawdict` **dictionary** rather than a page, so the suite still opens nothing.

**The ACIP excerpt has now been wrong in both directions, and the reason is the same one both times: the shape is the test.** It first put the browser print timestamp on a line of its own; that was corrected to the folded form because `pypdf` welds the page title in after the stamp, and the classifier had been passing the fixture while finding zero print-captures in the corpus. #83 moved the extractor to PyMuPDF, the four header parts land on four lines again, and the fixture was corrected back — **rebuilt from the real file on 2026-08-16 rather than edited into the shape expected**, which is precisely what the previous round failed to do. All three ACIP files re-checked as `print-capture` afterwards — the name that class carried until #185 renamed it `web-capture`, and re-checked under the new name on 2026-08-19.
### Split census

The source walk never enters child links and always prints `links not entered`,
including zero. A subfolder it cannot list exits 2; restore read access and retry.

The extractor above infers a space where the geometry says a word ends. This audits those
inferences with the extractor's **current** rule rather than with a saved verdict.

```bash
python tools/split_census.py "C:/codeing/guidelines-src"
python tools/split_census.py "C:/codeing/guidelines-src" --classify
```

**Maintainer-only, and it needs PyMuPDF** — it opens the society PDF corpus, so it is one of the
commands the *Corpus census* section names as exceptions to stdlib-only.

**Two modes over one input.** The default prints `run -> pieces` shapes and the five digit-adjacent
boundary classes. `--classify` rebuilds a lexicon from real PDF space glyphs — no outside dictionary,
so the inference under test does not define its own ground truth — and separates `wrong`, `fix`,
`ambiguous` and `undecidable`.

**It consumes `guidelines_extract.walk_line_glyphs` rather than a copy**, which is what makes it an
audit rather than a second opinion: it answers the live question about the rule in the tree, and a
change to the extractor moves this command's answer without anyone editing it.

**Its historical figures are `split_census.HISTORICAL_SHAPE_FIGURES`'s to state and are deliberately
not repeated here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s
terms — they are dated measurements against a corpus outside this repository, and the *Guideline text
extraction* section above already records why the safety reading they came from covered one narrow
population.

Covered by `tools/test_split_census.py`.

### USPSTF recommendation table

`reference/guidelines-uspstf.md` is **committed**, and for a different reason than the ICD-10 database: USPSTF recommendation statements are federal work and genuinely public domain, so unlike the other eight societies in the guideline corpus their content may be redistributed in full. 143 recommendations from all 90 USPSTF documents, one row each — topic, population, grade, interval, year, superseded-by pointer, derived threshold-sheet pointer, source file, page.

Rebuild it when the corpus is refreshed:

```bash
python tools/uspstf_table.py "C:/codeing/guidelines-text"
```

**Stdlib-only and downstream of #80.** The builder opens no PDF: it reads the form-feed-delimited `.txt` files through `guidelines_index.discover` and joins them to `manifest.json`. The `--out` default writes into the repo regardless of the working directory, the way `icd10_build.py` anchors on `REPO_ROOT`.

**The corpus lives outside this repo** at `C:\codeing\guidelines-src` — mostly society-copyrighted PDFs — and stays there. [#87](https://github.com/mshamblin5150-code/clinical-skills/issues/87) is why, and the source PDFs are closed rather than deferred: no consumer needs them, they need the derived facts.

**The redirect onto [#80](https://github.com/mshamblin5150-code/clinical-skills/issues/80)'s output landed on [#108](https://github.com/mshamblin5150-code/clinical-skills/issues/108).** Some documents take their recommendation-table `Topic` cell from the PDF's metadata title because page 1 is browser chrome, opens with the recommendation instead of a title, or extracted without space glyphs. `uspstf_table.derive_topic` owns that selection. The manifest carries the title, so the handoff preserves it while removing the second PDF reader. A missing manifest is a failure rather than a corpus with blank titles.

**The grade marker is the anchor, not any section heading.** A USPSTF document states each recommendation two to four times and the renderings differ, so the builder scores every candidate region — structured abstract, summary section, page-1 figure — and picks the one stating the most recommendations, breaking ties on whether extraction kept the space glyphs. Two documents extract a whole paragraph as `TheUSPSTFrecommendsscreening...`; the figure states the same recommendations cleanly and wins.

**`population` and `interval` are selected by documented derivation rules.** A population is quoted from the recommendation statement when possible and otherwise from the document's declared `POPULATION` field; the sheet names every pair that took that second route. An interval is derived from the statement alone. `not stated` means the applicable rule found nothing rather than that the document is silent — for `interval` that is the ordinary case, since an I statement has no interval to have. Every row carries `filename` and `page`, and that jump is the check.

Covered by `tools/test_uspstf_table.py`, which runs against six page excerpts in `tools/testdata/uspstf/` — one per document layout the corpus contains — and **never against the shipped table**, for `test_icd10.py`'s reason. The excerpts are public domain; author names, affiliations and correspondence addresses are stripped from them anyway.

### Guideline catalog

The catalog's shared manifest reader reports `links not entered` on every walk
and refuses an unreadable extracted-text subfolder. The command exits 2 for
that incomplete corpus rather than presenting a smaller catalog as complete.

`reference/guidelines-catalog.md` is **committed**, and lists the guideline corpus one row per document: society, filename, title, topic, population, year, page count, class, stated citation. The mostly society-copyrighted PDFs at `C:/codeing/guidelines-src` **stay outside this repo** — that limb of [#87](https://github.com/mshamblin5150-code/clinical-skills/issues/87) is settled rather than deferred, though the ticket itself is still open on the index. The catalog exists because the corpus cannot be navigated by reading it, and choosing *which document* is a metadata problem rather than a retrieval one.

```bash
python tools/guidelines_catalog.py                              # audit the committed catalog
python tools/guidelines_catalog.py --draft C:/codeing/guidelines-text  # scaffold to curate from
```

**The catalog is curated and the tool audits it, which is the opposite of `icd10_build.py`.** `--draft` fills only what a machine can settle — society, filename, page count, class — and takes a run at title and year. It leaves `topic` and `population` blank on purpose, and offers a page-1 DOI only with an `UNCONFIRMED:` marker; a rule that silently promotes any of those readings is guessing and **a guessed population or citation is worse than a blank one**. So the committed Markdown is the source of truth, and the default run re-derives the mechanical columns and refuses a catalog that has drifted — a dropped row, a wrong page count, a row for a file that is gone, a `?` nobody listed in the closing comment.

An unsettled cell is the rule working rather than the catalog being unfinished. Every one is named at the bottom of the file with why.

It reports filenames, column names and counts, never document text, so its output is safe to paste. A catalog table holding no document row is a parser problem, and named tables in the independent-audit ledger end at the first non-table line even when they hold no data row. Covered by `tools/test_guidelines_catalog.py`, which uses parser fixtures plus the committed audit ledger for that table-boundary regression and **never reads the shipped catalog**; the consumer contracts are pinned in `tools/test_threshold_coverage.py`, `tools/test_threshold_draft.py`, `tools/test_uspstf_table.py`, and `tools/test_guidelines_currency.py`. Its public-seam fixture builds a one-document #80 artifact and proves the draft reader needs no PDF.

**[#108](https://github.com/mshamblin5150-code/clinical-skills/issues/108) removed the duplicate extractor without losing the pre-strip columns.** `class` comes directly from the producer-owned manifest value. `year` checks the metadata-derived title first, then the manifest's exact pre-strip `year_page_counts` vote. That producer-owned vote preserves page frequency even though #80 correctly removes running heads from every `.txt` page; access stamps remain excluded. The shared reader also refuses a missing manifest, a missing contract key, extraction failures, stale extra text, missing text, and page-count disagreement rather than letting either consumer build from an incomplete corpus.

### Guideline edition currency

`reference/guidelines-currency.md` records one publisher-index route per catalog
society and one edition-currency verdict per catalog filename. The ordinary command
is offline and grades both join directions. `superseded`, `absent`, and an annual
observation outside its measured publication cycle are report-only; a half-finished
Supersession handoff whose replacement is bound in the catalog audit ledger but not
in coverage is damage and refuses. The pre-commit gate runs when the catalog,
currency registry, catalog audit ledger, or coverage registry is staged.

```bash
python tools/guidelines_currency.py
python tools/guidelines_currency.py --read USPSTF --read IDSA
python tools/guidelines_currency.py --read AHA-ACC --capture AHA-ACC=page.html
```

Each society read states the publisher-index denominator and unread remainder. A
plain reader fetches its declared route; AHA/ACC and GOLD require an agent-supplied
capture. A successful HTTP response with no countable guideline entries is a failed
read, never a successful empty index, and a detectable next page or total contributes
to the unread remainder. `--draft` leaves society observations blank and unread, so a
scaffold cannot claim that anybody looked; it deliberately does not grade clean until
those unread-state dates are supplied. A read writes only after its publisher work has
finished: it takes the currency registry's short artifact lock, re-reads the registry,
re-applies the matched observations to those fresh bytes, and atomically replaces the
file. A busy lock retries for roughly one second and then names its owner, artifact,
and the societies whose observations were not written. The exact claims this cannot
establish live in `guidelines_currency.DECLARED_LIMITS` and are not copied here.

`--fetch-replacement` is explicit and networked. It writes the received PDF below
the named corpus root through a same-directory sibling and atomic replace, then records
the SHA-256 beside those bytes and in the catalog audit ledger. Its destination lock
wraps only the write and re-checks that no competing fetch landed after preflight. The
tracked audit and coverage mutations each re-read under their own short lock and land
atomically. The command runs the governed build and catalog checks, then moves the
affected coverage row to `unread` with the supersession record. It never edits a
threshold sheet, so a new source cannot be attached to rows distilled from the retired
document without a new clinical read. The curated catalog row and the registry's
old-to-new bind must exist before the fetch. A failure or interrupt before the build
publishes removes the new PDF and receipt without rewriting either tracked file.
After derived aliases publish, a later validation failure preserves the source,
receipt, and digest and leaves a refusing half-finished handoff. A rerun whose PDF
matches that receipt skips the download and build, resumes the same handoff, and reuses
the receipt's observation date; a missing or disagreeing receipt refuses. Both command
preflights set aside only the half-finished state they are allowed to pass: every read
may proceed, while a fetch may resume only its matching retired-to-replacement pair.

The pre-commit advisory opens no socket and prints only the oldest recorded
observation plus the never-checked count and remedy. Covered by
`tools/test_guidelines_currency.py`; the replacement-state exception is pinned in
`tools/test_threshold_coverage.py`, and threshold-sheet reporting is pinned in
`tools/test_threshold_sheet.py`.

### The `class` vocabulary is one set

The catalog documents a `class` column and `guidelines_search.py --class` filters on one. They were **two different vocabularies overlapping on `guideline` alone** — [#185](https://github.com/mshamblin5150-code/clinical-skills/issues/185), ruled by the clinician on 2026-08-19: the catalog's three win and the extractor emits them.

| | before | after |
| --- | --- | --- |
| `reference/guidelines-catalog.md` legend | `guideline`, `recommendation-statement`, `web-capture` | unchanged |
| `guidelines_extract.py` into `manifest.json` | `guideline`, `print-capture`, `unknown` | `guideline`, `recommendation-statement`, `web-capture` |
| documents `--class` could not be asked about | every row not classed `guideline` | none |

**The exit status is what made it worse than a naming mismatch, and the ticket's own body had it wrong.** It said 0; it is **1**, which is this tool's documented code for *a genuine zero* — reserved apart from 2 precisely so silence cannot read as a settled negative. So `--class recommendation-statement` did not fail to answer, it **certified** that no recommendation statement in the corpus mentions screening — false of every USPSTF document in it. **The counts are stated in `tools/test_class_vocabulary.py` and deliberately nowhere else**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: they are facts about a tree that no longer exists, nothing committed re-derives them, and a first draft of this change published each of them across four files.

**The ticket priced the winning option as the expensive one and both halves of that pricing were false.** It said `classify()` would need a new heuristic and that `guidelines_catalog.py` *"currently assigns it from the society directory rather than the text"*. It reads the **text**, and has since #81 — and running its classifier over the extracted `.txt` corpus reproduces **every one of the catalog's `recommendation-statement` and `guideline` cells**, missing only the three ACIP captures, because the stamp it keys on is boilerplate and has been stripped by then. **The extractor sees the pages before stripping**, so the two halves each already existed on the side that could see them and the fix was to put both where both are visible. Measured before the ruling rather than after it.

**The marks moved to the producer and the auditor imports them**, which is `reference_scan.py` importing `docx_write.REFERENCE_HEADING` for that module's reason: an auditor holding its own copy of the rule can pass a catalog publishing a value the index cannot answer, and that is the one failure the column's check exists to catch. `CLASSES`, `TASK_FORCE_MARK`, `RECOMMENDATION_STATEMENT_MARK`, `is_recommendation_statement` and `squash` are `guidelines_extract`'s now. **`CLASS_UNKNOWN` is deliberately outside `CLASSES`** — a document that failed to read has no `.txt`, so no row in the index can carry it, and a catalog row that did would be the defect again.

**The check needs no corpus, no manifest, no PDF and no built index**, which is #185's own comment 1 and is the argument in one line: both vocabularies are tracked, one as a Markdown legend and one as a tuple, so the disagreement was visible in a clone the whole time. `guidelines_catalog.check_legend` parses the legend row and refuses a catalog whose published set is not `guidelines_extract.CLASSES` — **in the command, which is the home the ticket named**, and reached by the corpus-free branch of `main`, so `python tools/guidelines_catalog.py` catches it on a machine that has never seen a PDF. What the ticket had wrong is only that it thought the check had to read the manifest to get there.

**Two checks, not one, and they catch different things.** A **row** carrying a value the index cannot answer is one document unreachable; a **legend** publishing one is an instruction to every reader to ask an unanswerable question, and no row has to be wrong for that to be true. The row check already existed and correctly stays.

**`tools/test_class_vocabulary.py` reads the shipped catalog, which is why it is not in `test_guidelines_catalog.py`** — a parser test cannot pass because the parser and the table are wrong together. The claim here is about the shipped table itself. It holds the figures and the live-instrument cases in both directions.

**The ordering rule now lives once.** `guidelines_extract.classify` decides from pre-strip pages that a capture saying "recommendation statement" is still a capture, writes the answer to `manifest.json`, and the catalog consumes that value. The producer test pins the ordering; there is no second classifier to agree with it accidentally.

**#107 ruled that `class` records document form rather than standing**, on 2026-08-20. `draft`, `errata`, and `scope-of-work` now hold the three documents the fallback had mislabeled as guidelines; the classifiers require their first-page identity lines and do not match body prose. This still does not answer whether a guideline is current or superseded, and no `status` column was added. **The live pin in the skill test stayed put** — `tools/test_guideline_sheets.py` still asserts the catalog answers a `grep` for `chronic obstructive` and does **not** answer one for `zoster`, because no topic cell moved.

**An additional value exists that the catalog does not publish, and it is not a hole.** `guidelines_index.UNCLASSIFIED` — `unclassified` — is what the indexer writes where a text file has no matching manifest entry, so `--class` can be asked about it and no catalog row could sensibly carry it: it describes a *build* rather than a document. A missing manifest no longer reaches that fallback; #184's ownership guard refuses the build before indexing.

**The extractor's summary now names every class rather than only the captures**, so `python tools/guidelines_extract.py "C:/codeing/guidelines-src"` re-derives the manifest counts stated in *Guideline text extraction* above, and a class that fell to zero is visible rather than implied by the one that did not. `unknown` prints beside them when a document failed to read, so the breakdown always sums to the document count.

**#107 widened the same tuple rather than creating a second vocabulary.** The legend and exactly three catalog cells moved with it; `manifest.json` and the FTS index were rebuilt in branch-private paths outside every checkout and carried the same distribution.

**The class branch moved no character or boilerplate figure, and *unchanged* had to be said twice against two different trees to mean anything.** Every such figure re-derives exactly, under `--jobs 1` and in parallel alike — measured once before the merge against the pre-#178 pair, and again after it against #178's, which is what `main` states and what *Guideline text extraction* holds. **The first measurement alone would not have been evidence**, because #178 landed between them and the honest question is whether the class branch moved anything on the tree that now exists. Those figures are that section's to state rather than this one's.

**And the reading between the two was a third branch's build.** `manifest.json` and the index sit on one path that multiple worktrees can write, so a rebuild there reported whatever ran last anywhere — for a window on 2026-08-19 that was #178's extractor, publishing the retired vocabulary against a character count belonging to neither branch. **What made it visible rather than silent was #185's own new exit-2 limb**, which named the classes the index actually held. At the time, `SCHEMA_VERSION` guarded the schema while neither artifact recorded its producing commit; #184 now records and checks that identity, while #276 owns the remaining writer race.

**What was re-checked is the `class` column and not the rows.** #185's third *Done when* asks for the three ACIP and 90 USPSTF rows re-checked under the ruling; what that means here is a cell-by-cell comparison of the extractor's answer against the committed catalog, every row agreeing. It is not a reading of those rows' judgment columns, which are the independently audited fields ruled by [#106](https://github.com/mshamblin5150-code/clinical-skills/issues/106) and [#512](https://github.com/mshamblin5150-code/clinical-skills/issues/512).

### Guideline full-text index

Source enumeration and manifest validation use the shared walk, always printing
`links not entered`, including zero. An unreadable extracted-text subfolder
exits 2; restore read access and retry before building or accepting the index.

Candidate selection across the society corpus needs search. `tools/guidelines_index.py` builds an SQLite FTS5 index over the extracted text, and `tools/guidelines_search.py` queries it.

```bash
python tools/guidelines_index.py <text-dir> [<db-path>]
python tools/guidelines_search.py "urine culture" "urine cultures"
```

Both are **stdlib only, and neither opens a PDF** — FTS5 is compiled into the `sqlite3` that ships with Python, so querying costs no dependency. This pair reads #80's extracted text rather than re-extracting, and **so do the catalog, the USPSTF table, and `threshold_sheet.py`'s WATERMARK gate**. The last reads `manifest.json` for the strings #80 stripped and each document's `.txt` to decide which of them can serve as a probe; the first two joined that side of the boundary on [#108](https://github.com/mshamblin5150-code/clinical-skills/issues/108).

The index build now requires that manifest and refuses it unless its producer was clean and its extractor still matches the checkout running the command. An exact producer commit passes; an artifact from an ancestor of `HEAD` or either side of a merge also passes only when `tools/guidelines_extract.py` is unchanged in the consuming tree. A content-addressed build from an unrelated commit passes only when its explicit producer-file fingerprints match the current extractor or index; the commit remains lineage metadata rather than forcing a rebuild for an unrelated repository change. Ownership checks cover three artifact classes: extracted-text manifests, indexes derived from them, and recommendation records. The catalog, USPSTF generator, WATERMARK gate and search validate the first two; `guidelines_recs.py` stamps the third, and its one reader is shared by `threshold_sheet.py` and `threshold_draft.py`. The lower-level readers of the first two classes accept the explicit `--allow-untrusted-provenance` escape hatch; `threshold_sheet.py` reuses it for recommendation records, while `threshold_draft.py` deliberately takes none. Normal runs and the pre-commit hook do not pass it. Recommendation-record boundaries are named in `guidelines_recs.DECLARED_LIMITS`.

**Keyword search rather than embeddings, and that was decided rather than defaulted into.** A full-text hit is a literal string on a literal page, checkable in one jump. An embedding hit is a similarity score, and in a repo where `ANCHOR` means *quote the text or it is not a code*, similarity is the wrong currency. Nine societies with overlapping scope spanning 2009 to 2026 means a fuzzy match can return the right concept from the wrong society, wrong year or wrong population **with a citation attached**, and more documents makes that likelier rather than less.

**What that costs, measured rather than argued.** `130-139 mmHg` returns nothing. `130-139 mm Hg` returns the AHA/ACC 2025 hypertension guideline and KDIGO 2021, because the page writes the unit with a space. The tool cannot bridge that and does not pretend to — the agent knows the synonyms and fires both, which is why `guidelines_search.py` takes several queries in one run. A query is a **phrase** by default; `--fts` opts into FTS5's own `OR`, `NEAR` and `term*`.

**The text-directory contract is written down in the builder's docstring, and #80 met it.** One layout: one `.txt` per document, form feeds between pages, `manifest.json` keyed by `doc_id`. It used to read a second layout — per-page files at `<text-dir>/<doc-id>/page-0007.txt` — which existed only because no producer had landed. **Deleting it removed a whole class of ambiguity along with the branch:** an all-digit stem read as a page number collapses `USPSTF/2021.txt` and `USPSTF/2022.txt` into one document called `USPSTF` carrying pages 2021 and 2022, two documents lost and two citations invented with nothing downstream able to tell. That was a live bug, fixed by requiring a `page` prefix; with one layout there are no page files and the question cannot be asked.

**The database is written outside every checkout, and there is a guard rather than a convention.** It defaults to `<parent of the main checkout>/guidelines-index/guidelines.sqlite` — `C:\codeing\guidelines-index\` here, beside the sources — overridable with `CLINICAL_GUIDELINES_INDEX` or a positional argument. `repo_root.ensure_outside_checkout` refuses any target inside **any** git checkout, which since #176 is one rule in one place rather than the weaker of three — it used to compare against the main checkout and the worktree you are standing in, and a *sibling* worktree was outside its vocabulary. The default still has to be resolved carefully for a separate reason: `Path(__file__).parent.parent` is the *worktree*, so defaulting relative to it would drop the index under `.claude/worktrees/` while reading as outside the repo. The tools are committed and the index is not. This is deliberately **not** the `icd10cm-2026.sqlite` arrangement, and [#87](https://github.com/mshamblin5150-code/clinical-skills/issues/87) — blocked — is where that gets revisited.

180 documents, 7,749 pages, **39,343,271 characters**, **61,526,016 bytes** — re-derived 2026-08-30 from the content-addressed extraction and index carrying #100's margin rule, #178's space bar and #172's operator repair.

**For half a day it was two figures for one artifact, and that is worth keeping.** #178 changed the extractor and deliberately did not re-run it, so the published figures were true of a throwaway rebuild and false of the file every consumer actually reads — which is neither staleness, nor a merge, nor a unit ambiguity, but **a figure that is correct about a measurement and wrong about the artifact**, stable rather than decaying, so no mtime or commit signal fires on it. It is now closed by rebuilding rather than by disclosure. [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180) carries the shape; the rule it argues for is that **a change to the extractor is not finished until the artifact it feeds is rebuilt**, because the alternative is a correct sentence a reader cannot act on.

**Re-derive those by running the command, not by reading the directory, and that stopped being a nicety on 2026-08-19.** `C:/codeing/guidelines-text` is a gitignored build outside every checkout, and **several live worktrees write it with no lock**. While #172 was being reviewed it was overwritten three times by another branch's extractor, twice inside twenty minutes and once twelve minutes *after* this branch had rebuilt it — so three separate review agents read the directory, found figures that matched no commit, and correctly reported the published ones as un-re-derivable. They were reading another branch's build. **The figures here were taken against `guidelines-text-172`, a branch-private output**, because a measurement nobody else can overwrite is the only kind worth publishing; the shared directory holds whichever branch ran last. That is [#184](https://github.com/mshamblin5150-code/clinical-skills/issues/184)'s mechanism caught live rather than reconstructed, and the manifest carries no producing-commit stamp, so nothing but a missing field made it detectable at all.

**The two paragraphs above do not disagree, and the seam between them is the rule.** #178's is about *finishing* — the artifact a consumer reads gets rebuilt, or the figure is correct about a measurement and wrong about the artifact. This one is about *measuring* — take the number somewhere nobody else can overwrite it mid-run. So the default-path build is rebuilt when a change to the extractor lands on `main`, and the figure published beside it is read off a private one. Doing it the other way round is what produced four contradictory readings of one path in twenty minutes.
**The size is in bytes because stating it in "MB" is how the last two figures here went wrong.** That file is 61.42 MB counted in millions and 58.57 MiB counted in 1024s, and **both numbers have been published in this repo for the same file** — 61.4 in this paragraph and 58.6 in #83's closing comment. Neither was a measurement error and the file never changed. A byte count cannot be read in two conventions, so it is what goes here. **Two independent sweeps caught this within a day of each other**, on #83's branch and on #100's, which says the unit is a genuine trap here rather than one person's slip.

**Four earlier figure sets are retired, and the reasons differ.** 40.7 M characters and 64.7 MB, measured 2026-08-12 against a throwaway extraction written because #80 had not landed — provisional, and retired when #80 landed. Then 39.8 M and 60.8 MB, measured 2026-08-13 against the `pypdf` extractor — **correct when taken and retired because the reader changed**, not because it was wrong. Then 39,305,877 characters, measured after #83 moved the extractor to PyMuPDF, and retired the same day when #100's margin rule stripped a further 32,995 on top of it. Then 39,270,212 and 61,415,424 bytes, measured 2026-08-16 — **correct when taken and retired because the extractor changed**, which is the same reason as the second set and not a defect in either.

**Whether the index grew or shrank across the reader change is not known, and the sentence that said it grew was withdrawn rather than corrected.** It read *"60.8 MB to 61.4 MB, while stripping 400 KB more boilerplate"*, and offered a mechanism: recovering the spaces `get_text()` loses turns glued runs into real words, so the term count rises faster than stripping cuts it. **The comparison was between a figure counted in 1024s and one counted in millions** — 58.57 MiB against 61.42 MB, the same 61,415,424 bytes — and the `pypdf` index those 60.8 were measured from no longer exists, so its convention cannot be checked either. The mechanism may well be real; **it was reasoned backwards from a difference that may be entirely unit**, which is the move this repo does not accept, and it was published here before a sweep caught it.

**Two character counts in this file disagree on purpose, and neither is wrong.** `guidelines_extract.py` reports 39,480,071 and this reports 39,343,271. They measure different stages of the same corpus, and the gap reconciles exactly — every row below is a measurement, and the last one equals `meta.characters` in the built database:

| | |
| --- | --- |
| extractor `chars` — line contents, **before** stripping | 39,480,071 |
| less `chars_stripped`, both rules together | −964,773 |
| plus the newline written between every line | +827,973 |
| plus the form feed written between pages (7,749 pages − 180 documents) | +7,569 |
| = characters in the `.txt` files on disk | 39,350,840 |
| less those same form feeds, which the indexer splits on and does not store | −7,569 |
| **= what the indexer counts** | **39,343,271** |

**Every row moved twice in one day, on two branches that never saw each other, and the table was re-derived whole rather than patched** — which is #178's rule and the only safe way to edit it. #178 moved the top row by 2,809 and `chars_stripped` by 9,277 in the opposite direction; #172 then moved the top row again, and **moved the newline row down**, which is the one movement that has to be explained rather than recorded. That repair is 1:1 on most of its slots and changes no count at all; the rest were characters `normalize` used to **delete**, so recovering them adds. Two of those were U+001E, which `str.splitlines()` treats as a line boundary — so repairing them welded two lines back into one and removed a newline each. **A table that only added up would have hidden a row moving against the others.**
**This table has been published not balancing twice, in two different ways, and both are worth more than the arithmetic.**

**Its figures went stale in-branch.** It read 921,093 / +829,381 / 39,305,877, taken at roughly 14:00 on 2026-08-16 — and the reader was fixed twice after that, at 14:06 and 14:36, with the corpus re-extracted and reindexed at 15:21. The figures were correct when written and stale ninety minutes later, in the same branch, because **a measurement's expiry date is the next commit to the thing it measures.** `chars` did not move, which is exactly why nothing looked wrong: it is counted before stripping and so is blind to a change in the stripping rule.

**And it was missing a row the whole time.** The form feed is written into the files and then split back off, so it has to appear twice; with only the subtraction, `= characters in the .txt files on disk` sat 7,554 above what the rows above it summed to, while the paragraph beneath claimed the chain reconciled exactly. **The structure built so two figures could check each other did not check them**, through every rewrite above, because nobody added the column up. Found by review on #100's branch.

**The obvious explanation for the gap between the two figures is wrong, and it is wrong in a way that looks right.** It is not line separators: it is the stripped boilerplate *minus* the newlines, because the extractor's figure is pre-strip and the indexer's is post-strip. The form feeds net out. Subtracting one figure from the other and naming the remainder is exactly the move this repo does not accept.

**The remainder is deliberately not stated here any more, and losing it is the repair rather than a cost.** This sentence carried it as a literal — **127,377** — which is a figure *derived* from two others, so it went stale the moment either moved and no row of the table above it could notice. #178 moved both, rebuilt the table whole so it would balance, wrote a paragraph saying every row had moved, and left this number holding the old subtraction one line below. The suite stayed green and the table still reconciled, because **the structure built so two figures could check each other does not check the sentence that interprets it.** Found by a sweep subagent, 2026-08-19; [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) at the shortest range it has been caught at, inside the change that cites #143 twice. The sentence's own thesis is that naming the remainder is the move this repo does not accept, so not naming it is the form that agrees with itself.

**The four manifest fields arrive intact**, checked against the built index rather than assumed: the three class counts the extractor printed, unchanged, 147 of 180 with a title, and no document missing a society — re-derived 2026-08-30 after [#185](https://github.com/mshamblin5150-code/clinical-skills/issues/185). **The counts themselves are *Guideline text extraction*'s to state**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms; the claim here is that the handoff moved them without loss, and restating them is what would let the two go quietly out of step. `--class web-capture shingles` returns only the ACIP captures, which is the entire reason that column exists.

**A `--class` value no document carries is exit 2 rather than a reported zero, and that is #185's own defect answered at the flag.** The vocabularies are one set now, so what is left to reach is a typo and an index built before the reconciliation; neither is a finding about the corpus, and 1 would say both were.

**`--society` had the identical shape and kept it for one ticket** — [#271](https://github.com/mshamblin5150-code/clinical-skills/issues/271), landed 2026-08-19. #185's subject was the two `class` vocabularies and widening the fix to a second flag in the same commit would have been scope the ruling did not cover, so it was left, **said out loud in this paragraph, and filed** — which is what made it a ticket rather than a thing to be rediscovered. Both flags are guarded by one table now; **the decision, the discriminator and the ceiling are on `guidelines_search.FILTERS` and `index_values` and are deliberately not restated here**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s and [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s terms — a first draft of this section carried each of them in three and four places at once, where a prose edit to any one copy fails nothing, and both axes of `/code-review` said so.

**What is worth keeping here is the shape of the near-miss, because it is the argument for the table and no test states it.** The ticket asked whether the guard belongs per-flag or in one table of `(flag, column)` pairs and leaned toward a copy, on the ground that #253's cost is two copies of a *rule* while two copies of a *shape* are not that. **The two are not copies at all** — one column is `NOT NULL` and the other is not — and the naive copy fails in the worst available direction: it exits **1** through [#150](https://github.com/mshamblin5150-code/clinical-skills/issues/150)'s back door, on the one flag whose entire bug is a wrong 1. **And it would have shipped green**, because no document in the corpus has ever carried the null — the trap is in `discover`'s own rule rather than in today's corpus, so every command a reviewer could have run would have agreed with it. Found by building a two-document corpus and measuring, before the guard was written rather than after.

**The completeness property is a floor and was written as a guarantee first, which is this file's own recurring shape.** `tools/test_guidelines.py`'s `EveryFilterHasAVocabularyGuard` reads the filtered columns off **`search`'s own `WHERE` clauses by AST** and asserts they are exactly `FILTERS` — `test_console_codec.py`'s instrument for its reason, with a live-instrument assertion on `test_build_artifacts_ignored.py`'s precedent, and every mutation driven red before it was believed. **It matches one SQL shape.** A range filter, an `IN`, an unaliased column and a named parameter all pass it unseen, so *a third filter cannot arrive unguarded* was a notch stronger than the check — the identical overstatement `test_ls_files_coverage.py` records being priced the same way, arriving in the same sentence position two tickets later. The honest form is a floor on the shapes in the file, the code says so beside the claim, and **`/code-review` caught it rather than a check** — nothing here fails when a docstring overstates itself.

**A missing index is not zero hits, and the exit status says which.** 0 for hits, 1 for a genuine zero, and 2 for every way of not having searched — no index, a file that is not one, one built by another schema version, a query that would not parse, or a `--class` or `--society` value no document in the index carries. An index that had quietly failed to build would otherwise answer every clinical question with silence and look like a settled negative.

Its output is guideline text, so nothing here is PHI and standing rule 1 is not in play — but it *is* a society's copyrighted expression. Paste a line into a ticket, never a page.

Covered by `tools/test_guidelines.py` — one file for the pair, the way `tools/test_icd10.py` covers its builder and reader together — which builds a throwaway text directory and a throwaway index in a temp directory the way `tools/test_skills_mirror.py` builds throwaway checkouts. It never reads the real corpus or the real index: one is a copyrighted PDF corpus outside the repo, the other is a build artifact that may not exist on the machine running the tests.

### Recommendation extraction

The recommendation sweep and reader comparison use the shared source walk.
Each prints `links not entered`, including zero, and exits 2 for a subfolder
it cannot list. Links are excluded without changing the command's status.

The index finds a page. This reads a guideline's **recommendations** into machine-readable records, and it is [#83](https://github.com/mshamblin5150-code/clinical-skills/issues/83) gate 2's input.

```bash
python tools/guidelines_recs.py <pdf> [--json <path>] [--show]
```

**It exists because one measurement falsified the ticket's own premise.** #83 ruled that a recommendation count could only ever be a bound — *"it over-counts by nature, the way `HEDGE` does in `corpus_census.py`"* — and that was reasoned from a flattened text stream, where the `COR` token appears 68 times in that document. Read the **ruled tables** instead and the AHA/ACC 2025 hypertension guideline yields **103 numbered recommendations, with zero rows whose Class-of-Recommendation cell fails to parse**, and 103 unique identifiers. Measured 2026-08-16, **re-derived 2026-08-16** from the PDF by a second reader. **An exact count can be enforced and a bound cannot**, so this distinction is what decides whether a gate may refuse a commit.

**The table figure beside it was wrong in both places it was written, and the recommendation count was not.** This paragraph and `reference/thresholds/hypertension.md` both said *33 tables*; the tool prints **27**, and 27 itself counts two `(Continued)` continuations as tables, so the guideline presents **25**. 33 is the number of `Recommendations for` heading *occurrences* in the extracted text, which counts a header reprinted after a page break again. Nothing rested on it — coverage keys on `rec_id`, and 53 cited plus 50 scoped out still reconciles to 103 exactly — which is precisely why it survived two files and a review: **[#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s shape is a figure nobody's gate re-derives**, and the fix is to state the one the tool prints and name what it is not. *(This sentence cited #94 and #96 when it was written, which are allergy-slot rulings — the miscitation `2525118` had removed from three places in this file one commit earlier, reintroduced by the session fixing a stale figure. #165 predicted exactly that: the wrong citation is the one a new sentence copies.)*

**Two modes, and the whole honesty of the module is telling them apart.** `exact` is a structured or curated table where each recognized row is one recommendation and the class comes from a cell rather than a guess; gate 2 may **refuse** on one. `bound` is a marker matched in running text — KDIGO's `Recommendation 3.1.1` and `Practice Point`, and since #173 IDSA's GRADE parenthetical — which also hits tables of contents and cross references and **another society's** recommendation quoted in passing, so it **over-reports** and is labeled as one; gate 2 may only **warn**. **No source is silently promoted**: a document with no ruled table comes back `bound` even when the marker count looks tidy, because what makes a count exact is the table structure and not the tidiness of the answer. The recognition boundaries are named in `guidelines_recs.DECLARED_LIMITS` rather than copied here.

**Since [#173](https://github.com/mshamblin5150-code/clinical-skills/issues/173) an `exact` count arrives two ways, so the mode alone no longer says where a number came from and `counted_from` does** — `ruled-table` is a `COR | LOE` table in the document, `curated-table` is [reference/guidelines-uspstf.md](reference/guidelines-uspstf.md), and `text-marker` is the bound. **The corpus-wide figure for the three is stated once, in [reference/thresholds/README.md](reference/thresholds/README.md)**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: it is a count over an out-of-repo corpus that nothing committed re-derives, and it has already moved three times.

**The curated limb is the only place the count is not read out of the document in front of it, and that is what the verification is for.** An AHA/ACC record cannot be stale — it is read out of the PDF as it is opened. A curated record is read out of a committed file built from a corpus that may since have moved, which is the one objection `exact` does not otherwise have to meet, so **every row is checked to be on the page it cites** and a document whose rows do not check comes back as *not scanned* rather than counted short. A record that quietly dropped its unverifiable rows would weaken the omission gate in exactly the direction that gate exists to cover. **That check is what earns the word**, and it is the answer to #173's own prohibition: *do not promote a document to exact that is not read out of a ruled table.*

**The check needed one thing nobody predicted, and the two rows it fixed are the argument for measuring rather than asserting.** Comparing letters and digits alone verifies 141 of the 143 curated rows; the two that fail do so on a **typographic ligature** — the page sets `deficiency` with one code point and the table spells it out, so stripping non-ASCII without folding first turns it into `deciency`. NFKC folding takes it to 143. Measured 2026-08-19, and the figure lives in `fold`'s own docstring rather than here.

**The curated table is read once per process, and the stamp and the rows read it at two different moments** — [ADR 0128](docs/adr/0128-a-read-once-cache-of-a-committed-reference-file-gets-a-public-reset-and-a-declared-limit-and-the-pattern-is-not-generalized.md), on [#883](https://github.com/mshamblin5150-code/clinical-skills/issues/883). `curated_rows_for` parses `reference/guidelines-uspstf.md` on its first call and holds that parse; `_record` hashes the same file off disk at write time to stamp the record's trust floor. So a record's identity is computed from bytes its contents need not have come from. **It is a latent shape rather than a live defect and the ticket exists to keep it read that way**: `uspstf_table.py` writes that file and does not import this module, so no process both writes it and reads the cache, and the join is the thing to check on the day this is revisited — never the shape. `reset_curated_cache()` is the public seam; a settable accessor was declined because it would let a caller certify a trust-floor file its rows never came from. What a run therefore does not establish is a row in `guidelines_recs.DECLARED_LIMITS` and is deliberately not restated here.

**A second process-lifetime cache of a committed `reference/` file exists and the ruling deliberately does not reach it.** `cdc_percentile.load_chart` caches the CDC BMI table under an unbounded `lru_cache`; those two are the only such caches in `tools/`. Nothing in this repository writes that CSV and it is in no trust floor, so the join that makes the first one worth a limit is absent — and its `cache_clear` comes free from the decorator, so a stated pattern would be satisfied there by accident rather than by anyone adopting it. The comparison is ADR 0128's to carry.

**And the curated table is consulted first, ahead of both readings of the PDF**, on a case that is in the corpus rather than imagined: a USPSTF statement quotes the American College of Physicians' recommendation in GRADE terms, so running the markers first would answer a curated 90-document society with a bound of 1 and call that a scan.

**What the IDSA limb costs is that a marker is a marker wherever it is written**, and the cost is one document. The GOLD report states a single recommendation in GRADE prose, so it moves from *nothing counted* to a bound of one in a document holding hundreds — a true statement about markers and a poor description of the document. It is a bound, the module says a bound must not be read as a count, and **no threshold on the number would be anything but invented**, which is [#97](https://github.com/mshamblin5150-code/clinical-skills/issues/97)'s objection holding where it was not answered.

**Both the caption and the header are required**, and neither alone is enough. The caption alone matches a continuation table's repeated heading; the header alone appears in the front-matter legend explaining what the classes mean. And the caption is read **only to the end of its first rendered line** — AHA/ACC sets a sentence under it inside the same merged cell, which the first version welded into every identifier a reader has to type.

Its output is guideline text, so standing rule 1 is not in play — but a recommendation is the society's own **expression**. Stdout prints counts and identifiers only, `--show` prints a preview, and the JSON is refused anywhere inside a git checkout on `guidelines_index.py`'s terms. **The USPSTF half is federal work and public domain**, which is why its statements may sit in `reference/guidelines-uspstf.md` at all; the restraint above is uniform anyway, because the module does not branch on which society it read.

Covered by `tools/test_guidelines_recs.py`, which builds synthetic tables in that file and **opens no PDF** — the precedence tests install a stub under the name `extract` imports, so they run identically on a machine with PyMuPDF and one without. **Two things it does read from the tree, and both are there because a synthetic test cannot see them**: the committed curated table, which this parser refusing would be a 90-document coverage hole every synthetic test stayed green over, and `curated_rows_for` with nothing stubbed, since every other test replaces the cache and the whole limb could otherwise be wired to a file that does not exist. **No count of rows or documents is asserted there** — those are pinned against the artifact in `tools/test_guideline_sheets.py`, and a second copy is #143.

### Blind practice evidence and ledger

The [blind-practice skill](skills/blind-practice/SKILL.md) routes authorized unkeyed batches to
`tools/blind_practice.py`. Its `run` and `resume` commands save one outcome per item in a private
SQLite ledger. `report`, `review`, and `history` read saved outcomes without starting inference.
`score` opens the learner's separate key only after the batch has no pending items.
`tools/practice_solver.py` can read one item and evidence packet from standard input for diagnosis.
Its JSON status distinguishes an accepted answer from an unresolved decision even when the command
can report either successfully.

`tools/practice_opencode.py --paste` stages the batch in a fresh local OpenCode session. The bridge
also supports reading an exact eligible native session and message. Both routes display the saved
ledger from the terminal under the same batch contract.

`tools/practice_evidence_snapshot.py --refresh-public` refreshes selected USPSTF passages in a
local cache. `tools/practice_cdc_sources.py` installs selected CDC passages in the private default
practice source directory. Both use the practice passage manifest owned by `practice_evidence_snapshot`.
`tools/practice_publisher_lookup.py` captures one explicitly approved CDC or USPSTF document on a default
evidence miss, up to three distinct publisher requests per batch. The transport receives only a fixed URL,
and the private lookup cache retains edition, observation date, approved sections, and digests for offline replay.
The extracted guideline corpus has a separate manifest owned by `guidelines_manifest`. The
[practice evidence guide](reference/blind-practice-sources.md) records publisher access and source setup.

The command and evidence boundaries are in `blind_practice.DECLARED_LIMITS`,
`practice_evidence.DECLARED_LIMITS`, `practice_evidence_snapshot.DECLARED_LIMITS`,
`practice_cdc_sources.DECLARED_LIMITS`, and `practice_opencode.DECLARED_LIMITS`.

### UpToDate evidence store

The live drug route retains rendered title/article/version HTML after every adult and
pediatric Expand All; `ingest --drug-page --read-on` validates indication bodies and
files sections with title, version and read date. `report` counts drug pages past one
year. `uptodate_store.DECLARED_LIMITS` owns absorbed-page recognition and the live-copy
boundary. `outbound_search` requires query readback on live and failed outcomes,
records mismatches, and validates each failure reason's evidence. Every puller receives
`skills/_shared/reference/uptodate-pull.md` word for word.

The sweep reports links not entered on every run. An unreadable subdirectory joins
its unread count and exits 2. The shared walk's boundary belongs to `tree_walk.DECLARED_LIMITS`.

`tools/outbound_search.py check <query> --run <directory> --search-id <id>` is the
real-encounter pretyping boundary; `pull` links each live pull to a passed search. Exit 2
refuses the action, and exit 0 records it. The owning workflow is
[clinical-note's UpToDate route](skills/clinical-note/SKILL.md#uptodate-at-the-gaps);
the command's complete ceiling belongs to `outbound_search.DECLARED_LIMITS`.
Both note and shift submission graders read those private records. Store ingest's
`--supersedes <prior-dump-id>` retires only shared topic titles from current searches and
evidence joins while retaining every source for historical citations.

`tools/uptodate_store.py` owns the account-level `scratch/uptodate/` store. `ingest` copies one
deliberately named dump, writes its per-dump manifest, and rebuilds the SQLite FTS5 index; `search`
queries literal topic text; `sweep` counts topic-shaped material outside the store and writes
nothing. The manifest population is what widens `research_ledger.py`'s UpToDate membership join
across courses. Material merely found by the sweep gains no citation entitlement.

At dump intake the skill asks whether a separate reference list was supplied. `--references`
retains that file and its digest beside the dump for the primary-source join ADR 0132 defers; an
absent list records nothing and no current command claims the deferred join. Ingest coverage uses
the widest of author-masthead, publisher-review, and last-update marker counts and refuses when the
three populations disagree. A topic carrying none of those markers remains outside that floor,
which the command says beside its report.

The empty-index/search-miss distinction and sweep's missing-root, empty-root, text-read, and
digest-read boundaries are driven as public commands in `tools/test_uptodate_store.py`.

Published restatements live under `reference/uptodate/`, whose README owns the file format and
verbatim cap. `tools/uptodate_sheet.py --all` grades required metadata against the private source,
the APA year against the topic's last-update line, the currency stamp, retrieval chronology, the
resolved UpToDate URL, the declared selection basis, body length, and counted exact-language share.
Faithfulness remains the reading named in `uptodate_sheet.DECLARED_LIMITS`.

The pre-commit hook runs that grader only when a topic sheet is staged; the directory README does
not trigger it. This local-only gate is the sixth refuser. CI has no private dump or manifest and
therefore cannot represent the same check. `research_ledger.py` reads
`UPTODATE-RECENCY-WINDOW-YEARS` from the signed bar and waives an expired publisher-review month
only when the profile explicitly says `UPTODATE-ACCOUNT: no`.

Covered by `tools/test_uptodate_store.py`, `tools/test_uptodate_sheet.py`,
`tools/test_uptodate_workflow.py`, and the accumulated-membership and currency tests in
`tools/test_research_ledger.py`.

### Threshold sheets

The distilled artifact the whole #80 series is for, and the gates that keep it honest — [#83](https://github.com/mshamblin5150-code/clinical-skills/issues/83). Per topic, the decision points only. `reference/thresholds/` holds the sheets and [its README](reference/thresholds/README.md) holds the format; `tools/threshold_sheet.py` grades them.

```bash
python tools/threshold_sheet.py --all
```

The pre-commit hook grades each staged clinical sheet, excluding `README.md`, `coverage.md`,
and `subjects.md`. Staging `reference/guidelines-catalog.md` runs every sheet once instead,
even when sheets are staged too. Both invocations pass `--allow-stale-build`: untrusted recommendation or
extraction provenance alone keeps its `NOT RUN` lines but does not refuse the commit.
Unreadable sheets, catalog or scope failures, unreadable records, invalid second reads, and
findings still refuse. The ordinary command and CI retain their exit status. A completed
`guidelines_build.py` build prints the full gate report against its published aliases without
changing the build's exit status. Producer verdicts and the extraction manifest are reused
within the gate run; no disk or build cache is involved.

**`reference/thresholds/hypertension.md` was the first, and the directory now records its corpus denominator in `reference/thresholds/coverage.md`.** The sheet has 74 rows from the AHA/ACC 2025 hypertension guideline, citing 53 of its 103 recommendations, with the other 50 scoped out by identifier — 103 accounted for exactly. A registry row in state `unread` is not a negative finding about a guideline.

**The population column is load-bearing and it came from the clinician rather than from the corpus.** A draft of this called KDIGO's `SBP <120` and AHA/ACC's `<130/80` a cross-society contradiction; they are not, because KDIGO's is CKD-only. So a conflict is keyed on **quantity and population together**, the key is drawn from a fixed vocabulary the sheet declares, and the guideline's own wording sits beside it — a machine can only compare strings, and a mis-keyed row is a wrong *word* a reader can see rather than a silent miss. Checking ADA 2026 afterwards found it **agrees** with AHA/ACC at `<130/80`: once population is respected the contradiction the ticket predicted mostly evaporates.

**Citation resolution is two tiers, which is the whole answer to what happens when the sources are absent.** Tier 1 needs nothing and runs everywhere: the number in a row's value must appear in that row's snippet. Tier 2 needs the source PDFs and checks the snippet is on the cited page. **There is no machine on which citation checking drops to zero**, tier 2 skipping prints a banner that survives `--quiet`, and the sheet itself records the date tier 2 last really ran — so the artifact says so and not only the console. That is `phi_scan.py`'s corpus-layer hole, answered rather than repeated.

**Gate 3 was wrong first, and it was found by pointing it at the real sheet.** It matched a sanity bound by substring against the row's *quantity name* and graded every number in the value against it; on the first real sheet that produced ten failures and **all ten were correct rows** — the `2` in `kg/m2`, `>=7 days` in a row whose name contains `bp`, `15% in 24 h`, `within 30 to 60 min`. Bounds are keyed on the **unit** now. Both of `block_scan.py`'s parser bugs were found the same way, and the synthetic tests came afterwards.

**Gates 4 and 5 landed on [#174](https://github.com/mshamblin5150-code/clinical-skills/issues/174), and each one is half a mechanism on purpose.** #83 listed five under *Independent, worth building* and built three. **WATERMARK** refuses a row carrying a string #80 stripped as page-repeated text; the `RENDERED:` marker had been shipping the *declaration* half since #83, and #296 later ruled that declaration an audit claim that the page was rendered and read. **SECOND READ** is `--brief --span` and `--second-read`: a work order naming one document, span and page range and nothing else from the sheet, a reader who has not seen the sheet, and a diff. **This module deliberately cannot perform that read** — a record it produced would be the same code over the same page, which its own docstring calls worthless by name.

**The discrimination in gate 4 is measured and has no constant in it, which is the transferable part.** A stripped string is a usable probe only where it does **not** otherwise occur in the document's own extracted body — because a string the extractor removes in one place and keeps in another proves nothing by appearing in a snippet. Two heuristics were tried against the corpus first and both fail: no length or letter-run cut point separates `JAMA`, a running head on many AHA/ACC files that their bodies also state, from `Jones et al`, which is the same shape and is the welded head the gate exists to find — while also keeping a document's own title out and a bare `S37` folio out. **`SPACE_ADVANCE_FRACTION`'s lesson is that naming a value at an edge is how a constant goes wrong; here the answer is that there is no value to name.** **Every count behind that sentence lives on `usable_probes`, and how many documents have no usable probe at all lives in [reference/thresholds/README.md](reference/thresholds/README.md) beside the command that re-derives it — neither is restated here.** A first draft of this paragraph published both in three files each, one of them inside a clause asserting the figure was stated once, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the change that cites #143 and was caught by grepping the tree rather than by anything that fails.

**Gate 5 refuses on a disagreement and prints its caveat on a clean run, and the distinction is the whole ruling.** #83's caveat — same model, same PDF, same mangling, same wrong answer — says the *pass* is cheap. It does not say the *fail* is, because correlation does not manufacture a disagreement. So the smoke-test line prints every time gate 5 runs, which is the only run anybody could mistake for proof. **The first version refused a citation the read had never covered**, and pointing it at the committed sheet is what showed that up: a read of three pages produced sixty-odd confident refusals about pages nobody had opened — #153's shape with the sign flipped, and how a gate gets learned around. `block_scan.py`'s and gate 3's lesson a third time: both of those were found against a real artifact and neither by a fixture.

**An absent extracted corpus is a banner and not a refusal**, on tier 2's terms rather than COVERAGE's. Making it exit 2 would add a second reason the pre-commit hook turns away someone fixing a prose typo, which the README already names as a cost landing on people who have done nothing wrong.

**A gate 4 finding refuses until a working agent checks the rendered page, ruled by the clinician on #296.** The agent, rather than the clinician, renders the cited page and confirms that the label and value belong together. `RENDERED:` records that visual confirmation; an incorrect or ambiguous row remains refusing until it is corrected. The marker also exempts the row from citation tier 2, so it is an audit claim that the rendered page was actually inspected rather than a way to silence the gate without doing the read.

**And the first correction overstated the cost of the thing it was deferring, which is the finding worth more than either.** It said a gate-4 refusal would be *"the third thing in this repo that can refuse a commit"*, in four files. `tools/hooks/pre-commit` already calls `threshold_sheet.py` **the second thing in this repo that can refuse a commit**, invoked once under one staging condition — so a refusal here adds no tool, no invocation and no exit path, only another **reason** an existing refuser exits non-zero. One figure copied into four files inside a change whose prose cites #143 twice, and it was load-bearing: an inflated cost was a stated ground for deferring. Found by the tracker sweep on [#111](https://github.com/mshamblin5150-code/clinical-skills/issues/111), not by anything that fails. [#296](https://github.com/mshamblin5150-code/clinical-skills/issues/296) records the clinician's ruling; the finding, its remedy and its count were already built, so the implementation changes only the finding's route and exit status.

**What no gate here reaches is written in the README and in the module docstring, the same day they were built.** The largest, and it is now narrowed rather than closed: **a sheet whose numbers are all real and all filed under the wrong heading passes every *automatic* gate in the directory.** Gate 5 sets the row's own heading beside an independent reader's description of what the number was about and **grades neither**, because comparing two free-text descriptions is a reading. So a green gate 5 is not a read pairing list, and the hole closes only where somebody runs a second read and looks at the pairs.

### Threshold coverage registry

The sheets above are the artifact. This is the **denominator** — one row per catalog topic, so a
topic nobody has read is visible as unread rather than absent.

```bash
python tools/threshold_coverage.py
```

**It drafts or audits `reference/thresholds/coverage.md`**, whose states are
`threshold_coverage.STATES`. The registry is the answer to the question a directory of sheets cannot
answer: *which topics have been looked at*. A row in state `unread` is not a negative finding about a
guideline — it is the registry doing its job.

Schema `threshold-coverage/3` also requires `subject` between `topic` and `state`.
Its legal values are `?`, one catalog topic, or a comma-separated list of catalog topics;
each elected subject must be carried by its own topic row. `--draft` emits `?`, which is an
unruled value rather than a blank or an implicit singleton.

**It can refuse a commit.** Since #429 the pre-commit hook runs it when the catalog, the registry or
a threshold sheet is staged, and it refuses a missing or duplicate topic, an unrecorded state, or an
orphaned sheet. Its membership and staging condition are recorded in `tools/hooks/pre-commit`,
which holds the current inventory of checks that can turn a commit away.

**Exit status** — 0, 1 for a registry finding, 2 for every way of not having audited.

Covered by `tools/test_threshold_coverage.py`.

### Threshold subject ledger

`reference/thresholds/subjects.md` is the committed evidence ledger for multi-member
clinical-subject groups in `coverage.md`. Each record names the elected catalog topic, every member,
the evidence for each member, why the name was elected, the independent refuting finding, and the
date. One catalog topic may belong to several records; membership is maximal-clique membership and
never a connected-component inference.

```bash
python tools/subject_ledger.py
```

The command derives its expected groups from the registry column, grades the exact two-way bind,
and reports `ruled cells / catalog cells`. An empty ledger is clean when the column contains no
multi-member group. Exit 0 is clean, 1 is a record-shape or bind finding, and 2 means an input could
not be read. The pre-commit hook runs it when either `coverage.md` or `subjects.md` is staged.

Covered by `tools/test_subject_ledger.py`.

### Threshold sheet drafting

The coverage registry says which topic to read next. This prints the skeleton for one.

```bash
python tools/threshold_draft.py <a catalog topic>
```

**It never writes a sheet, and that is the whole design.** The committed Markdown stays curated
source of truth; this lifts the machine-settleable citation cells out of the recommendation records
and prints them to stdout. A person places them.

**A bound source deliberately drafts blank snippets, and the non-zero result that follows is the
workflow rather than a broken draft.** `threshold_sheet.py`'s structure gate then refuses every row
until a reader fills those cells from the rendered source pages — which is the two-tier arrangement
that section already describes, arriving at the point where the sheet is created rather than where it
is graded.

**The two former alias jobs now read the registry.** `artifact` supplies the one-way sheet-name to
catalog-topic join used for seeding; `subject` supplies the report-only clinical-subject near-miss
key. An unreadable registry exits 2 and names `python tools/threshold_coverage.py` as the remedy, and
an unruled `?` topic says so in the existing bound sentence rather than making an empty list look
complete.

**Exit status** — 0 for a printed skeleton, 2 for every way of not having drafted one. **There is no
1**, because a draft has no *found nothing* to report.

Covered by `tools/test_threshold_draft.py`.

### USPSTF interval reach

The table above derives `interval` from one recommendation statement per document. This measures
what that choice does not read, and it exists because
[ADR 0028](docs/adr/0028-the-uspstf-interval-derivation-reaches-one-sentence-and-that-reach-is-ruled-permanent.md) ruled
the reach permanent rather than provisional.

```bash
python tools/uspstf_interval_reach.py
```

**Maintainer-only, counts only, and no source text crosses the command boundary** — the guideline
corpus stays outside the repository, so this reports integers about documents it may not quote.

**Its narrow reads are declined discriminators rather than candidate parsers.** Their false positives
are part of ADR 0028's ruling, and they live here so that a corpus refresh or a change to
`uspstf_table.INTERVAL_PHRASE` re-derives the measurement the ruling rests on instead of leaving it a
dated sentence. That is a limit that recomputes itself, which is the arrangement
[#241](https://github.com/mshamblin5150-code/clinical-skills/issues/241) asks for over a docstring.

**Exit status** — 0 for a completed measurement, 2 for every way of not having measured. There is no
1: nothing here is a finding about a document, only a count.

The target is the `not stated` sentinel exported by `uspstf_table`. The shared-sentinel contract is
pinned in `tools/test_uspstf_derived_cells.py`, and `tools/test_uspstf_interval_reach.py` drives the
zero population and its qualifier through `main`.

Covered by `tools/test_uspstf_interval_reach.py`.

### Build artifacts stay out of the tree, and now there are two nets

Four tools write outside every checkout and they share one guard — [#176](https://github.com/mshamblin5150-code/clinical-skills/issues/176). `.gitignore` now covers the same artifacts by name, and the split of labor is the point: **a guard refuses the write, and the ignore rule only stops the result being committed if a guard is missed.** Neither replaces the other.

```
*-text/
guidelines-index/
recs-*.json
```

**The reason the second net was worth adding is a change of premise rather than a new defect.** In a private repo a mis-typed `--out` was clutter, and #176's *"Not urgent"* was ruled on that footing. Public, the same slip is publication of society-copyrighted page text — and [#212](https://github.com/mshamblin5150-code/clinical-skills/issues/212) established the second half, that it is **unretractable** publication — and `phi_scan` will never flag it because guideline text is not PHI. Re-priced on [#223](https://github.com/mshamblin5150-code/clinical-skills/issues/223), 2026-08-18.

**The consolidation landed on 2026-08-19, and the rule that survived is the `.git`-walk.** `guidelines_index.py`'s guard compared against known roots — this worktree and the clone that owns it — so it missed a **sibling worktree and any other repo nearby**, which under `.claude/worktrees/` is the ordinary shape here rather than an exotic one. It is `repo_root.enclosing_checkout` now, beside the resolver that already answered the other half of the same question, and `repo_root.ensure_outside_checkout` is the raising wrapper. **One exception type, `InsideCheckout`, a `ValueError`** — the three sites raised `SystemExit`, a module-local `InsideRepo` and nothing at all, and a library refusal is the former, with the two command lines converting at their own boundary.

**What could not be shared is the reason, and each caller still states its own.** One is protecting an artifact from being materialized into every worktree, one a society's copyrighted expression under #87, one a list of patient names — so `WHY_OUTSIDE` stays per module and the exception carries the two facts every refusal states. **And the rule took a parameter it could not have had as a single rule**: `name_index.py` writes *inside* a checkout on purpose, under the repo's own `scratch/`, which is gitignored and which `phi_scan`'s path layer refuses a commit from even under `git add -f`. `permitted` is a resolved directory and never a path component, on that module's own narrowing — keyed on the name it would bless somebody else's `~/scratch/` on a coincidence.

**Two guards moved earlier in their `main` while this was being done, and that is a fix rather than a tidy.** Where an artifact lands is a question about the arguments alone: `guidelines_extract` asked it after `require_pymupdf()`, so a machine with no PDF library got the dependency error rather than the placement one, and `guidelines_recs` asked it after reading the document — so a refused run had already spent the expensive half, on a document that is the society's copyrighted expression. **The `recs` reorder changes an exit status and is pinned rather than left to be noticed**: an unusable `--json` now beats an absent PDF, so that pair reports the refusal's 1 rather than the input check's 2. **And the `extract` reorder is invisible on the maintainer's machine**, which has the library — the first version of that claim was checked by nothing, so `require_pymupdf` is stubbed to fail and the refusal asserted through it, with a second test asserting the stub is live.

**Sharing the object is necessary and not sufficient, which is [#218](https://github.com/mshamblin5150-code/clinical-skills/issues/218)'s counter-instance to this ticket applied to the ticket.** When `reference_scan` was made to import `docx_write.REFERENCE_HEADING`, an identity test asserted the two were the same object and passed — and a *behavioral* test driving both then found they still disagreed about where a reference list ends. So `tools/test_write_guards.py` drives all five sites **through their own entry points** and asserts they reach the same verdict about the same paths; reinstating the known-roots rule at one site fails three of its tests, checked by mutation rather than assumed. **A verdict of *not refused* is earned rather than inferred**, which is the same trap one level down: both command lines exit non-zero on the allow path too, so an adapter reading any non-refusal as *allowed* would report the same thing for a run that died before the guard was consulted. Anything unrecognized fails loudly.

**Three divergences survive and all three are intentional rather than discovered.** `name_index` permits `scratch/` where the others refuse it. It also **returns a reason string and raises nothing**, which is the third refusal convention and survived on its own ground — *a refused write is not a refused scan*, so the shortfall it found is still reported beside it. And **the command lines do not agree on the exit status**: the two that convert to `SystemExit` produce 1, and `guidelines_index` lets the refusal reach `main`'s existing `ValueError` handler and returns 2. **#303 ruled on 2026-08-20 that each command keeps its existing status.** The shared guard owns whether a target is refused; the command boundary owns what that refusal means for its run. That distinction already appears in `name_index`, where status 1 reports a completed scan's shortfall, and in the external consumer recorded on #303, where the same library exception reaches an uncaught command boundary as status 1. A single imposed status would erase those run contracts rather than clarify the shared rule.

**The parity instrument is keyed on re-implementation rather than on coverage**, which is what the ticket is about and is the half that is checkable. `TheRuleLivesInOnePlace` AST-walks every non-test module in `tools/` and asserts only `repo_root.py` names the marker a checkout is recognized by — by AST and not by substring, on `test_console_codec.py`'s instrument and for its reason, since every paragraph explaining this rule contains the string the rule is keyed on, this one included. **A predicate over *who needs a guard* was refused**: it would have to guess which tools write, and the tree already shows that judgment is not mechanical — `guidelines_catalog.py` gained 90 lines and correctly stayed guardless, because `--draft` goes to stdout. **What it cannot reach is named rather than left to be discovered**: a marker assembled by indirection, or a guard shelling out to `git rev-parse`, is invisible to a predicate that looks for a literal, so the honest claim is a floor on the shapes in the tree and never *a fifth rule cannot arrive quietly*. That is `test_ls_files_coverage.py`'s ceiling, priced on [#254](https://github.com/mshamblin5150-code/clinical-skills/issues/254) before this inherited it.

**Two figures were deleted rather than updated, and the second was found one step later than the first — which is the finding.** `guidelines_index.py` carried *a 65 MB index* and *there are six live* worktrees in one sentence; the standards axis of `/code-review` caught both, and the repair took [#180](https://github.com/mshamblin5150-code/clinical-skills/issues/180)'s option 5 on each, since nothing in the tree owns either number and the size had already been published in two units for the same bytes. **The same commit then walked past the byte-identical twin** — `guidelines_extract.py`'s docstring said *six* too, in a file that commit modified by 45 lines, while `CLAUDE.md` said twelve and `git worktree list` answered neither. Three values for one count across two files, one repaired and its twin left, which is the *Console codec* section's own recorded shape at a range of one commit. It was caught by the tracker sweep rather than by the review, and by two sweep agents independently — **and then a third agent found a third copy**, in `test_guidelines_extract.py`'s own docstring for the class that covers `default_output`. **Three copies, in the three files that commit had open, found by three different passes.** The transferable part is not that a figure went stale: it is that *each repair was scoped to the file the finding arrived in*, so the review fixed one and the first sweep fixed one, and only a pass that grepped the tree for the claim rather than for the file found the rest. **A figure copied N times needs a search for the claim, and the count of copies is not knowable from any one of them.**

**It answers *where* and deliberately not *whose*, so [#276](https://github.com/mshamblin5150-code/clinical-skills/issues/276) is not foreclosed.** Worktrees race on one shared output path with a fixed name, and that is a concurrency question about which directory a given worktree should own. Nothing here constrains it: the defaults stayed with the tools that own them, and a per-worktree output root is a change to a default rather than to this rule.

**`voice_corpus.py` joined them on #388** — a mined record is the clinician's own writing out of a corpus carrying patient material, so it takes `name_index.py`'s reason-string convention and its `scratch/` permission, and **two sites permit `scratch/` now rather than one**. It arrived as a fifth writer while `test_write_guards.py` still described four, and the standards axis of `/code-review` caught it before the merge rather than after. **The one candidate site that deliberately has no guard is a ruling rather than an absence**, which is what the ticket's first comment asked for: *an absent guard is easy to read as an oversight when it is a choice.* `threshold_sheet.py` only ever **reads** a `recs-<key>.json`, and a write guard refuses a write — guarding the read would refuse a record that already exists, which prevents nothing, since whatever put it there was the guarded step. `WHY_NO_WRITE_GUARD` says so in the module. **One property of its default is enforceable and is enforced**: `DEFAULT_RECS_ROOT` must be **absolute**, because a relative default resolves against the working directory and the working directory when these tools are run is a checkout. **The value is deliberately not graded** — it names a directory on the maintainer's machine, so asserting no checkout sits above it would be asserting a fact about that machine, and on a POSIX runner the drive-letter form resolves under the working directory and would fail for a reason that has nothing to do with the convention.

**Whether a helper may be shared at all has a stated test in this tree, and this passes it where `keyword_of` fails it.** [#253](https://github.com/mshamblin5150-code/clinical-skills/issues/253) refused the extraction of `research_ledger.py` and `checks_ledger.py`'s copied field parser on the ground that *a helper two modules happen to have written the same way is not one that exists to be depended on, and a test pinning the agreement would forbid the divergence the copy exists to permit.* The sites that share it were not converging by accident — each was encoding one policy about one repository, and the divergence between them was the defect rather than the point. `repo_root.py` is `console_codec.py`'s class of module, and the ticket's own body argues from that precedent.

**`tools/test_build_artifacts_ignored.py` derives artifact names from the producing tools** rather than repeating them. A list typed into a test goes stale the first time a default or convention moves and reads as coverage while it does. The recommendation-record name used to be the hand-typed exception because `guidelines_recs.py` has no default `--json` path; [#177](https://github.com/mshamblin5150-code/clinical-skills/issues/177) then renamed `recs-<sheet stem>.json` to `recs-<source key>.json` with that check green throughout. #518 made the producer hold the prefix as a constant, so the test now derives the name and that staleness hole closes. *(The paragraph read `tier-2 lookup` before #177, which named the wrong gate: tier 2 opens the PDFs and COVERAGE opens this.)*

**Its first version passed three of four assertions against a check that says yes to everything**, and that is the part worth keeping. `git check-ignore` asked about `tools/` answers *ignored*, citing a blank line in `.gitignore` — so any query written with a **trailing slash** comes back true. Every query is a file path now, and `TheInstrumentIsLive` asserts an uncovered path comes back false before anything else runs. This repo's recurring shape with the sign flipped: not a search that could not have worked answering like a settled negative, but one answering like a settled positive. **Which blank line is deliberately not stated** — the draft of this paragraph said 29, and the block above pushed it to 33 in the same commit, so the figure was stale before it was committed. **The PHI firewall itself is asserted rather than described**: `scratch/`, `output/`, `cases/` and `patients/` all match their own lines on real file paths, in `TheInstrumentIsLive`.

**One rule that is deliberately absent**: a bare `*.sqlite`. It would catch a stray index anywhere and it would also hide `reference/icd10cm-2026.sqlite`, which is committed on purpose. `TheNetDoesNotSwallowWhatIsCommitted` walks `git ls-files` and asserts no tracked file is ignored, so a wider pattern fails rather than quietly hiding one.

### Scratch census

Every file-count line reports subdirectories that could not be read and links not entered,
including zero counts. Links count as entries; deep read failures qualify the count without
changing the top-level grade. Either keeps a peer root from being called empty, and an
unreadable subdirectory holds back pre-removal. The shared boundary belongs to `tree_walk.DECLARED_LIMITS`.

*The scratch root* above states the rule. This is the rule made runnable, and since #466 it runs
unconditionally on every commit.

```bash
python tools/scratch_census.py
```

**It counts unaccounted top-level entries in the two gating roots and counts files under every peer
scratch root.** The owning checkout is compared with its grandfathered integer baseline, the
committing checkout with its zero ratchet, and every peer checkout reports its filesystem-only
state and is never graded. The accounted-name vocabulary is applied to neither peer admission nor
peer output.
`scratch_census.OWNING_BASELINE` is the baseline and `STANDING_ARTIFACTS` is the derived floor of
code-resolved and skill-documented entries; neither is restated here.

**It never reads a scratch file's contents and never prints an unaccounted entry's name.** That is
not tidiness: a `scratch/` filename may itself carry PHI and this repository is public, which is the
whole reason [ADR 0033](docs/adr/0033-the-scratch-baseline-is-a-count-because-the-set-is-phi-and-the-repo-is-public.md)
made the baseline an integer and refused a list.

**Deletion is outside its authority.** First bring the branch up to date with main and run again;
move a still-refused rise under the owning checkout's Ticket directory. The local `origin/main`
resolver list exempts entries that main alone accounts for, reports that the branch is behind,
and says to rebase without moving them. No fetch occurs; an absent or unparseable list is reported
and leaves branch accounting in force. The command classifies nothing about what moves. Disposing of an unaccounted
entry is the clinician's word, per file.

**The mechanism's declared limits live in `scratch_census.DECLARED_LIMITS`.** This section points at
that object and copies no row.

**It can refuse a commit**, and it is one of the two that do so unconditionally. Its status is OR-ed
into the hook's, so nothing above it can suppress it.

**Exit status** — 0 clean and 1 for a rise in the owning or committing checkout. The complete
exit-2 contract lives in `scratch_census.EXIT_2_LIMBS`; this section copies no limb. A peer root
never changes status.

Covered by `tools/test_scratch_census.py` and the root-shape mutant guard in `tools/test_scratch_paths.py`.

### Continuous integration

The `metadata` job keeps PR closing-keyword, premature-close and receipt-plan checks
on every PR event. `tools/ci_event_scope.py` selects metadata-only routing only for
an `edited` payload whose recognized changes are title/body text and whose head/base
identities are readable. Base, head, unknown or malformed changes retain full code
validation, as do opened/synchronize/reopened events, main pushes and manual runs.
The three code jobs keep their existing check names when run. Metadata-only skips
have distinct `not requested` names so they do not replace a real code-check result.
Unreadable scope output selects full validation; explicit workflow cancellation is
respected. No prior check is canceled or treated as passing by this classification.
The separate trusted tracker workflow continues grading changed tracker records.

`.github/workflows/checks.yml`, with jobs on `windows-latest` — [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86), extended by [#190](https://github.com/mshamblin5150-code/clinical-skills/issues/190) and [#927](https://github.com/mshamblin5150-code/clinical-skills/issues/927), and ruled in [ADR 0002](docs/adr/0002-ci-runs-the-suite-at-the-merge.md) and [ADR 0187](docs/adr/0187-the-python-floor-is-two-numbers-held-equal-and-a-job-on-the-floor-settles-it.md). The pinned maintainer job runs the suite, `phi_scan --all`, `python tools/threshold_sheet.py --all`, and the advisory closing-keyword check. The floor job runs the complete `python tools/suite.py` command at Python `3.10`, and the floating Python `3.15` canary runs the same suite. No job installs dependencies. The threshold step puts its report in the job summary; external evidence unavailable on the runner remains visibly `NOT RUN` rather than reading as coverage.

**The subject is the merge, not the commit.** Everything else here fires at `git commit` in one clone. Git does not run `pre-commit` for an automatic merge commit **at all**, and where a merge is hand-resolved the result is a tree neither parent ever had — so `main` can hold a combination nobody ran the suite against. **Two branches have already broken it that way**, both recorded under *Console codec* above: `anchor_scan.py` against #150's rule, and `block_scan.py` one merge later against the mechanism built to stop it. A third came close — #179's merged tree ran tests neither side had run and was green, and nothing required anyone to look. That near-miss is recorded in [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s comments and **not** in *Console codec*; this sentence claimed it was, one commit after being written, which is the cross-reference going stale faster than the figure beside it.

**What it buys is the guarantee that the detection ran, and not detection.** Every defect this repo has caught was caught by a discretionary pass — `/code-review`, a tracker sweep, somebody running the suite after merging because they had been told to align a checkout. Those keep working. What none of them is, is obligatory.

**Advisory, ruled rather than defaulted into.** Nothing here is a required status check, so a red run reports and blocks nothing, and `git merge --no-ff` followed by `git push origin main` stays the way changes land — which is how #142 landed, and a required check would have made that push impossible. Escalating is a repository setting rather than a rewrite; ADR 0002 names *require branches to be up to date* as the first thing to turn on if it ever is.

**Both triggers, because `main` is reached two ways.** `pull_request` checks out the **merge result** rather than the branch head, which is the tree the whole ticket is about. `push` to `main` catches the local-merge-and-push route the merge button is never in. Neither alone is a guard, and even together there is a hole: GitHub recomputes a PR's merge commit when the **branch** moves, not when `main` moves, so a PR opened before another lands and merged after it can go green about a merge that no longer exists — which is the `anchor_scan` shape exactly. The `push` trigger catches that on the way in rather than before.

**The PHI step states its own coverage, and the statement is derived rather than typed.** `python tools/phi_scan.py --layers` prints which of the path, corpus and shape layers actually ran — and, since [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258), **which files they ran over** — computed from the scanner's own inputs, and adds `A clean result here is NOT "no PHI"` whenever a layer did not run. The job prints it into the step summary, so it sits on the page the checkmark is attached to. **A banner written into the YAML would have been a claim about `phi_scan` that `phi_scan` does not make and nothing re-derives**, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143).

That was the sharpest risk in the ticket and it is answered rather than closed: `scratch/` is gitignored PHI that must never reach a runner, so **in CI the corpus layer is dead on every run that will ever happen**, and the `--all` mode leaves the path layer inapplicable too. Two of three layers dark, on the rule that matters most. It is scanned anyway because the shape layer caught a real date of birth on #64, and because **CI is not the weak configuration — it is the ordinary one**: agents commit from worktrees, where the corpus layer is already dead ([#93](https://github.com/mshamblin5150-code/clinical-skills/issues/93)).

**`windows-latest` because a red run has to mean the maintainer's machine would go red.** The platform-shaped code here is Windows-shaped — #150's cp1252 console, and `skills_mirror.py`'s `mklink /J` branch, which is the one this repo executes. A Linux runner would exercise the `os.symlink` branch nobody uses. The maintainer job reads its exact Python release from `.github/maintainer-python-version`; the floating Python `3.15` canary reports failures from newer releases before the maintainer upgrades, under [ADR 0431](docs/adr/0431-the-maintainer-ci-job-pins-the-exact-python-release-and-a-canary-job-runs-the-newest-one.md) and [ADR 0446](docs/adr/0446-the-canary-follows-the-newest-python-minor-line-and-the-maintainer-pin-stays-on-the-maintainer-s-machine.md). Both tracker jobs read that same pin. At commit time, `python tools/maintainer_python.py` prints an advisory if the local interpreter differs or the pin cannot be read, and stays silent on a match.

**"No consumer runs these tools" was written here and in ADR 0002 and it is false.** [AGENTS.md](AGENTS.md) says `icd10-cpt` and — since #46 — `clinical-note` both look codes up by running `tools/icd10_lookup.py`, so *"an agent that cannot run the script is working from recall."* **A consumer runs Python on the critical path.** On the ICD lookup path, `icd10_lookup.py`, `icd10_build.py`, and `console_codec.py` take the future import, do not call `zip(strict=)`, and parse at 3.7. `practicum-case-study` also requires the separate `render_scan.py` path through `run_grader` and runtime PyMuPDF. So **there are consumer and tooling floors here, and this job measures neither.**

**The consumer floor is Python 3.10, and the tooling floor is Python 3.10.** They live in
`tools/python_floor.py`, beside the finite syntax and API vocabulary that derives them. The consumer
number is an equality in both directions over every literal `python tools/X.py` command in a skill
file, closed over local imports. The tooling number is a ratchet over every tracked Python file.
`api-heuristic` matches print but never grade; the command's `NOT_REACHED` object declares what a
clean static walk cannot establish. Every command path calls `require_python_floor()` immediately
after `use_utf8()`, so an older interpreter gets one legible line and exit 2 instead of a traceback.

The floor job now runs the full suite on that declared consumer floor. The separate pinned maintainer
job matches the maintainer's machine and retains every merge, PHI-shape, threshold and tracker
check above. The two floors are allowed to diverge in the object; if the tooling ratchet ever rises,
the single floor job must split rather than hiding the difference behind a prose edit. The three
`contextlib.chdir` calls that had silently raised the tooling floor to 3.11 were replaced with
`os.chdir` guarded by `try`/`finally`, the witness that forced this distinction. See
[ADR 0187](docs/adr/0187-the-python-floor-is-two-numbers-held-equal-and-a-job-on-the-floor-settles-it.md).

Covered by `tools/test_ci_workflow.py`, in **two tiers, and the split is a dependency decision rather than a taste one** — `tools/` is stdlib only and the cost argument above depends on that, so nothing there may require PyYAML. The floor reads the workflow as text and runs everywhere: it pins the runner, the Python version, the test command and the PHI step's honesty against this file, so the workflow and the prose cannot drift apart, and it catches tab characters. Above it, `TheFileIsValidYaml` parses the file and checks the job's shape **when PyYAML happens to be importable, and skips when it is not**.

**That tier is the one that matters, and it deliberately runs where CI does not.** A syntax error means GitHub declines to run the workflow, so the PR page shows **no failing check at all** rather than a red one — this ticket's own failure mode arriving through the mechanism built to fix it, and something no test inside the job could ever report, because the job would not exist. Validating on the machine the commit is made from is the only place the check is not circular. **On a machine without PyYAML the tab test is the whole guard**, and neither tier can tell you the job passed. **The first push is still the only end-to-end check.**

### PHI pre-commit hook

Standing rule 1 is enforced rather than remembered. **Git does not clone hooks, so every clone needs this once:**

```bash
git config core.hooksPath tools/hooks
```

After that, `tools/hooks/pre-commit` runs `tools/phi_scan.py`, `tools/scratch_census.py`, and the
staged spelling check on every commit in that clone. The hook records its staged-conditional graders
beside their triggering paths instead of copying that inventory here. The threshold check
selects staged clinical sheets, or every sheet once when the catalog is staged, and passes
`--allow-stale-build` on both routes; the threshold-sheet section explains that flag's cost. `tools/hooks/commit-msg`
checks the proposed message for spelling and GitHub closing keywords. Both spelling checks are advisory; the
closing-keyword check refuses on any nonzero scan exit (ADR 0436).
`tools/hooks/post-commit` reports ADR measurement findings as an advisory after
an ADR change; CI retains the full committed audit. Like `post-checkout`, it
resolves the tool through the current checkout. With the documented relative
`core.hooksPath`, each checkout runs the hook files on its own branch (#1880);
a value naming another checkout, including one in a worktree's
`config.worktree`, runs that checkout's files instead.

**Refusing checks are added deliberately because their findings protect clinical guidance a
consumer may rely on.** A fabricated citation, a false corpus denominator, an unevidenced subject
equivalence, or a malformed citable topic sheet warrants refusal; an absent uncommitted build
artifact is a property of the machine. `tools/hooks/pre-commit` is the current inventory of which
checks refuse, why they do so, and which staged paths trigger them. Conditional checks cost nothing
when none of their artifacts is staged, and the unconditional statuses are OR-ed so one check
cannot suppress another. Advisory checks remain advisory.

**Two layers, and the asymmetry between them is the design.**

- **Path layer** — anything staged from `scratch/`, `output/`, `cases/` or `patients/`. Those are gitignored, so a staged path there means someone reached for `git add -f`.
- **Corpus layer** — every patient name and date literal appearing in `scratch/`; parseable dates are recognized in US numeric, written English and ISO renderings. **No file can exempt itself from this.**
- **Shape layer** — things that look like PHI whatever the corpus says: a `dob` token followed by a date, SSN, phone, MRN plus digits, an `M-D-YY`-style short date. ISO dates are deliberately not flagged by shape alone, since the skill files are full of `measured 2026-08-11`; an ISO rendering of a known corpus date is still refused by the corpus layer.

A file that genuinely needs PHI-shaped literals — `tools/test_corpus_census.py` tests a date-of-birth extractor — declares `phi-scan: synthetic` near its top, **alone on its own line**, comment or docstring punctuation aside. **That exempts the shape rules only.** A file may say its dates are invented; no file may say its patient names are fine.

The own-line requirement is why this paragraph does not exempt this file: mentioning the pragma mid-sentence is not declaring it. It used to be a bare substring test, and README.md and `tools/phi_scan.py` both exempted themselves just by explaining the rule near the top.

Findings are redacted by default so hook output is safe to paste. Reveal them with:

```bash
python tools/phi_scan.py --show
```

Audit tracked files with `python tools/phi_scan.py --all`. Under ADR 0415 it
itemizes and grades fixture-content dates, and counts other dates per top-level
area without grading them; `--show` reveals those lines too. Both the audit and
staged check honor `phi_scan.DECLARED_DATE_POSITIONS`; ordinary prose dates
remain refused at commit. Names and shape findings keep their existing grading.

**Git paths are read as bytes through NUL-delimited output.** Before ADR 0123,
a staged file such as `scratch/café.md` was C-quoted by Git: the leading quote
defeated the path-layer prefix and the patch parser dropped the same file, so it
reached no layer at all. `tools/git_paths.py` now splits bytes on NUL before
decoding with `surrogateescape`, and staged added lines are read from a per-path
patch whose header is ignored. A failed path-population read is `NOT SCANNED`,
never a clean empty population.

**The `--all` skip is counted rather than graded.** Its report carries a
`not on disk` row beside the population row. A tracked file absent from the
working tree is not scanned and its committed content is not read; CI's clean
checkout is the second net. Binary files remain the separately declared skip.
If a path contains an undecodable byte, a finding remains true and its line
number remains usable, while console replacement may make the printed path
imprecise; preserving the exit status is the guarantee, not preserving the
glyph.

#### Corpus resolution

`scratch/` is gitignored, so `git worktree` does not bring it. Every tool that reached for it resolved through `Path(__file__).resolve().parent.parent`, which in a worktree is **the worktree** — a tree that has never had a corpus. [#93](https://github.com/mshamblin5150-code/clinical-skills/issues/93).

`tools/repo_root.py` is the one place that resolves shared gitignored state now. `main_repo_root()` reads the worktree's `.git` pointer file and walks up to the clone that owns it; `scratch_root()` is that plus `scratch/`, and `output_root()` is that plus `output/`. **Run `python tools/phi_scan.py --layers` from a worktree and the corpus line reads `ACTIVE`** — the figures beside it are counted from `scratch/` and are deliberately not restated here, on `differential_scan.py`'s terms: nothing committed can re-derive a number measured against a directory under `scratch/`, and [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) is what one such figure copied into many files becomes. They match what a dozen by-hand workarounds recorded on the ticket, which is the check worth making.

**Finished submissions belong to the main checkout, not to a disposable worktree.**
`docx_write.write_docx` calls `ensure_main_checkout()` before it creates the destination directory.
A path inside the main checkout is allowed; an explicit temporary export outside every checkout is
allowed; a path inside any foreign checkout is exit 2 and names the correct main `output/` root.
This points opposite to `ensure_outside_checkout()` because the artifacts differ: guideline builds
must stay outside every checkout, while graded submissions must survive worktree removal. The two
policies use sibling `ValueError` types and no caller can receive both from one call.

**Two tools shared the line and failed differently, and the difference is why one cost a firewall and the other a ticket.** `corpus_census.py` degraded *loudly* — it named the path it looked at and stopped — so #78 got its figures by typing the main checkout's path as an argument. `phi_scan.py` degraded *silently*: the corpus layer went quiet, the shape layer kept passing, and the commit went through on two thirds of its evidence. `harvest_review.py` imports `phi_scan` and inherits whatever it does, which is now the fix.

**The count of modules repeating that line is not a to-do list**, and the ticket thread invites reading it as one — it has been posted there as 11, corrected to 14, re-derived as 20, and this paragraph first said 21 and was **23 by the time the branch it was written on finished**. That is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s shape happening inside the paragraph warning about it, which is why no number is stated here now. The durable claim is the qualitative one: **most of those callers want the worktree** — a test reading `fixtures/`, `scan_all` walking the files being committed, `_git` choosing a working directory — and **moving them would make a worktree scan somebody else's tree**, which is worse than the bug. Only a caller reaching for account-owned gitignored state wants the main checkout: `scratch/` is working material and `output/` is handed-in work. `phi_scan` holds both roots as two named constants because its tracked-file scans still want the worktree.

**An absent corpus is exit 2 — *did not scan*.** That is `guidelines_search.py`'s convention, already copied into `specificity_scan`, `differential_scan`, `anchor_scan` and `block_scan`, and #93 names the defect it fixes in its own comments: *those two exit-0s mean different things and nothing in the status distinguishes them*. The hook needed no edit — it already ORs any non-zero into its status. **Where a finding and a dead corpus both hold, 1 wins**, on `differential_scan.py`'s reasoning, and the layer report prints above it so the refusal reads as a floor.

**Two doors out, for the two places an absent corpus is expected rather than a fault**, and they are different doors because the callers differ. A person committing has nowhere to put a flag — the hook is what invokes the scanner — so a clone that holds no patient material says so once, alongside the `core.hooksPath` line it already needs:

```bash
git config clinical.phiAllowNoCorpus true
```

CI invokes the scanner directly and gets `--allow-no-corpus`, written into `.github/workflows/checks.yml` where a reader can see the job knowingly runs a layer short. **Not `if ($LASTEXITCODE -eq 2)` in the YAML**: that would be a judgment about `phi_scan` that `phi_scan` does not make and nothing re-derives, which is the objection the layer-report step next to it already exists to answer.

**Neither door buys silence, and that is what makes them safe.** Both convert the status and neither suppresses the report — `PATIENT NAMES ARE NOT CHECKED` prints either way. Same shape as `errors="replace"` in the console codec: the fix is about the exit status, not about the glyph.

**What it does not reach is CI, permanently.** `scratch/` is gitignored PHI that must never touch a runner, so there is no common dir holding a corpus anywhere on that machine and no resolution can find one. The ticket's own *Related* note — *a check that runs in CI would not care where the working tree is* — is backwards, and #86 landing is what settled it.

**The skills mirror stays advisory, and that was ruled here rather than left open.** #93's first comment routed the decision to this ticket on the grounds that the two failures are the same shape — same cause, same environment, both warning without failing — and that *"filing the mirror separately would split one decision across two tickets."* The shape is genuinely the same and the answer is still different, because **what the two degradations put at risk is not.** A dead corpus layer lets a patient's name reach a commit; a stale mirror lets an agent read a rule that was deleted. One harms the patient, the other harms the reader — and the reader is the party who can notice, which is exactly what happened when a worktree copy of `clinical-note` was caught still carrying the hypertensive-pressure rule after #23 removed it. **A stale mirror is also self-healing in one command and has no legitimate form**, so it needs no escape hatch and no ruling about who may commit; the corpus case needed both. Standing rule 1 is the rule this repo does not treat as advisory, and standing rule 1 is not what the mirror enforces.

So `skills_mirror.py --quiet` keeps its `|| true` in both hooks. A new worktree's null-OID
`post-checkout` asks for its local repair automatically; an ordinary branch switch does not.

#### The harvest's source has a producer now

`scratch/name-index.json` is where the corpus layer gets every patient name it will ever scan for. It carries one entry per encounter, and until [#141](https://github.com/mshamblin5150-code/clinical-skills/issues/141) it had **two consumers in `tools/` and nothing that wrote it** — so an encounter with no entry contributed no name, and a patient named *only* there was scanned for by neither layer, with nothing to run that would fix it.

```bash
python tools/name_index.py            # report; exits 1 if the index is short
python tools/name_index.py --write    # merge the missing encounters in
```

**The figures are what the command prints and are deliberately stated nowhere in prose**, on [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143)'s terms: they are counted against a directory under `scratch/`, so nothing committed re-derives them, and the ticket's own *548 of 551* is the shape of a number that sat in two skill files as the catalog's size. It ran from this worktree with no argument on 2026-08-19 and re-derived the ticket's shortfall exactly, which is [#93](https://github.com/mshamblin5150-code/clinical-skills/issues/93) paying for itself: before that, getting the denominator meant typing the main checkout's path.

**It merges and never rebuilds, and that is the whole safety argument rather than a preference.** The `name` field is hand-curated — most entries carry the line they were harvested from verbatim and a minority carry a human's correction of it, which nothing mechanical re-derives. So an existing entry is copied through byte for byte and only uncovered encounters are appended; `merge` states that as a prefix property and a test asserts it. The write goes through a temp file and `os.replace`, because for a file whose whole argument is that curated names are never destroyed, a half-written index is the one outcome worse than a short one.

**#141's decision 2 is half-answered by that and this file said *for free*, which was wrong.** The ticket expected a rebuild to re-open [#12](https://github.com/mshamblin5150-code/clinical-skills/issues/12)'s vocabulary review. Merging settles the **discard** half outright — no harvested string disappears, so no ruling in `scratch/harvest-reviewed.json` is invalidated. It settles nothing about the **addition** half: a window is the name plus the shorthand under it, `harvested_names` takes every name-shaped line in it, and clinical shorthand is full of two-word letters-only phrases that are not patients. On the encounters this was built for the addition was zero, and **that is a fact about those three rather than a property of the mechanism** — the rate argument above says the next shift can break it. So the report counts the further strings each proposed window would harvest, and they go to `harvest_review.py` like any other. Caught by the spec axis of `/code-review`.

**The parser's agreement with the index it inherited is measured and the number is deliberately not stated**, here or in the module — it is counted against `scratch/`, nothing committed re-derives it, and this tool's own `--write` moves the denominator on first use, which would be [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the change that cites #143. **A first draft stated three such figures in the module docstring and was caught by the standards axis of `/code-review`**, which also found that one of them was a bare `548` — a number `test_corpus_census` has a whole class devoted to retiring. The durable half is the direction, and it is the opposite of the intuition: **in not one case did this parser pick a line above the one the index already carries**, so widening the search is what costs and narrowing it is what loses a patient.

**The delimiter is imported from `corpus_census` rather than restated, and the first version restated it.** The coverage figure is a fraction whose halves come from two modules, so a copy that drifts is not cosmetic. Measured against the copy: `Note` and its number split by a **newline**, and a number with a letter welded to it, both matched the census and not the copy — so those encounters would have been invisible to the generator *and* to the denominator at once, and coverage would have read 100% while a patient went unindexed. **That is this ticket's own failure mode, rebuilt inside its fix.** It never fired, because the corpus holds neither shape today. What is worth more than the fix is how it was found: the first version of the parity test drove six shapes the copy already agreed on — a check that could not have found the thing it was named for, which is this repo's recurring shape one more time.

**`looks_like_a_name` moved into `name_index.py` and `phi_scan` imports it.** A generator holding its own answer could write a `name` the harvest will not scan for — an entry that covers an encounter and protects nobody — which is `reference_scan.py` importing `REFERENCE_HEADING` from the renderer rather than restating it, for that reason. A test asserts the two modules hold the same object.

**An index that will not parse is exit 2 and is never treated as empty**, which is the one limb that protects the curation. `phi_scan.harvest_entries` falls back to `[]` for a file that is absent *and* for one that is malformed — correct there, since a scanner with no names finds none — and the same fallback here would read a damaged index as a cold start and write a from-scratch one over it. An index that is genuinely **absent** is a cold start and exits 1, because the corpus is uncovered and that is the true statement about it.

**Counts only by default and `--show` is PHI**, on `corpus_census.py`'s terms and for its reason: the corpus is the patient record itself. The write target must be under `scratch/` or outside every checkout — the index is a list of patient names, and anywhere else in a tree it is one `git add -A` from being tracked, which is [#176](https://github.com/mshamblin5150-code/clinical-skills/issues/176) and [#223](https://github.com/mshamblin5150-code/clinical-skills/issues/223)'s subject arriving on a file this tool creates.

**What it cannot reach is written in the module rather than discovered**, and the sharpest limb is a name the predicate does not recognize — a single word, or a spelling with a digit in it. Such an encounter gets an entry with no name, which covers it for the denominator and harvests nothing, and the run prints how many. **That is not this parser being lax**: `harvested_names` applies the same predicate to the window, so such a name has never been scanned for by anything, and the only path for one is the curated field. `harvest_review.py` is where it goes next. Nor does it read a note — **a clean run means every encounter has an entry, never that every entry names the right person**, and `skills/batch-shift/SKILL.md` step 3 says so beside the command.

**The gap is a rate and not a backlog**, which is [#90](https://github.com/mshamblin5150-code/clinical-skills/issues/90)'s finding arriving here: the clinician still scans every shift for the current course, so new day files keep landing and each one is unindexed until this is run. That is why a shortfall is stated on every commit rather than recorded once — see the next section for where that had to be put, and where it was not.

**A refused write is not a refused scan.** `refuse_target` turning a `--write` away leaves the report standing and the status at 1, because the shortfall is what the run found and the refusal is a note beside it on stderr. The first version returned 2 there, filing the strongest thing known about the run under the weakest heading — `differential_scan.py`'s ordering, and the one place this tool departed from its siblings without saying so.

#### The layer report states the denominator

`--layers` prints `ACTIVE` and a name count wherever it is asked for, and **that number was never a statement about coverage while reading as one** — an index three encounters short printed exactly what a complete one printed. The vocabulary could not express it either: `missing_corpus_sources` tests a source's *presence on disk*, so a file that is there and short is `ACTIVE`, and there is no state between *the file exists* and *the file covers the corpus*.

```
corpus layer   ACTIVE   -- <n> name(s), <n> date literal(s) from scratch/; names from <n> of <n> encounters
```

**The figures are elided above on purpose.** Every one of them is counted against `scratch/`, nothing committed re-derives any of them, and this file has already carried a stale name count for that reason — [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143). Run the command.

**Declared, never enforced — ruled by the clinician on 2026-08-19.** A short index prints its shortfall on its own line and names the remedy, and refuses nothing. The refuser was priced and declined: it would fail an ordinary `git add` on the day a shift is scanned, which is how a check gets learned around. **Its own line rather than a fourth entry in the `dead` list**, because the layer *did* run — saying otherwise would be false in the other direction, and what is short is the list it ran against.

**The declaration had to reach the committer, and the first version reached nobody at all.** The shortfall lived in `layer_report` alone — and the hook runs `phi_scan.py` **bare**, so that report has exactly two callers: `--layers`, which a person has to type, and the dead-corpus branch. CI's only `--layers` call runs where `scratch/` can never exist, so coverage is `None` there permanently. **The feature printed on no commit at all while three paragraphs of this file said it printed on every one** — [#220](https://github.com/mshamblin5150-code/clinical-skills/issues/220)'s lesson exactly, a prose claim no code change fails against, and every test drove `layer_report` directly so nothing exercised the path that mattered. `shortfall_notice` is the split that fixed it, and `TheShortfallReachesTheCommitter` drives `main` rather than the report, which is the distinction the defect turned on. **Both axes of `/code-review` found it independently**, which is the strongest signal either has given here.

**Two lines, and only when short.** A covered index adds nothing on a commit — this scanner cannot afford noise, which is `read_text_if_text`'s and `review_hint`'s argument, and a warning printed on every clean commit is one that stops being read.

**This and [#258](https://github.com/mshamblin5150-code/clinical-skills/issues/258) were written a day apart off one base, and they met at the same three lines of `main`.** Both exist to stop a clean result reading wider than it is; both discovered independently that `layer_report` is not where a committer reads; and **each replaced that `else` whole**, so resolving the conflict by keeping a side would have dropped a clinician-ruled feature in silence. Git conflicted rather than merging quietly, which is the safe direction and is only luck — the two `**24**`s under *Console codec* were byte-identical and did not. The gate carries both now, scope first and the shortfall after it, and the comment there says why.

**The merge also broke three tests, all in one direction, and that is the part worth copying.** Two of #141's asserted an ordinary commit *says nothing at all* — true when written and false the moment #258 made a staged run state its population; they assert *adds no shortfall row* now. And #258's own class stubs four things and not `corpus_coverage`, so its *exactly one line* assertion silently read the real `scratch/`: it passed only because the index happened to be covered, and a short one on any other machine would have failed a test whose subject is the population row. **Neither branch's suite could have shown any of the three.** [#86](https://github.com/mshamblin5150-code/clinical-skills/issues/86)'s *the merge is the unguarded moment*, arriving for the fourth time and the first on two features that were both about honesty.

**#141 objected that `phi_scan` deliberately does not read the corpus twice, and that is a real objection with a small answer.** `corpus_identifiers` already walks every day file for date literals and `corpus_coverage` walks them again for their `Note N` lines; the corpus is about a third of a megabyte and a full read costs roughly five milliseconds, measured 2026-08-19. The alternative — folding coverage into `corpus_identifiers` — would widen a two-value return that `tracker_scan.py` also calls, for no gain.

**What it does not reach is CI, permanently**, on the same terms as the corpus layer itself: `scratch/` is gitignored PHI that must never touch a runner, so there is nothing there to be a denominator of.

#### Ruling on what the harvester found

The corpus layer harvests names from `scratch/name-index.json`. `win[0]` is a name's own line, so harvesting it is sound; `win[1..3]` are the shorthand lines that follow, and clinical shorthand is full of two-word letters-only phrases that look exactly like names. Those get indexed, and each one eventually refuses a fixture containing no PHI at all — `fixtures/day-b/shorthand/case-10.md` was refused for exactly this. The reverse also happens: a real name the index only ever caught mid-note.

**Nothing can tell those apart, so a human rules on them one at a time.** On a `corpus-name` refusal the hook prints how many are still unruled — a count only, so its output stays safe to paste. To see them:

```bash
python tools/harvest_review.py
```

**That output is PHI. Never paste it anywhere** — it is the deliberate opposite of `corpus_census.py`. Use `--count` when a number will do.

It writes nothing. Each string is either vocabulary, which you add lowercase to `NOT_NAMES` in `tools/phi_scan.py`, or a real name, which you add to `scratch/harvest-reviewed.json` — gitignored, because it is a list of patient names. **Anything you do neither to keeps being scanned for and keeps refusing**, so an abandoned review leaves the firewall at full strength.

A completed review states the disjoint population it actually read — unruled and harvested strings,
harvested strings in a name position, ruled strings, and index entries — rather than claiming that
every harvested string was decided. The readable-empty-index and `--count` contracts are pinned in
`tools/test_harvest_review.py`.

Why it is not automated is recorded in the module docstring, including the two discriminators that were tried and rejected. The short version: recurrence would classify your most-seen patient as vocabulary.

**What this does not do.** It is a seatbelt, not a vault:

- `git commit --no-verify` bypasses it, as it bypasses any hook.
- The corpus layer needs `scratch/` present. Where it is genuinely absent that layer finds nothing and only the shape layer remains — but since #93 that **refuses** rather than warns, so it can no longer happen quietly. See *Corpus resolution* below.
- **Binary files are skipped entirely**, so nothing inside `reference/icd10cm-2026.sqlite` is read. Its contents are the public ICD-10-CM release and carry no patient data — but a tracked binary that *could* carry PHI would go unexamined and unmentioned.
- A patient name that appears nowhere in the corpus and is not date-shaped is caught by neither layer. All PHI here originates in the corpus, so the hole is narrow — but it is real, and it is why the rule still has to be read.
- Corpus dates are normalized across the declared US numeric, written English and ISO families, not interpreted as arbitrary natural language. A day written without a year, with the day or year spelled out, or reordered into an unsupported numeric convention is caught only if another layer recognizes its shape.
- **It has no concept of the account profile, and that hole is the wider one.** A site name, a preceptor, a payer mapping: none is a patient name, a corpus date or a PHI shape, so no layer matches one. Committed fixture notes have carried practicum site names through this scanner without a word — found by a reviewer who thought to grep. [#50](https://github.com/mshamblin5150-code/clinical-skills/issues/50) ruled that **acceptable rather than unnoticed** and built no fourth layer, so do not refile it. **The reasoning it kept instead is [fixtures/README.md](fixtures/README.md)'s** — a fixture built from another skill's *output* inherits that skill's whole context — which is wider than a site list and is why the list was not worth writing. The counts and the ruling's grounds live there and in that set's own README, once each. **[#212](https://github.com/mshamblin5150-code/clinical-skills/issues/212) found it a second time and re-ruled it the same way on 2026-08-18**, against the changed premise that made it worth asking again — the clinician wants the repo public so Actions is free, and #50 was decided about a private one. Still no fourth layer, and the historical blobs stay: a placement and a preceptor are facts about him, not about a patient. **What #212 did change is the tree, and not on de-identification grounds** — `reference/medatrax-fields.md` was carrying the preceptor and site picklists, which [setup-clinical-skills](skills/setup-clinical-skills/SKILL.md) already says belong in the profile. That is a broken split rather than a leak, and fixing it is what emptied the tree. **A clean `git grep` here is not this scanner having gained a layer.** **Nor is [#222](https://github.com/mshamblin5150-code/clinical-skills/issues/222)'s gate**, which is the check that split had none of until 2026-08-18: `reference/medatrax-fields.md` declares the exact set of fields it holds values for and `tools/test_skill_agreement.py` asserts the file holds those and no others. **It reaches a field label and not a value** — a site name appended to a declared list, or a rule keyed on a site in prose, both still pass — and the reference and the test say so rather than reading as coverage. Building it found the split broken a second way: `setup-clinical-skills` step 4 called Case Type and the Patient Time bands per-account while the reference held both as universal, and each file read as coherent alone. **And a reader found it broken a third way within the hour** — [#226](https://github.com/mshamblin5150-code/clinical-skills/issues/226), ruled 2026-08-19: `reference/medatrax-fields.md` was carrying one clinician's degree plan under `## The requirement` — course codes, an institution's Canvas URL, term dates, an hours table and a planning target, an area breakdown, and one program's handbook quoted verbatim. **The abstracted version stays and the numbers moved**, because the deadline that block held is described across this repo as *the constraint the whole toolchain exists to satisfy*, and deleting the paragraph outright would have taken the reason the tooling exists out of the file a second clinician inherits. **Its check, `TheReferenceHoldsNoOneProgramsEnrollment`, is deliberately narrower than the defect** and reaches literal shapes only — a course code, an LMS vendor's host, a term date, and since #235 an accumulated hours total — leaving **almost** every per-program *figure* in that block to a reader, which is #222's ceiling holding rather than moving. **Almost, and the qualifier is load-bearing**: the hours total is the one figure from that block a check does reach, and this sentence said *every* for the length of #235's branch after the same commit added the limb that made it false. **How much it passes is stated in the class docstring and deliberately not counted here**: a draft of this sentence said *three of eight tells* and the ticket's own enumeration reads nine, which is [#143](https://github.com/mshamblin5150-code/clinical-skills/issues/143) arriving inside the sentence arguing for honest proportion. Most of its patterns are narrower than their names, every narrowing measured against the tracked tree rather than guessed, and **two of them were found by the standards axis of the review after the first version shipped a term-date limb that fired on this very paragraph.** **The count of patterns is deliberately not stated here either, and it has already moved once** — [#235](https://github.com/mshamblin5150-code/clinical-skills/issues/235) added a fourth on 2026-08-19 and this sentence said *three* for the length of that branch, which is the cross-reference going stale one paragraph from the warning about stale cross-references.

**#235 is that class's ceiling being tested rather than raised, and it is worth knowing which way it went.** The ticket found a per-account *figure* in the reference — one account's portal totals published under *single source of truth for the Medatrax NP portal* — and asked whether a figure is checkable at all. Three candidate shapes were measured over the tracked tree: a sampled-day breakdown sits on 28 lines of legitimate fixture prose and was refused, a totals table row was keyable but escapable by writing the same number as a sentence and was refused, and an accumulated `HH:MM` hours total survived at three hour digits. **So one shape was found and the class was not**, and #50's declined name vocabulary is still declined. The figures behind that live on the pattern itself rather than here, and the first draft of them measured `*.md` while claiming *tree-wide* — a figure taken against the wrong haystack, which reads exactly like one taken against the right one.

**[#244](https://github.com/mshamblin5150-code/clinical-skills/issues/244) is the third instance of that shape and the ceiling held, which is the ruling worth keeping rather than the residue it was filed over.** #235 swept the section its own ticket named and not the file, so two of the seven totals survived under other headings — a patient-and-visit pair carrying an argument, and a form count carrying a portal behavior. **Neither was deletable the way the seven were**, because each was doing work the table was not: the clinician ruled on 2026-08-19 that the reference states the *method* and the *inference* and points at [setup-clinical-skills](skills/setup-clinical-skills/SKILL.md) step 6 for the reading, so the **raw pair** survives outside a run record exactly once, already declared as one account's. **The pair and not every figure, and the distinction is the honest form of this claim rather than a hedge on it**: the reference still says *about ten more visits than patients* and *fifteen Patient Detail pages*, because those two are what the inference is made of and abstracting them is what would cost it. Both are per-account and neither has a shape — a first draft of this paragraph claimed the figures survive once, which the class it describes already concedes is false, since a restatement in words escapes every assertion in it. The behavior example took no placeholder — the sentence names what the panel does instead of counting what it returned. **A bare integer still has no shape**, so no fifth pattern was added and #50's name vocabulary is still declined; what `TheWorkedReadingBehindTheDuplicateArgumentLivesInOnePlace` reaches, it reaches only because another file declares those two figures and the check reads its needles out of that file rather than holding them. **Scoped to the reference on purpose**: the same two integers are live in three notes under `fixtures/filled-anchor/notes/`, so a tree-wide version would fail in files nobody is allowed to fix. **The verdicts are the finding and the count is not**, which is #244's own comment being taken at its word — a `git grep` of either figure lands in a preserved run record, in the skill that is the pattern to copy, and in unrelated prose that happens to carry the digits, and only one of those was ever a fix. **No count is stated here**, because the one a first draft stated was measured on the pair before this change removed one of its files and was already wrong for a bare `582` when it was written.
