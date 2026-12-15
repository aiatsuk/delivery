# Provenance and integration decisions

This bundle integrates independently maintained workflows with its own coordination
code. Its source repository is https://github.com/aiatsuk/delivery. Four public Git
submodules pin inspected inputs; `upstreams.lock.json` binds explicit review records
to integrated files. Runtime installations need neither submodules nor cache paths.
See NOTICE.md for ownership and licensing boundaries; no blanket license is asserted.

| Source | Version inspected | What is retained |
| --- | --- | --- |
| spec-driven-development | 1.1.3 (c9f5c0234337c7f298f3c720628293b717d88631) | Specification/check engine, templates, technical references and regressions; exact source hashes below |
| product-driven-development | 0.5.2 (b885681220f38e476f3111a856642480827561a3) | Markdown model and bounded session evidence helper/tests; provenance below |
| ai-factory | 1.1.2 (f18d44a78b3f13718206fdff13b1e66ec1ee5d69) | Risk taxonomy, proportional quality gates, explicit side effects, bounded rework and honest release evidence, re-expressed in the unified contract |
| orchestrate | 0.13.3 (076f6232505ad994f6501529fea7d11df6da64a2) | The execution-loop workflow script, shipped verbatim; dependency-aware isolated work, reviewed patch integration, async review and analyzer-delta contracts; independently implemented Git/runtime protections replace broad staging |
| platform-change-flow | repository/local skill inspected September 13, 2026 | Fresh main, new worktrees/branches, reviewed PR/rebase merge and conservative cleanup |

No license file was present in the inspected spec/product/factory repositories. No
upstream orchestration shell implementation was copied; since 1.3.0 the orchestrate
execution-loop workflow script is shipped verbatim (MIT) and driven by this engine. The new implementation
does not assert a blanket license for material without a supplied license notice.
Names here identify source workflows and supported hosts, not repository authorship.

The public spec/product/factory pins name the upstream revision each integration was
last reviewed against. The shipped spec and product helpers are adapted copies, not
byte-for-byte copies of the pinned files; the sections below say what was adopted and
what stays local. Orchestrate is selectively reviewed through 0.13.3 as described below. Source pins alone do not replace runtime implementations
or imply adoption of later upstream updates.

## Specification engine bundle (spec-driven-development 1.0.0)

Vendored from the locally installed `spec-driven-development` plugin, version `1.0.0`, under its
`skills/spec-driven-development/` directory:

- `scripts/spec_flow.py` (source SHA-256 `59d34fc7700063099e577776120c9f5cf97eaaca6da517d7b87f6ffc7db5a05e`);
- every file in `assets/`;
- `references/artifact-contract.md`, `references/test-case-quality.md`, and `references/verification.md`;
- `tests/test_spec_flow.py` (source SHA-256 `8314a91d7c6e87a16a2d04822f179e0d6a03c0110b4849942f29a7921e00bff0`)
  and the `tests/fixtures/payment-retry/` package, now under this plugin's `tests/spec/`.

Adaptations include relative bundle paths, canonical repository identity, strict fallback parsing,
critical-area escalation, approval/scope/diff drift checks, execution authorization binding, rebase
reverification, and focused adversarial/CLI regressions. The upstream skill entrypoint, host routing,
workflow orchestration, evaluator scenarios, and packaging validator are intentionally not bundled.
No license or notice file was present in the installed source bundle inspected for this copy.

Run the engine suite from a temporary working directory with:

```text
PYTHONDONTWRITEBYTECODE=1 TMPDIR=/private/tmp python3 -m unittest discover -s <plugin>/tests/spec
```

## Product memory bundle (product-driven-development 0.5.0)

The Markdown model, templates, explicit selection and narrow ownership rules,
native evidence helper, its 39 regression tests, and its references originate
from `product-driven-development` version `0.5.0`. The helper and tests are
vendored in this bundle; there is no runtime import from the old plugin or a
developer-specific path. Relocation changes the helper path in the test and
reference. A local fix rejects unsafe `sessions/` directories even when an exact
binding is absent and a one-time unbound lookup was requested. The remaining
public API and its tests are the delivery integration.

## Explicit conflict resolutions

One root run owns state and user interaction. Product Markdown is canonical;
Factory does not create a second work-item schema. Shared Git identity derives
from the common directory, with explicit run-owned spec/check roots. Native
sessions are evidence only when explicitly bound; no implicit reconstruction.

Implementers and reviewers run on the task tier's model (task tier routing below);
the coordinator and untiered tasks keep the host's configured model. Delegation uses real host tools,
isolated worktrees, actual dispatch identity and independent reviews. The old
conflict between “never delegate to another plugin” and mandated orchestration
tiers disappears because these are internal roles under one coordinator.

Implementation, publication, test side effects and exact-PR merge authority are
separate. Repository rules may explicitly include publication in a change request;
the source of that authority is recorded rather than assumed globally. Approval
of a semantic spec is never approval of arbitrary execution side effects.

Task/dependency receipts lock exact patches and content. Integrated readiness
checks approved scope again. Every base change invalidates integrated evidence.
Cleanup preserves ignored artifacts and historical attempts rather than force
discarding them. Authentication, sandbox enforcement and live host availability
remain outside the deterministic engine's claim boundary.

## Orchestrate 0.4.1 integration

Compared local upstream commits 850e305..6117a3461c15282949cecbea2c1f62d5d3967099.
Version 0.4.1 adds evaluation evidence; its runtime fixes are from 0.4.0.

- Adopted same-turn/immediate-completion async review scenarios and discriminating
  regression evidence, including collaborator counts rather than state alone.
- Added a read-only analyzer-delta helper with ESLint stylish and severity-first
  diagnostics, occurrence counts, file context and input hashes. It is a planned
  gate utility, not another coordinator or automatic execution authorization.
- Signal exits already failed; receipts now also explain the signal outcome.
  Repeat-log preservation already uses unique exclusive temporary files.
- Ordered all-or-nothing patch preflight, exact-path staging, external dependency
  logs, patch/scope validation and conservative worktree cleanup already exist
  in the independent runtime and are retained with their regression coverage.
- The original install/uninstall script is not part of this bundle. Its owned-
  symlink uninstall correction is inapplicable to marketplace installation.
- Upstream routing measurements remain upstream observations, not evidence for
  changing this bundle's configured/inherited models. No model pins were added. (Superseded for
  implementers and reviewers by task tier routing, below.)
- The upstream instruction to delete stray files reaches implementers only inside
  their task worktree: the loop shipped verbatim since 1.3.0 tells them to stage with
  `git add -A` and delete new scratch files there, and since 1.10.3 the brief appended
  to it and the task contract narrow that to staging every change made inside the owned
  paths and nothing outside them, deleting only scratch files the implementer created,
  and preserving and reporting any other unexpected file. The engine still checks the
  staged scope and integrates exact paths; no broad staging or cleanup authorization
  is introduced outside a task worktree.

This is a selective, tested integration, not automatic tracking of upstream or a
claim that every original command/installer is included.

## Orchestrate 0.5.0 integration

Compared 6117a3461c15282949cecbea2c1f62d5d3967099 through
225818ce57741831f9c224f1d03d247b9d6fce7e. Existing runtime protections are retained:

- Commands execute exact argument arrays without an implicit shell. Intentional
  Bash pipelines must explicitly request `-o pipefail`; the host reference and
  regressions cover failing and successful pipelines without rewriting commands.
- Exclusive temporary log creation preserves prior attempts, including partial
  evidence left by an interrupted attempt.
- Analyzer deltas already key by diagnostic and file and count repeated occurrences.
- Rename scope includes both source and destination through `--no-renames`;
  destination-only authorization cannot conceal an out-of-scope deletion.
- Transactional integration already refuses untracked and ignored-file collisions.
- Claude tool restrictions alone do not enforce a read-only filesystem. The host
  reference distinguishes permissions, filesystem enforcement and content checks.
- Upstream installer/uninstaller changes remain inapplicable: no upstream installer
  is shipped or executed. Model pins and broad cleanup remain excluded.

The release contract and runtime code are unchanged, so the plug-in retains 1.1.0.
The source review record binds this update to its inspected commit and mapped files.

## Execution control (1.2.0)

Local changes, not an upstream update; every source pin is unchanged. They follow
an audit of nine real runs and adopt mechanisms from the integrated sources:

- AI Factory: the finding decision catalogue (code fix, test plan, environment,
  requirements, human) with separate bounded loops, and escalation when the same
  finding survives a fix, re-expressed as engine decisions and blocker codes.
- Spec-driven development: approval bound to exact content and scope, applied to a
  bounded standing approval that cannot widen past its level, triggers or expiry,
  and the rule that an oracle is an observable result, not a status.
- Orchestrate: the execution loop driven by host workflow scripts with
  schema-checked results and one agent per review lens, and the gate triage that
  separates environment problems from implementer defects. The workflows stay thin;
  the engine remains the only state owner and imports results from the host journal.

Workflow journals are host-written provenance, not authentication. Model pins
remain excluded: the workflows inherit the configured model unless the user selects one (until
task tier routing, below).

## One execution loop (1.3.0, orchestrate 0.7.0)

Delivery and orchestrate had two separate execution loops: this bundle shipped its
own one-shot dispatch and review workflows and left rework to the coordinator,
while orchestrate kept implement, gate, review and rework in code. Orchestrate 0.7.0
added an external-authority mode to its loop (its `references/authority.md`), and
this bundle now ships that script byte for byte (`workflows/orchestrate-execute.js`,
checked against the pinned submodule by the tests) instead of its own scripts.

`scripts/workflow_steps.py` is the authority side: it builds the loop's arguments
and maps each loop step onto the existing engine commands (`task-prepare`,
`task-register --via-workflow`, `task-import`/`task-abandon`, `gate`, `task-rework`,
`review-token`, `review-import`). The engine stays the only state owner and the only
judge of budgets and convergence; orchestrate's tier escalation, tie-break and
model routing are not used under Delivery, which keeps inheriting the configured
model (task tier routing, below, later adopted the tier-to-model mapping but not the escalation). `task-abandon` also recognizes the loop's implementer labels. Orchestrate's
Codex runner refuses authority arguments, so Codex keeps the native-agent path.


## Upstream sync (1.4.0)

- Orchestrate 0.7.1 changes wording only (`SKILL.md`, `references/routing.md`,
  `AGENTS.md`, the changelog) and the loop's `SCRIPT_VERSION`. The shipped
  `workflows/orchestrate-execute.js` is again the pinned upstream file byte for byte.
- AI Factory 1.0.2 rewords the `factory-small` checks and the hotfix root-cause
  rule. No factory text is vendored here, so nothing changes in this bundle.
- Spec-driven-development 1.0.1 adds the strict fallback YAML parser to its
  `spec_flow.py`. This bundle's `scalar` and `parse_simple_yaml` are already
  identical to that version, with its own fallback-parser regressions, so nothing
  changes in this bundle.

## Resume at the gate (1.5.0, orchestrate 0.8.0)

- Orchestrate 0.8.0 adds `resume_at: "gate"` to the prepare result of an external
  authority (its `references/authority.md`): the loop skips the dispatch,
  implementer and collect steps of the task's first round and starts at the gate.
  The shipped `workflows/orchestrate-execute.js` is the pinned upstream file byte
  for byte (`SCRIPT_VERSION` 0.8.0).
- `workflow_steps.py prepare` returns it for a task the engine holds as REPORTED,
  after read-only checks: the run is active, unblocked and unintegrated, the
  worktree still matches the imported report, and no unanswered FAIL covers that
  content. DISPATCHED, VERIFIED and every other held state are still refused, each
  with the way out. The gates rerun on the current content and the review follows.
- The upstream release tooling (`scripts/release.py`, `release.yml`, `AGENTS.md`)
  and its tests are not applicable; this repository has its own release check.

## Task tier routing (1.6.0)

`skills/delivery/routing.json` copies the Claude section and the risk tags of
orchestrate's `skill/routing.json` at the pinned upstream; a test keeps the two equal.
A plan task may carry orchestrate's `tier`, `reviewer_tier` and `risk` fields, checked
by the engine with orchestrate's rules (tier 1 to 3, reviewer not below the tier) plus
two from its routing evidence: tier 1 is reviewed at least one tier up and takes no
risky tag. `workflow_steps.py args` maps the tier to the implementer's model, the
reviewer tier (default 3) to the conformance lens, a risky tag to an adversary lens on
another model (orchestrate's `lenses_for` rule) and `security` to the security lens.
This supersedes the earlier sections' rule that the workflows inherit the configured
model: implementers and reviewers of tiered tasks follow the tier, while the coordinator
and untiered tasks still inherit it, and a model the user selects overrides the tiers.
Orchestrate's escalation chain is still not used (the authority loop runs one step per
task), and Codex keeps configured models because the table names Claude models.
`workflow_steps.py path` sends a Small run with at most two independent open tasks without a risky tag
to the native-agent path instead of the loop.

Delivery 1.6.0 pins orchestrate 0.9.0 (d438044): the shipped loop is the upstream 0.9.0 file
(`SCRIPT_VERSION` 0.9.0, no behaviour change in the loop itself), and `routing.json` takes the tier
efforts that release added (tier 1 `medium`, tier 2 `xhigh`, tier 3 `high`), measured in
orchestrate's `evals/results/2026-10-24-effort-per-tier.md`. Orchestrate 0.9.0's delegation gate and
`plan.py` checks stay on its side. The engine enforces the tier 1 risky-tag and reviewer-tier rules for
plan tasks; orchestrate's reference-line check for tier 1 specs has no counterpart, since Delivery's
task contract is JSON written by the engine.

Delivery 1.7.0 pins orchestrate 0.10.0 (680f96d): the shipped loop is the upstream 0.10.0 file
(`SCRIPT_VERSION` 0.10.0, no behaviour change in the loop itself), and `routing.json` takes that
release's tiers: implementers one level lower (tier 2 sonnet at `high`, tier 3 opus at `medium`) and
a `review_effort` per tier that keeps reviewers where they were (tier 2 at `xhigh`, tier 3 at `high`),
measured in orchestrate's `evals/results/2026-11-10-tier-efforts.md`. `workflow_steps.py` follows
`plan.py`'s new `_lens`: the conformance lens and a moved adversary run at the tier's `review_effort`,
or at its effort when it names none (missing, null or empty), and implementer steps never carry the
key. Not adopted, because they are orchestrate-side: the orchestrator inheriting the session's model
(Delivery's coordinator already inherits it), the top rung above tier 3 (the authority loop runs one
step per task and the engine decides rework), and the process-table fix in `run_workflow.js`, a runner
Delivery does not ship.

Delivery 1.8.0 pins orchestrate 0.11.0 (d4ec37f) and follows its "review once, at the end" change.
The shipped loop is the upstream 0.11.0 file: a task without lenses goes from a green gate straight to
the authority's `finish`, and the tie-break reviewer is gone. `workflow_steps.py` gives a task no lens
unless it carries a risky tag (`routing.json` `risky_tags`), which adds the adversary at the review
effort of the tier that runs its model (`adversary_lens`, mirroring `plan.py`), or the user names one
(`--lens`). The engine gains `accept`: it verifies a task without a risky tag on its current, passing
gates and records `gate_verified` instead of a review, and refuses a risky task (`review_required`),
a task with an unanswered FAIL, or one whose gates or report are not current. `finish` calls it for a
REPORTED task with no review. The one independent review stays where the engine already required it:
the integrated review before `ready`, now at tier 3's review lens. Not adopted: orchestrate's
`final-review.md` file, since the engine records the integrated review itself.

## Upstream sync (1.9.0)

- Orchestrate 0.12.0 (307c23f) chooses a risky task's adversary again for every tier it escalates
  to: `plan.py` gives each chain step its own `lenses` and the loop reviews a step with them, falling
  back to the task's `lenses`. The shipped `workflows/orchestrate-execute.js` is the pinned upstream
  file byte for byte (`SCRIPT_VERSION` 0.12.0). Under this engine the loop runs one step per task with
  the task's `lenses`, so its behaviour here is unchanged; the same rule already holds because
  `workflow_steps.py args` builds the lenses from the plan's current tier on every call, and a plan
  revised to another tier gets an adversary away from that tier's implementer model (tested in
  `tests/test_routing.py`).
- Spec-driven-development 1.1.2 (5e6f35b) rewrites its `SKILL.md` around goals and done criteria,
  lets `agent_check.py` accept `model` and `effort`, and drops the capitalized `MUST` from the
  requirement line of `assets/spec.template.md`. The template change is adopted
  (`internal/spec/assets/spec.template.md` now equals the upstream file); the skill entrypoint and
  `agent_check.py` are not bundled, and `spec_flow.py`, the references and the engine tests are
  unchanged upstream.
- AI Factory 1.1.0 (b1af15e) checks quality once, on the final result, and drops the review passes
  between stages. No factory text is vendored here, and the factory-derived rules already match it
  since 1.8.0: a task's gates (and an adversary for risky work) decide each task, a `code-fix`
  decision goes back through rework and the gates, and the integrated review before `ready` is the
  one independent review. Two smaller 1.1.0 rules also have counterparts already: a blocking or
  major finding without a failing case goes to the owner (`needs human`), as this engine's `human`
  finding decision and `authorize --scope decision` do, and owner approval for protected or
  high-risk areas returns to the Technical Gate, as critical-area escalation does here. Nothing
  changes in this bundle.

## Upstream sync (1.10.0)

- Orchestrate 0.13.0 (0331608) gives every PASS an `open` object with the last implementer
  report's `not_done` and `questions`, corrects the rework prompt (the gate output is the last lines
  of each failing command, and the full-log folder is named only when the gate sets `attempt_dir`)
  and tells the reviewers and rework implementer of a task resumed at the gate that the authority
  holds its report. The shipped `workflows/orchestrate-execute.js` is the pinned upstream file byte
  for byte (`SCRIPT_VERSION` 0.13.0), and `workflow_steps.py args` reads that version from it.
  Adopted here: the report schema requires `not_done` and `questions` (arrays of text, `[]` for none)
  and its format asks for them; the engine's `validate_report` accepts them as optional arrays of text
  (a direct-path worker is not asked for them), stores them with the report and decides nothing on
  them; `status` shows them per task under `open`, which is where a resumed task's items are read.
  The gate step prints `attempt_dir` as `""`, since the engine keeps every gate log of a run in one
  shared evidence folder and the tail already names a cut log's full path. SKILL.md asks the
  coordinator to integrate, answer or follow up every open item before `ready`. Not adopted: the
  finishing-work block for the top rung (Delivery runs one step per task with no top rung), the
  usage-script paths, the plan example pointer and the `install.sh --repo` text (none are shipped).
- AI Factory 1.1.1 (fa8de75) diagnoses an ordinary obstacle before calling it a blocker and names a
  deliberately withheld thing instead of working around it; SKILL.md now says the same for the
  coordinator, within the run's authority and budgets (a red task gate still goes to rework). Its
  final reviewer at `high` effort already holds: the integrated review runs at tier 3's review effort
  (`high`). The small and medium flow frontmatter is not vendored.
- Spec-driven-development 1.1.3 (c9f5c02) adds the full count next to a cut list in three error
  payloads: `placeholder_count` beside `placeholders` (`check_artifact_incomplete`) and `error_count`
  beside `errors` (`check_not_ready`, at the brief gate and at authorization). The change and its
  three tests are adopted in `internal/spec/scripts/spec_flow.py` and `tests/spec/test_spec_flow.py`.
  The skill and `host-integration.md` text about separate agents is not bundled.
- Product-driven-development 0.5.2 (b885681): `session_evidence.py` gives an `invalid_request` about
  the query or the arguments a `reason` (`query_empty`, `query_too_long`, `query_looks_sensitive`,
  `arguments`), checking a secret-shaped query before its length, and never echoes the query. The
  helper change, its reference line and its tests are adopted; the local path-safety fix stays. 0.5.1
  only pinned `model: sonnet` and `effort: medium` in the skill frontmatter, which is not vendored and
  which 0.5.2 replaces with `model: inherit`, as this bundle's skill already sets.

## Upstream sync (1.10.1)

- Orchestrate 0.13.1 (f2926b9) passes every relayed answer through one function that reads a text
  field holding only quote marks and whitespace as empty, at any depth; other text, including a
  reason that starts, ends or is wrapped in quote marks, is kept. Since 1.9.1 every recorded step
  here prints `"blocked": ""` and the other empty "not set" texts, and in a live run a relay returned
  each of them as a text of two quote characters, which the 0.13.0 loop read as a reason to block.
  The shipped `workflows/orchestrate-execute.js` is the pinned upstream file byte for byte
  (`SCRIPT_VERSION` 0.13.1), and `workflow_steps.py args` reads that version from it. Nothing else
  changes in this bundle: the step schemas, `resume_at` and the relay's model and effort stay as
  they are. The test harness gains `relay_quotes_empty: true`, and `tests/test_workflows.py` runs a
  reviewed task through a red gate, a plain task and the integrated review with Delivery's real
  steps in that mode. Implementer reports and reviewer verdicts are not relayed and are read as
  before. Not adopted: the upstream `authority.md` line (this bundle does not ship that reference;
  `workflow_steps.py` follows its contract) and the upstream tests (Delivery's own tests cover the
  same behaviour through its steps).

## Upstream sync (1.10.2)

- Orchestrate 0.13.2 (f029e66) also reads a relayed text that is the JSON literal of a text as the
  text it encodes, at any depth and again for a text wrapped twice; line breaks written as real
  characters inside the quote marks count as escaped ones. The quote-only rule of 0.13.1 stays and
  every other text is kept. In a live run through 1.10.1 a relay returned every top-level text of
  three of five gate answers as its JSON token, so the commit hash arrived with a quote mark at each
  end; the 0.13.1 loop read the correct HEAD as moved, sent good tasks to rework and blocked two of
  them. A `blocked` reason that arrives wrapped now ends the task with the text inside the quote
  marks, so the 1.10.1 note above about wrapped reasons being kept applies only to texts that are
  not a JSON text literal. The shipped `workflows/orchestrate-execute.js` is the pinned upstream file
  byte for byte (`SCRIPT_VERSION` 0.13.2), and `workflow_steps.py args` reads that version from it.
  The step schemas, `resume_at`, `workflow_steps.py` and the relay's model and effort are unchanged.
  The test harness gains `relay_quotes_texts` (every top-level text of a relayed answer as its JSON
  token, nested texts plain; `true` for every relay or a list of relay kinds) and an implementer
  behaviour that commits, and `tests/test_workflows.py` runs Delivery's real steps in that mode: a
  reviewed task through a red gate, a plain task and the integrated review, only gate answers
  wrapped as in the live run, a resume at the gate, a worker commit and a real budget reason. A
  worker commit is refused by the engine at collect (and again by a gate) before the loop's own
  moved-HEAD check could see it, so through these steps it ends BLOCKED with the engine's reason.
  Not adopted: the upstream `authority.md` lines (this bundle does not ship that reference) and the
  upstream tests (Delivery's own tests cover the same behaviour through its steps).

## Upstream sync (1.10.3)

- Orchestrate 0.13.3 (076f623) changes only the opening of its `SKILL.md`, which now agrees with its
  delegation gate (the no-implementing rule holds unless the gate picks a root path), adds three
  upstream tests for a `blocked` text a relay wraps once or twice at review-open, review-close and
  finish, and moves the loop's `SCRIPT_VERSION` to 0.13.3. The shipped `workflows/orchestrate-execute.js`
  is the pinned upstream file byte for byte, and `workflow_steps.py args` reads that version from it.
  Not adopted: the skill opening (this bundle does not ship orchestrate's `SKILL.md`, and its own
  coordinator has no root path: the `direct` path still spawns a worker) and the upstream tests
  (they drive the loop with scripted authority answers; Delivery's relay tests wrap every text
  through its real steps but reach no refusal at review-open, review-close or finish, so those
  three cases stay covered upstream at this revision).
- The implementer brief now agrees with the loop it is appended to. The loop tells every implementer
  to finish with `git add -A` inside its worktree and to delete new scratch files; the brief used to
  say "Preserve any unexpected work and report it. Stage exact intended files." right after it, and
  the task contract repeated "Stage exact intended files". Both now say: stage every change you made
  inside your owned paths and nothing outside them; delete only scratch files you created; preserve
  any other unexpected file and report it. This narrows the loop's deletion to the implementer's own
  scratch files and grants nothing new; the loop file stays the pinned upstream file byte for byte.
  The direct-path brief in `references/host-execution.md` is not loaded with the loop and keeps its
  wording, which does not contradict the new sentence. `tests/test_workflows.py` checks through
  Delivery's real steps that the first and rework implementer prompts and the task contract carry
  the new sentences and no longer carry "Stage exact intended files".
- AI Factory 1.1.2 (f18d44a) changes wording only: the Technical Gate defines a "protected or
  high-risk area" in place (a Large hard-trigger area in `factory-classify`, or a path the project's
  own guidance marks as protected), the `factory-small` hotfix commit line applies when the user asks
  for the commit, and `factory-qa-loop` gives the reason for taking tap coordinates from the UI tree
  and runs its adb steps through a device tool the user's or project's instructions name. No factory
  text is vendored and nothing changes in this bundle: the hard triggers already make such work Large,
  which needs the owner's approval of the plan, and the repository's own instructions are read before
  planning; this bundle has no hotfix flow, and its `commit` runs only after release readiness under
  the implementation authority recorded from the user's actual request; it ships no QA device runbook.
