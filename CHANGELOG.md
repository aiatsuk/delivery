# Changes

## 1.10.3 — 2026-12-15

Loop implementers get one staging rule instead of two that disagree; orchestrate 0.13.3 and AI Factory 1.1.2 are pinned.

- What happened: the loop tells every implementer to finish with `git add -A` inside its worktree and
  to delete new scratch files. Delivery's brief, added right after that, said "Preserve any unexpected
  work and report it. Stage exact intended files.", and the task contract the implementer reads first
  also said "Stage exact intended files". An implementer that settled this by staging files by name
  and missed a new one cost a rework round.
- What changes for you: the brief and the task contract now say "Stage every change you made inside
  your owned paths and nothing outside them. Delete only scratch files you created; preserve any other
  unexpected file and report it." The loop file is unchanged, the engine still checks the staged scope,
  and an implementer may delete nothing it could not delete before. The direct-path brief keeps its
  wording, which does not contradict this. PROVENANCE.md no longer says the loop's cleanup instruction
  is not adopted.
- Orchestrate 0.13.3 (076f623, tag v0.13.3): its skill opening now agrees with its delegation gate,
  and three upstream tests cover a wrapped `blocked` text at review-open, review-close and finish. The
  loop changes only its version; Delivery ships it byte for byte (`SCRIPT_VERSION` 0.13.3). The loop
  refuses arguments of another version, so orchestrate 0.13.3 and Delivery 1.10.3 must be installed
  together; refresh saved copies of the loop.
- AI Factory 1.1.2 (f18d44a, tag v1.1.2) changes wording only: the Technical Gate defines a protected
  or high-risk area, the small-flow hotfix commit waits for the user's ask, and the QA runbook gives a
  reason for its tap rule and allows a device tool named by the user's or project's instructions.
  Delivery's own rules already match (hard triggers make such work Large and need the owner's
  approval; commits need the run's implementation authority; no device runbook is shipped), so
  nothing else changes.
- A new loop test runs Delivery's real steps and checks that the first and the rework implementer
  prompts and the task contract carry the new rule and no longer say "Stage exact intended files".
  Step schemas, `resume_at` and the relay's model and effort are unchanged.

## 1.10.2 — 2026-12-15

A relay that returns texts with their quote marks no longer sends a correct task to rework (orchestrate 0.13.2).

- What happened: in a live Delivery run through 1.10.1, a relay agent returned every top-level text of
  three of five gate answers as its JSON token, quote marks included. An empty text came back as two
  quote characters, which 1.10.1 already reads as empty, but the commit hash and the staged tree came
  back with a quote mark at each end. The loop then saw HEAD as moved from the starting commit to the
  same commit in quote marks, reported that the work was committed, sent a correct task to rework,
  got the same answer again and blocked it. Two of three good tasks ended BLOCKED. Nothing passed
  wrongly.
- What changes for you: the loop now reads a relayed text that is the JSON literal of a text as the
  text it encodes, at any depth and again for a text wrapped twice, so such a task goes on to its
  gate, review and finish. A text of only quote marks still reads as empty, and every other text is
  kept as it is. A reason that should stop a task still stops it, now with the text inside the quote
  marks; a worker commit is still refused by Delivery's engine and ends the task BLOCKED.
- The fix lives in orchestrate 0.13.2 (f029e66, tag v0.13.2). Delivery pins it and ships its loop
  byte for byte (`SCRIPT_VERSION` 0.13.2). The loop refuses arguments of another version, so
  orchestrate 0.13.2 and Delivery 1.10.2 must be installed together; refresh saved copies of the loop.
- Delivery's step schemas, `resume_at`, `workflow_steps.py` and the relay's model and effort are
  unchanged.
- The test harness can now replay such a relay (`relay_quotes_texts`), and six tests run Delivery's
  real step commands that way: a reviewed task through a red gate, a plain task and the integrated
  review, a run where only gate answers are wrapped as in the live run, a resume at the gate, a worker
  commit and a real budget reason. All six fail with the 1.10.1 loop and pass with this one.

## 1.10.1 — 2026-12-15

A relay that wraps an empty text in quote marks no longer stops a task (orchestrate 0.13.1).

- What happened: in a live Delivery run, a relay agent (the small model that runs one step command
  and passes its JSON back to the loop) returned every empty text the step printed as a text of two
  quote characters. Since 1.9.1 every step prints `"blocked": ""` when nothing blocks, so the loop
  saw `blocked` as `""` with quotes, took it as a reason and ended a healthy task BLOCKED before its
  gate ran. The task had to be finished by hand.
- What changes for you: such a task now goes on to its gate, review and finish as if the relay had
  copied the output exactly. A real reason still blocks with its text unchanged, including one that
  starts, ends or is wrapped in quote marks. Implementer reports and reviewer verdicts are not
  relayed and are read as before.
- It fails safe before and after: the old loop stopped the task (BLOCKED, nothing exported or
  merged), and the new loop only treats a text made of quote marks and whitespace alone as empty;
  every check that decides a task (the engine's guards, gates, budgets and reviews) is unchanged.
- The fix lives in orchestrate 0.13.1 (f2926b9, tag v0.13.1), which reads any relayed text of only
  quote marks as empty, at every depth of the answer. Delivery pins it and ships its loop byte for
  byte (`SCRIPT_VERSION` 0.13.1). The loop refuses arguments of another version, so orchestrate
  0.13.1 and Delivery 1.10.1 must be installed together; refresh saved copies of the loop.
- Delivery's step schemas, `resume_at` and the relay's model and effort are unchanged.
- The test harness can now replay a relay that quotes empty texts (`relay_quotes_empty: true`), and
  tests run a reviewed task through a red gate, a plain task and the integrated review that way with
  Delivery's real step commands. They end PASS with this loop and BLOCKED with the 1.10.0 loop.

## 1.10.0

Upstream sync: orchestrate 0.13.0, AI Factory 1.1.1, spec-driven-development 1.1.3,
product-driven-development 0.5.2.

- Pin orchestrate 0.13.0 (0331608, tag v0.13.0); the shipped loop is the upstream 0.13.0 file
  (`SCRIPT_VERSION` 0.13.0). Saved copies of the loop must be refreshed, since the loop refuses
  arguments of another version: orchestrate 0.13.0 and Delivery 1.10.0 share
  `orchestrate-execute.js` and must be installed together.
- A passed task now brings back what its implementer left open. The implementer report schema
  requires `not_done` and `questions` (`[]` for none), the loop returns them on each PASS as `open`,
  and `status` shows them per task under `open`. After a resume at the gate the loop's lists are
  empty (the engine holds that report), so read them from `status`. The coordinator integrates,
  answers or follows up each one before `ready`; a green gate does not answer them. The engine
  accepts them as optional arrays of text on any report and decides nothing on them.
- The gate step prints `attempt_dir` as `""` and the gate schema requires it. The engine keeps all
  gate logs of a run in one evidence folder, not one per attempt, and the tail already names a cut
  log's full path, so the rework prompt names no log folder.
- The rework prompt says its gate output is the last lines of each failing command, and the
  reviewers and rework implementer of a task resumed at the gate are told it resumed there and that
  the engine holds its report, instead of "the previous attempt returned no report".
- SKILL.md: diagnose a failed helper, command or background job before calling it a blocker; work
  through an ordinary obstacle within the run's authority and budgets, block on what remains after
  one retry, and name anything deliberately withheld instead of working around it (AI Factory 1.1.1).
- Spec engine (spec-driven-development 1.1.3): `check_not_ready` carries `error_count` beside the
  first 20 `errors`, and `check_artifact_incomplete` carries `placeholder_count` beside the first five
  `placeholders`.
- Session evidence helper (product-driven-development 0.5.2): an `invalid_request` about the query
  or the arguments carries a `reason` (`query_empty`, `query_too_long`, `query_looks_sensitive`,
  `arguments`); a secret-shaped query is reported as sensitive even when it is also too long. The
  error and exit codes are unchanged and the query is never echoed.
- The test harness passes implementer reports through their schema like relay answers, so the
  required-only relay mode also checks what an implementer report keeps.

## 1.9.1

Relay steps keep their answer, clearer refusals and gate output (audit of December 13, 2026).

- Every recorded step (prepare, dispatch, collect, rework, review-open, review-close) now
  prints every field the loop reads, with neutral "not set" values, and the step schema
  requires them; the gate and finish schemas also require `blocked`, and each gate result
  requires its command, exit code, outcome and log. A relay that keeps
  only required fields can no longer turn an accepted result, a PASS verdict or a
  registered dispatch into a BLOCKED task. `resume_at` stays optional, because a required
  nullable enum is not confirmed for the workflow host: a relay that drops it costs one
  BLOCKED loop (the engine refuses a second dispatch of a REPORTED task) and a rerun
  resumes the task. The test harness gains `relay_keeps: "required"` to replay the loop
  with such relays.
- The commit-message refusal (`HISTORY_POLICY`) names the word it found and says that
  naming an AI agent or tool as a product the change touches counts too. SKILL.md and the
  Git delivery reference describe the same rule.
- The commit-message and branch-name guard also finds a tool name joined to other
  characters: digits, `_` or `-` (`claude_code`, `GPT4o`, `gpt_5`) or a case change
  (`ChatGPT`, `ClaudeCode`), and `chatgpt` in lower case. A name inside a longer run of
  letters in one case (`grokking`, `Geminids`) still passes, and so does a name directly
  after or before a run of capitals (`GPTClient`, `OpenAICodex`). The guard checks the
  branch name on every working operation, so a run already on a branch with a joined
  name stops with `HISTORY_POLICY` until the branch is renamed.
- SKILL.md no longer asks for an undefined "cost authority": it names the capabilities to
  ask about (agent spawning, the workflow runtime, `gh`) and asks once before spending
  beyond the routed plan (`--model`, `--effort`, `--review-model`, `--review-effort`,
  `--lens`) unless the user chose it.
- A red gate's tail says when earlier log lines were cut and where the full log is, names
  a log that could not be read, and counts the later planned gates that did not run.
- The plan example carries `tier` and `risk`, so a plan copied from it keeps tier routing.
- The shipped loop, `routing.json` and the spec copies are unchanged; new integration
  records re-bind the changed mapped files for orchestrate, AI Factory and
  spec-driven-development at the same pins.

## 1.9.0

Upstream sync: orchestrate 0.12.0, spec-driven-development 1.1.2, AI Factory 1.1.0.

- Pin orchestrate 0.12.0 (307c23f, tag v0.12.0); the shipped loop is the upstream 0.12.0 file
  (`SCRIPT_VERSION` 0.12.0). Saved copies of the loop must be refreshed, since the loop
  refuses arguments of another version. Upstream now chooses a risky task's adversary again
  at every tier it escalates to. Here a task runs one step with the task's lenses, and the
  same rule already holds: the loop arguments are built from the plan's current tier on every
  call, so a plan revised to another tier gets an adversary off that tier's implementer model.
  A new routing test checks it for every tier and reviewer tier.
- Pin spec-driven-development 1.1.2 (5e6f35b). The spec template's requirement line no longer
  uses a capitalized `MUST` (`internal/spec/assets/spec.template.md` equals the upstream file).
  The engine, references and engine tests are unchanged upstream.
- Pin AI Factory 1.1.0 (b1af15e). Its "check quality once, on the final result" change already
  matches this bundle's rules since 1.8.0, and so do its `needs human` route for a finding
  without a failing case and its owner approval for high-risk areas (the `human` decision and
  critical-area escalation). No factory text is vendored, so nothing else changes.

## 1.8.0

Orchestrate 0.11.0: gates decide each task, one review of the integrated diff, effort on every spawn.

- Pin orchestrate 0.11.0 (d4ec37f); the shipped loop is the upstream 0.11.0 file
  (`SCRIPT_VERSION` 0.11.0). Saved copies of the loop must be refreshed, since the loop
  refuses arguments of another version.
- A task without a risky tag gets no per-task review. The new engine command `accept`
  verifies it on its current, passing gates (`gate_verified` on the task) and refuses a
  risky task (`review_required`), an unanswered FAIL, stale gates or a stale report.
  The loop's `finish` and the direct path both use it.
- A risky task keeps one adversary review, at the review effort of the tier that runs its
  model; `security` also adds the security lens. `--lens` still adds lenses by name.
  With no conformance reviewer left to move away from, the adversary now moves off the
  implementer's model, as in orchestrate: a risky tier 2 task (sonnet) gets an opus
  adversary at high, where 1.7.0 gave it a sonnet one.
- The integrated review no longer adds an adversary when a task was risky; that task had
  its own adversary review.
- The integrated review, which `ready` already required, is the one independent review
  of the whole change, at tier 3's review lens.
- `SKILL.md` and `references/host-execution.md` tell Claude Code to pass `effort` with
  `model` on every spawn.

## 1.7.0

Orchestrate 0.10.0: tier 2 and tier 3 implementers one effort level lower, reviewers where they were.

- Pin orchestrate 0.10.0 (680f96d); the shipped loop is the upstream 0.10.0 file
  (`SCRIPT_VERSION` 0.10.0, no change in the loop's behaviour). Saved copies of the loop
  must be refreshed, since the loop refuses arguments of another version.
- `routing.json` takes orchestrate 0.10.0's tiers: tier 2 sonnet implements at high and
  reviews at xhigh, tier 3 opus implements at medium and reviews at high, from a
  twelve-cell replay recorded upstream (every cell passed at round zero; tier 3 at medium
  cost about a quarter less than the same-day control at high).
- `workflow_steps.py` reads the new optional `review_effort` of a tier for the
  conformance lens and for an adversary moved to that tier, on the loop path, the
  integration review and the direct path. A tier without one (missing, null or empty)
  reviews at its own effort, as before. Implementer steps never carry the key.

## 1.6.0

Task tier routing, a direct path for small runs, and orchestrate 0.9.0.

- Pin orchestrate 0.9.0 (d438044); the shipped loop is the upstream 0.9.0 file
  (`SCRIPT_VERSION` 0.9.0). Saved copies of the loop must be refreshed, since the
  loop refuses arguments of another version.
- `routing.json` takes orchestrate 0.9.0's tier efforts: tier 1 at medium, tier 2
  at xhigh, tier 3 at high, from a per-task replay recorded upstream.

- A plan task may carry `tier` (1 to 3), `reviewer_tier` and `risk` tags. The
  engine checks them: the reviewer is not below the tier, tier 1 is reviewed at
  least one tier up and takes no risky tag (async, concurrency, security,
  migration, data).
- `workflow_steps.py args` routes each task by its tier through
  `skills/delivery/routing.json`, a copy of the pinned orchestrate routing table: the
  implementer on the tier's model, the conformance reviewer on the reviewer tier
  (default 3), an adversary lens on another model for a risky tag, a security lens
  for `security`. Untiered tasks keep the configured model; `--model` and
  `--review-model` still override every tier. Relay steps run on the table's
  utility model (haiku at low effort).
- `workflow_steps.py path` says whether the open tasks need the shared loop:
  a Small run with at most two independent open tasks without a risky tag takes the
  native-agent path, which skips the loop's relay agents.

## 1.5.0

A new loop contract: an interrupted task resumes at the gate.

- Pin orchestrate 0.8.0 (e4d73a7); the shipped loop is the upstream 0.8.0 file
  (`SCRIPT_VERSION` 0.8.0), which accepts `resume_at: "gate"` from the
  authority's prepare step. Saved copies of the loop must be refreshed, since the
  loop refuses arguments of another version.
- A task the engine holds as REPORTED (its implementer's result was imported,
  then the host session or loop stopped, also after its gates ran) is no longer
  refused by a new loop: `prepare` returns `resume_at: "gate"` and the loop reruns
  the gates on the current content, then review, rework and finish as usual,
  without a new dispatch or implementer. `prepare` changes nothing in the run.
- `prepare` still refuses, with the way out in its message: a REPORTED task whose
  worktree changed since its report or whose content has an unanswered FAIL,
  also one returned to the host journal but not yet harvested (`task-rework`);
  a REPORTED task while the review harvest cannot read every journal
  (`harvest_incomplete` with the unreadable paths);
  a REPORTED task whose worktree is gone or whose HEAD or branch moved; any task
  while the run is blocked or no longer in unintegrated implementation; a
  DISPATCHED task (wait, then `task-import` or `task-abandon`)
  and a VERIFIED task. The step schema lists `resume_at`.
- End-to-end cleanup tests: `cleanup` on a merged run whose repository has an
  uninitialized submodule removes the task worktree (receipt `removed: true`),
  and a stray empty directory still refuses with `cleanup_artifacts`.
- Spec-driven-development, product-driven-development and AI Factory pins are
  unchanged; new review records for all four sources.

## 1.4.1

Cleanup fix for repositories with submodules.

- `cleanup` and `remove_worktree` no longer treat the empty directory Git leaves
  for an uninitialized submodule (a gitlink in the worktree's HEAD or index) as
  an artifact, so such a worktree is removed after the usual identity,
  cleanliness and content checks. Removal still uses plain `git worktree remove`
  without `--force`. A stray empty directory still blocks with
  `cleanup_artifacts`, and an initialized submodule checkout is still preserved
  (`cleanup_artifacts` / `WORKTREE_ARTIFACTS`).

## 1.4.0

Upstream sync and two fixes.

- Medium/Large verification works in repositories with submodules. Snapshots
  record each gitlink (path and commit) without copying its content instead of
  refusing the whole tree with `UNSUPPORTED_TREE`. `capture-verification` refuses
  with `submodule_changed`, naming each path and commit, when the integration adds,
  moves or removes a gitlink, since the actual-diff review cannot inspect it;
  unchanged submodules pass, also when `.gitmodules` sets `ignore = all`. Other
  unusual file modes are still refused.
- Task gates and integrated cases may declare `timeout` (whole seconds, 1–3600) in
  the plan. `gate` uses it when `--timeout` is not given (default still 300 s), the
  loop's gate step passes it on, plan validation refuses other values with
  `invalid_timeout`, and the gate receipt records `timeout_seconds`. A long but
  legitimate gate such as a full test suite is no longer killed at 300 s.
- Pin orchestrate 0.7.1 (6679439), AI Factory 1.0.2 (ba64c62) and
  spec-driven-development 1.0.1 (e9c04b6); product-driven-development stays at
  ebe92fb. The shipped loop is the upstream 0.7.1 file (`SCRIPT_VERSION` 0.7.1).
  Factory 1.0.2 is wording in a skill this bundle does not vendor, and the
  spec-driven-development 1.0.1 fallback YAML parser is already identical here.
  New review records for all four sources.

## 1.3.1

Fixes for the shared execution loop found in real runs.

- The step schema in `workflow_steps.py args` lists every field the loop reads off
  a recorded step (prepare, dispatch, collect, review-open, review-close) and the
  gate result rows. A relay returning structured output dropped them, so every task
  ended BLOCKED "the preparation named no worktree or starting commit". A test
  checks the schemas against the shipped loop, and the test harness now keeps only
  schema fields, as a relay does.
- `commit` refuses a message that names an agent before any state change, with
  `HISTORY_POLICY`; it no longer invalidates the run and forces re-verification.
- A second commit on the integration branch no longer fails when an earlier commit
  deleted a file: only paths whose staged state differs from HEAD reach
  `git commit --only`.
- `workflow_steps.py args --integration` reports the integration's base after
  `refresh`, so integration reviewers diff against the new base.
- Gates run with `PYTHONDONTWRITEBYTECODE=1`: a passing Python gate in a repository
  that does not ignore `__pycache__/` no longer fails as changing the worktree.
- `commit` refuses with `GIT_IDENTITY` before any state change when git cannot
  resolve an author and committer, instead of failing inside the commit and
  sending the run back to verification. A failed commit is recorded in the run
  history as `integration_commit_failed`, not `integration_committed`.
- Prompt audit: `SKILL.md` asks for a short progress update when a run changes
  state and drops a repository-specific line, the "no hidden tier pins" phrase and
  a maintainer-only compatibility claim; the spec-engine and product-memory
  vendoring notes moved into `PROVENANCE.md`.
- Review records renewed at the unchanged pins (orchestrate 3e5886a, factory
  c431b34, spec-driven-development 40b0c1f, product-driven-development ebe92fb):
  `docs/integrations/orchestrate/0.7.0-shared-loop-fixes.json` now covers all six
  fixes and the prompt-audit edits, with new
  `docs/integrations/factory/1.3.1-shared-loop-fixes.json`,
  `docs/integrations/spec-driven-development/1.3.1-prompt-audit.json` and
  `docs/integrations/product-driven-development/1.3.1-prompt-audit.json`.

## 1.3.0

One execution loop for Delivery and orchestrate.

- Replace the `delivery-implement` and `delivery-review` workflows with the pinned
  orchestrate execution loop (`orchestrate-execute`, 0.7.0), shipped verbatim and
  run under this engine's authority: implement, gate, review and rework are code,
  and every step is recorded by the ordinary engine commands.
- Add `scripts/workflow_steps.py`: the loop's arguments (`args`, with
  `--integration` for the integrated review) and its eight authority steps. Engine
  refusals that another round cannot repair end the task BLOCKED with the reason.
- `task-abandon` recognizes the loop's implementer labels (`impl:T:L<n>`,
  `rework:T:L<n>r<n>`).
- Pin orchestrate 0.7.0 (3e5886a) with a new review record; renew the factory record
  for the changed shared files.

## 1.2.0

Execution control from an audit of nine real runs: the engine now enforces what
coordinators could previously skip or type in, and the run model covers the flows
that were being handled outside it.

- Fix false gate failures on macOS: a gate command that exited before the runner
  identified it failed as exit 127 "Operation not permitted". The receipt is now
  written with its job outcome, and a passing gate takes four run revisions.
- Refuse a task worktree changed before its dispatch or between a failing report
  and its rework, placeholder source events, and results observed before their
  dispatch.
- Add workflow-journal provenance: `task-register --via-workflow`, `task-import`,
  `review-token` and `review-import` bind agent identity, reports and per-lens
  verdicts to the host-written journal. Ship `delivery-implement` and
  `delivery-review` workflow scripts, declared in the Claude manifest.
- Add finding decisions (code fix, test plan, environment, requirements, human)
  for task and integrated reviews, with separate budgets, non-convergence
  blocking, `task-abandon` for dispatches without an importable result, and
  `authorize --scope rework-budget` and `--scope decision` as the only ways to
  resume budget and decision blocks;
  a minimum PASS evidence rule and a status-only oracle lint.
- Accept workflow journals only under the host projects root; record review
  requests so every requested lens must be imported; count every returned
  verdict, harvesting late ones at every command so they can neither deadlock
  a run nor go uncounted; refuse a PASS on content that already failed without the user's
  recorded override; refuse typed reviews of workflow-dispatched tasks; bind an
  imported report to the staged tree.
- Add bounded standing approval (`authorize --scope standing-approval`,
  `approve --standing`), recorded as such.
- Add local-only runs (`new --local-only`, `finish-local`, `local-merge`
  authority) and explicit integration-fix budget extensions
  (`authorize --scope fix-budget --count N`).
- Add Cursor plugin and marketplace manifests so the existing harness can be
  installed from this repository in Cursor.

## 1.1.0

- Put the self-contained plug-in under version control with four pinned public
  upstream submodules, separate from the runtime package.
- Track explicit upstream review dispositions and integration content hashes.
- Add independent-update checks, isolated regression fixtures, package export and
  read-only CI. Preserve the existing integrated runtime and approval boundaries.
