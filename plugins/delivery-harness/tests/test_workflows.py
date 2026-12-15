"""The shared execution loop driving the real delivery engine through workflow_steps.py.

The loop script is the verbatim orchestrate workflow shipped in skills/delivery/workflows. The
scripted agents and the host journal the harness writes are synthetic unit-test artifacts under
temporary directories; they do not prove that a host workflow ran.
"""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tests.test_run_engine import RunFixture, SCRIPTS, e, gate, git, plan

ROOT = Path(__file__).resolve().parents[1]
LOOP = ROOT / "skills/delivery/workflows/orchestrate-execute.js"
STEPS = SCRIPTS / "workflow_steps.py"
HARNESS = Path(__file__).resolve().with_name("workflow_harness.js")
NODE = shutil.which("node")
RELAYED = ("prepare", "dispatch", "collect", "gate", "return", "review-open", "review-close", "finish")
AFTER_PREPARE = list(RELAYED[1:])


def dependent_plan():
    value = plan()
    second = json.loads(json.dumps(value["tasks"][0]))
    second.update(id="notes", title="Write notes", paths=["notes.txt"], depends_on=["value"],
                  gates=[gate([sys.executable, "-B", "-c", "from pathlib import Path; assert Path('value.txt').read_text() == 'after\\n' and Path('notes.txt').exists()"])])
    value["tasks"].append(second)
    return value


@unittest.skipUnless(NODE, "node is required to run workflow scripts")
class LoopTests(RunFixture):
    def steps(self, *arguments):
        result = subprocess.run([sys.executable, "-B", str(STEPS), "--run", str(self.root), *arguments], capture_output=True, text=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def loop(self, flow_args, agents=None, run_id="wf_loop-0001", relay_keeps=None, relay_quotes_empty=False, relay_quotes_texts=None):
        journal = self.host_root / "fixture-project" / "fixture-session" / "subagents" / "workflows" / run_id
        with tempfile.TemporaryDirectory() as tmp:
            scenario = Path(tmp) / "scenario.json"
            scenario.write_text(json.dumps({"args": flow_args, "journal": str(journal), "agents": agents or {},
                                            **({"relay_keeps": relay_keeps} if relay_keeps else {}),
                                            **({"relay_quotes_empty": True} if relay_quotes_empty else {}),
                                            **({"relay_quotes_texts": relay_quotes_texts} if relay_quotes_texts else {})}))
            proc = subprocess.run([NODE, str(HARNESS), str(LOOP), str(scenario)], capture_output=True, text=True, timeout=600)
        out = json.loads(proc.stdout)
        self.assertNotIn("error", out, out.get("error"))
        self.assertEqual([], out["unknownPhases"])
        return out

    def raw_loop(self, flow_args, run_id="wf_loop-0001"):
        journal = self.host_root / "fixture-project" / "fixture-session" / "subagents" / "workflows" / run_id
        with tempfile.TemporaryDirectory() as tmp:
            scenario = Path(tmp) / "scenario.json"
            scenario.write_text(json.dumps({"args": flow_args, "journal": str(journal), "agents": {}}))
            proc = subprocess.run([NODE, str(HARNESS), str(LOOP), str(scenario)], capture_output=True, text=True, timeout=600)
        return proc.returncode, json.loads(proc.stdout)

    def labels(self, out):
        return [call["label"] for call in out["calls"]]

    def prompt(self, out, label):
        return next(call["prompt"] for call in out["calls"] if call["label"] == label)

    def result(self, out, task="value"):
        return next(item for item in out["result"]["tasks"] if item["id"] == task)

    def test_the_shipped_loop_is_the_pinned_orchestrate_workflow(self):
        upstream = ROOT.parents[1] / "upstream/orchestrate/skill/workflows/orchestrate-execute.js"
        if not upstream.is_file():
            self.skipTest("upstream submodule is not initialized (package test)")
        self.assertEqual(upstream.read_bytes(), LOOP.read_bytes())

    def test_args_carry_the_authority_and_the_loop_version(self):
        self.begin()
        flow = self.steps("args", "--lens", "conformance", "--lens", "adversary")
        version = re.search(r"^const SCRIPT_VERSION = '([^']+)'$", LOOP.read_text(), re.M).group(1)
        self.assertEqual(version, flow["version"])
        self.assertEqual(("delivery", ["--run", str(self.root.resolve())]), (flow["authority"]["name"], flow["authority"]["helper"][2:]))
        [task] = flow["tasks"]
        self.assertEqual((["value.txt"], None, ["conformance", "adversary"]), (task["scope"], task["chain"][0]["model"], [l["key"] for l in task["lenses"]]))
        self.assertEqual(["dispatch_id", "summary", "tests", "limitations", "not_done", "questions", "tree"],
                         flow["schemas"]["report"]["required"])

    def test_the_loop_refuses_args_of_another_version_before_any_step(self):
        self.begin()
        flow = self.steps("args")
        version = flow["version"]
        before = (self.root / "run.json").read_bytes()
        for other in ("0.12.0", "", None):
            with self.subTest(version=other):
                code, out = self.raw_loop({**flow, "version": other})
                self.assertNotEqual(0, code)
                shown = "null" if other is None else other
                self.assertIn(f"this workflow script is version {version} but the args come from skill version {shown}:", out["error"])
                self.assertEqual([], out["calls"])
        self.assertEqual(before, (self.root / "run.json").read_bytes(), "a refused version must not touch the run")

    def test_loop_version_reads_the_shipped_loop_and_refuses_a_loop_without_one(self):
        sys.path.insert(0, str(SCRIPTS))
        import workflow_steps
        self.assertEqual(re.search(r"^const SCRIPT_VERSION = '([^']+)'$", LOOP.read_text(), re.M).group(1), workflow_steps.loop_version())
        with tempfile.TemporaryDirectory() as tmp:
            bare = Path(tmp) / "orchestrate-execute.js"
            bare.write_text("export const meta = {}\n")
            with mock.patch.object(workflow_steps, "LOOP", bare), self.assertRaises(workflow_steps.StepError):
                workflow_steps.loop_version()

    def test_a_task_without_a_risky_tag_is_verified_on_its_gates_without_a_review(self):
        self.begin()
        flow = self.steps("args")
        self.assertEqual([], flow["tasks"][0]["lenses"])
        out = self.loop(flow, {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0", "finish:value"], self.labels(out))
        result = self.result(out)
        self.assertEqual(("PASS", 0), (result["status"], result["rounds"]), result.get("reason"))
        run = e.load(self.root)
        owner = run["tasks"]["value"]
        self.assertEqual("VERIFIED", owner["status"])
        self.assertEqual(result["patch"], owner["patch"]["path"])
        self.assertEqual(run["plan_hash"], owner["gate_verified"]["plan_hash"])
        self.assertEqual([], [review for review in run.get("reviews", []) if review.get("task") == "value"])

    def test_a_risky_task_gets_an_adversary_review_and_is_verified_by_it(self):
        value = plan()
        value["tasks"][0]["risk"] = ["data"]
        self.begin(value)
        flow = self.steps("args")
        self.assertEqual(["adversary"], [lens["key"] for lens in flow["tasks"][0]["lenses"]])
        out = self.loop(flow, {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        self.assertIn("review:value:r0:adversary", self.labels(out))
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))
        run = e.load(self.root)
        self.assertEqual(("VERIFIED", None), (run["tasks"]["value"]["status"], run["tasks"]["value"].get("gate_verified")))
        self.assertEqual(("value", "PASS"), (run["reviews"][-1]["task"], run["reviews"][-1]["verdict"]))

    def test_a_risky_task_whose_args_lost_its_review_is_blocked_at_finish(self):
        value = plan()
        value["tasks"][0]["risk"] = ["data"]
        self.begin(value)
        flow = self.steps("args")
        flow["tasks"][0]["lenses"] = []
        out = self.loop(flow, {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        result = self.result(out)
        self.assertEqual("BLOCKED", result["status"])
        self.assertIn("review_required", result["reason"])
        self.assertEqual("REPORTED", e.load(self.root)["tasks"]["value"]["status"])

    def test_a_task_runs_from_prepare_to_verified_with_journal_provenance(self):
        self.begin()
        out = self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0",
                          "review-open:value:r0", "review:value:r0:conformance", "review-close:value:r0", "finish:value"], self.labels(out))
        result = self.result(out)
        self.assertEqual(("PASS", 0), (result["status"], result["rounds"]), result.get("reason"))
        run = e.load(self.root)
        owner = run["tasks"]["value"]
        self.assertEqual("VERIFIED", owner["status"])
        self.assertTrue(owner["agent"]["actor"].startswith("workflow-agent:wf_loop-0001/"))
        self.assertEqual(result["patch"], owner["patch"]["path"])
        review = run["reviews"][-1]
        self.assertEqual(("PASS", "workflow-journal"), (review["verdict"], review["source"]))
        self.assertNotIn(owner["agent"]["actor"], review["reviewers"])

    def test_a_red_gate_is_reworked_under_the_engine_budget(self):
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}, "report": {"not_done": ["The value is a guess."]}}],
                                             "rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]})
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))
        self.assertIn("return:value:r0", self.labels(out))
        rework = self.prompt(out, "rework:value:L0r1")
        # The gate step sets no attempt_dir, so the prompt names no log folder.
        self.assertIn("Gate output (the last lines of each failing command):", rework)
        self.assertNotIn("full logs in", rework)
        self.assertIn("summary: Scripted fixture implementer", rework)
        # Open items come from the last implementer report, not the first one.
        self.assertEqual({"not_done": [], "questions": []}, self.result(out)["open"])
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual((1, "VERIFIED"), (owner["rework_rounds"], owner["status"]))
        self.assertEqual("code-fix", owner["rework_history"][0]["decision"])

    def test_implementer_prompts_and_the_task_contract_agree_with_the_loops_staging_rule(self):
        # The loop says `git add -A` and delete new scratch files; Delivery's brief, appended right after
        # it, and the task contract the implementer reads first must not say to stage by name.
        stage = "Stage every change you made inside your owned paths and nothing outside them."
        scratch = "Delete only scratch files you created; preserve any other unexpected file and report it."
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}}],
                                             "rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]})
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))
        for label in ("impl:value:L0", "rework:value:L0r1"):
            with self.subTest(prompt=label):
                prompt = self.prompt(out, label)
                self.assertIn("Finish with `git add -A` inside the worktree", prompt)
                self.assertIn(f"{stage} {scratch}", prompt)
                self.assertLess(prompt.index("git add -A"), prompt.index(stage))
                self.assertNotIn("Stage exact intended files", prompt)
                self.assertNotIn("Preserve any unexpected work", prompt)
        contract = json.loads((self.root / "tasks" / "value.json").read_text())
        self.assertIn(stage.rstrip("."), contract["limits"])
        self.assertIn(scratch.rstrip("."), contract["limits"])
        self.assertNotIn("Stage exact intended files", contract["limits"])
        self.assertIn(str(self.root / "tasks" / "value.json"), self.prompt(out, "impl:value:L0"))

    def test_a_review_fail_goes_back_through_the_engine(self):
        self.begin()
        defect = {"file": "value.txt", "line": 1, "kind": "behavior", "severity": "major", "summary": "Missing edge case.", "scenario": "Synthetic."}
        out = self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}],
                                             "review:value:r0:conformance": [{"verdict": "FAIL", "defects": [defect]}],
                                             "rework:value:L0r1": [{"write": {"value.txt": "after\n", "extra.txt": "x\n"}}]})
        # The rework staged a file outside the owned paths: the engine refuses the import and ends that dispatch.
        labels = self.labels(out)
        self.assertIn("rework:value:L0r2", labels)
        self.assertIn("Missing edge case", next(c["prompt"] for c in out["calls"] if c["label"] == "rework:value:L0r1"))
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual(["code-fix", "abandon"], [entry["decision"] for entry in owner["rework_history"][:2]])
        self.assertEqual(self.result(out)["status"] == "PASS", owner["status"] == "VERIFIED")

    def test_the_engine_budget_blocks_a_non_converging_task(self):
        self.begin()
        wrong = {"write": {"value.txt": "wrong\n"}}
        out = self.loop(self.steps("args"), {"impl:value:L0": [wrong], "rework:value:L0r1": [{"write": {"value.txt": "still wrong\n"}}]})
        result = self.result(out)
        self.assertEqual("BLOCKED", result["status"])
        self.assertIn("non_converging", result["reason"])
        self.assertEqual("BLOCKED", e.load(self.root)["state"])

    def test_an_implementer_that_fails_is_abandoned_and_redispatched(self):
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [None], "rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]})
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual(("abandon", 1), (owner["rework_history"][0]["decision"], owner["support_rounds"]))
        self.assertEqual(1, len(owner["rework_history"][0]["journal"]["failed"]))

    def test_a_dependent_is_prepared_on_the_verified_patch(self):
        self.begin(dependent_plan())
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}],
                                             "impl:notes:L0": [{"write": {"notes.txt": "notes\n"}}]})
        self.assertEqual(["PASS", "PASS"], [item["status"] for item in out["result"]["tasks"]])
        labels = self.labels(out)
        self.assertLess(labels.index("finish:value"), labels.index("prepare:notes"))
        worktree = Path(e.load(self.root)["tasks"]["notes"]["path"])
        self.assertEqual("after\n", (worktree / "value.txt").read_text())

    def test_a_side_effect_gate_without_authority_blocks_and_is_not_listed_for_agents(self):
        value = plan()
        value["tasks"][0]["gates"] = [gate(), gate(risk="external")]
        value["triggers"] = []
        self.begin(value)
        flow = self.steps("args")
        self.assertEqual(1, len(flow["tasks"][0]["gate"]))
        out = self.loop(flow, {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        result = self.result(out)
        self.assertEqual("BLOCKED", result["status"])
        self.assertIn("authorization_required", result["reason"])
        self.assertNotIn("return:value:r0", self.labels(out))

    def test_integrated_review_is_imported_for_the_integration(self):
        self.begin()
        self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        e.integrate(self.root)
        subprocess.run([sys.executable, "-B", str(SCRIPTS / "delivery.py"), "gate", "--run", str(self.root), "--case", "value-check"], check=True, capture_output=True)
        out = self.loop(self.steps("args", "--integration"), run_id="wf_loop-0002")
        self.assertEqual(["review-open:integration", "review:integration:conformance", "review-close:integration"], self.labels(out))
        self.assertEqual("PASS", out["result"]["integration"]["status"], out["result"]["integration"].get("reason"))
        review = e.load(self.root)["reviews"][-1]
        self.assertEqual((None, "PASS"), (review["task"], review["verdict"]))

    # ---- resuming a task the engine already holds

    def interrupted(self, content="after\n", report=None):
        """A loop whose host session stopped after the implementer's result was imported: the engine holds REPORTED."""
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": content}, "report": report or {}}],
                                             "gate:value:L0r0": [None]})
        self.assertEqual("BLOCKED", self.result(out)["status"])
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0"], self.labels(out))
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual("REPORTED", owner["status"])
        return owner

    def refused(self, *words):
        before = (self.root / "run.json").read_bytes()
        prep = self.steps("prepare", "--task", "value")
        self.assertEqual(1, prep["exit_code"], prep)
        self.assertNotIn("resume_at", prep)
        for word in words:
            self.assertIn(word, prep["output"] + prep.get("blocked", ""))
        self.assertEqual(before, (self.root / "run.json").read_bytes(), "a refused prepare must not change the run")
        out = self.loop(self.steps("args", "--task", "value"), run_id="wf_loop-0009")
        self.assertEqual(["prepare:value"], self.labels(out))
        self.assertEqual("BLOCKED", self.result(out)["status"])
        return prep

    def test_a_reported_task_resumes_at_the_gate_without_a_new_dispatch(self):
        held = {"not_done": ["Docs for the value are not written."], "questions": ["Keep the trailing newline?"]}
        before = self.interrupted(report=held)
        revision = e.load(self.root)["revision"]
        prep = self.steps("prepare", "--task", "value")
        self.assertEqual((0, "gate", before["path"], before["base_sha"]), (prep["exit_code"], prep["resume_at"], prep["worktree"], prep["head"]))
        self.assertEqual(revision, e.load(self.root)["revision"], "preparing a resume must not change the run")
        out = self.loop(self.steps("args", "--lens", "conformance"), run_id="wf_loop-0002")
        self.assertEqual(["prepare:value", "gate:value:L0r0", "review-open:value:r0", "review:value:r0:conformance",
                          "review-close:value:r0", "finish:value"], self.labels(out))
        result = self.result(out)
        self.assertEqual(("PASS", 0), (result["status"], result["rounds"]), result.get("reason"))
        run = e.load(self.root)
        owner = run["tasks"]["value"]
        self.assertEqual("VERIFIED", owner["status"])
        self.assertEqual((before["agent"], before["dispatches"], before["report"]["dispatch_id"]),
                         (owner["agent"], owner["dispatches"], owner["report"]["dispatch_id"]))
        self.assertTrue(owner["agent"]["actor"].startswith("workflow-agent:wf_loop-0001/"))
        self.assertEqual(result["patch"], owner["patch"]["path"])
        review = run["reviews"][-1]
        self.assertEqual(("PASS", "workflow-journal"), (review["verdict"], review["source"]))
        self.assertTrue(all(reviewer.startswith("workflow-agent:wf_loop-0002/") for reviewer in review["reviewers"]), review["reviewers"])
        # The reviewer is told the task resumed at the gate instead of "no report".
        prompt = self.prompt(out, "review:value:r0:conformance")
        self.assertIn("resumed at the gate", prompt)
        self.assertNotIn("returned no report", prompt)
        # The loop's open lists are empty after a resume; status shows the held report's items.
        self.assertEqual({"not_done": [], "questions": []}, result["open"])
        self.assertEqual(held, e.status(self.root)["tasks"]["value"]["open"])

    def test_a_resumed_task_with_a_red_gate_is_reworked_through_a_new_dispatch(self):
        self.interrupted("wrong\n")
        out = self.loop(self.steps("args"), {"rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]}, run_id="wf_loop-0002")
        self.assertEqual(["prepare:value", "gate:value:L0r0", "return:value:r0", "dispatch:value:r1", "rework:value:L0r1", "collect:value:r1"],
                         self.labels(out)[:6])
        self.assertNotIn("impl:value:L0", self.labels(out))
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual((1, "VERIFIED"), (owner["rework_rounds"], owner["status"]))
        rework = self.prompt(out, "rework:value:L0r1")
        self.assertIn("resumed at the gate", rework)
        self.assertNotIn("returned no report", rework)

    def test_a_reported_task_changed_after_its_report_is_refused(self):
        owner = self.interrupted()
        (Path(owner["path"]) / "value.txt").write_text("edited by hand\n")
        git(Path(owner["path"]), "add", "value.txt")
        self.refused("REPORTED", "changed since")

    def test_a_reported_task_in_a_blocked_run_is_refused(self):
        self.interrupted()
        e.block(self.root, "Synthetic fixture blocker.")
        prep = self.refused("Synthetic fixture blocker")
        self.assertIn("blocked", prep)

    def test_a_dispatched_task_is_refused_until_its_result_is_collected(self):
        self.begin()
        self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}], "collect:value:r0": [None]})
        self.assertEqual("DISPATCHED", e.load(self.root)["tasks"]["value"]["status"])
        self.refused("DISPATCHED", "task-import", "task-abandon")

    def test_a_reported_task_whose_worker_committed_cannot_resume(self):
        owner = self.interrupted()
        git(Path(owner["path"]), "commit", "-m", "A worker committed after its report")
        self.refused("REPORTED", "cannot resume", "task_commit_forbidden")
        self.assertEqual("REPORTED", e.load(self.root)["tasks"]["value"]["status"])

    def test_a_reported_task_whose_worktree_is_gone_cannot_resume(self):
        owner = self.interrupted()
        shutil.rmtree(owner["path"])
        prep = self.refused("REPORTED", "cannot resume")
        self.assertNotIn("Traceback", prep["output"])

    def test_a_reported_task_outside_unintegrated_implementation_is_refused(self):
        self.interrupted()
        sys.path.insert(0, str(SCRIPTS))
        import workflow_steps
        real = e.load(self.root)
        before = (self.root / "run.json").read_bytes()
        cases = {"VERIFYING": None, "IMPLEMENTING": {"path": "/integration", "branch": "delivery/integration", "base_sha": real["base_sha"]}}
        for state, integration in cases.items():
            with self.subTest(state=state, integrated=bool(integration)):
                view = {**real, "state": state, "integration": integration}
                with mock.patch.object(e, "load", return_value=view):
                    out = workflow_steps.step_prepare(mock.Mock(run=str(self.root), task="value"))
                self.assertEqual(1, out["exit_code"], out)
                self.assertNotIn("resume_at", out)
                self.assertIn(f"the run is {state}", out["output"])
                self.assertEqual(bool(integration), "and integrated" in out["output"])
                self.assertIn("active, unintegrated implementation", out["output"])
        self.assertEqual(before, (self.root / "run.json").read_bytes())

    def test_a_reported_task_with_a_returned_fail_review_is_refused_before_and_after_its_harvest(self):
        self.begin()
        defect = {"file": "value.txt", "line": 1, "kind": "behavior", "severity": "major", "summary": "Missing edge case.", "scenario": "Synthetic."}
        # The reviewer returned a FAIL, then the loop stopped before review-close imported it.
        out = self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}],
                                             "review:value:r0:conformance": [{"verdict": "FAIL", "defects": [defect]}],
                                             "review-close:value:r0": [None]})
        self.assertEqual("BLOCKED", self.result(out)["status"])
        run = e.load(self.root)
        self.assertEqual(("REPORTED", []), (run["tasks"]["value"]["status"], run.get("harvested_reviews", [])))
        self.refused("unanswered FAIL", "task-rework")
        # Once an ordinary command harvests the FAIL, it guards the same content.
        e.block(self.root, "Synthetic fixture blocker.")
        e.resume(self.root, "Synthetic fixture resolution.")
        run = e.load(self.root)
        self.assertEqual(["FAIL"], [receipt["verdict"] for receipt in run["harvested_reviews"]])
        self.assertEqual("REPORTED", run["tasks"]["value"]["status"])
        self.refused("unanswered FAIL", "workflow-agent:wf_loop-0001/")

    def test_a_reported_task_is_refused_while_a_journal_with_its_verdict_is_unreadable(self):
        self.begin()
        defect = {"file": "value.txt", "line": 1, "kind": "behavior", "severity": "major", "summary": "Missing edge case.", "scenario": "Synthetic."}
        self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}],
                                       "review:value:r0:conformance": [{"verdict": "FAIL", "defects": [defect]}],
                                       "review-close:value:r0": [None]})
        self.assertEqual("REPORTED", e.load(self.root)["tasks"]["value"]["status"])
        journal = self.host_root / "fixture-project" / "fixture-session" / "subagents" / "workflows" / "wf_loop-0001" / "journal.jsonl"
        mode = journal.stat().st_mode
        journal.chmod(0)
        self.addCleanup(journal.chmod, mode)
        # The FAIL sits in a journal no harvest can read, so nothing proves the content is unanswered.
        self.refused("harvest_incomplete", str(journal), "restore read access")
        journal.chmod(mode)
        self.refused("unanswered FAIL")

    # ---- relays that keep only the fields their schema requires

    def test_relays_that_keep_only_required_fields_still_verify_a_reviewed_task(self):
        self.begin()
        out = self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]},
                        relay_keeps="required")
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0",
                          "review-open:value:r0", "review:value:r0:conformance", "review-close:value:r0", "finish:value"], self.labels(out))
        result = self.result(out)
        self.assertEqual(("PASS", 0), (result["status"], result["rounds"]), result.get("reason"))
        self.assertEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])
        collect = next(call["result"] for call in out["calls"] if call["label"] == "collect:value:r0")
        self.assertEqual(set(self.steps("args")["schemas"]["step"]["required"]), set(collect))
        self.assertIs(True, collect["accepted"])

    def test_relays_that_keep_only_required_fields_still_verify_a_risky_task_and_a_red_gate(self):
        value = plan()
        value["tasks"][0]["risk"] = ["data"]
        self.begin(value)
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}}],
                                             "rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]}, relay_keeps="required")
        labels = self.labels(out)
        self.assertIn("return:value:r0", labels)
        self.assertIn("review:value:r1:adversary", labels)
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual((1, "VERIFIED"), (owner["rework_rounds"], owner["status"]))

    def test_relays_and_reports_that_keep_only_required_fields_carry_a_passed_tasks_open_items(self):
        self.begin()
        items = {"not_done": ["The empty-input case is not handled."], "questions": ["Should value.txt keep its newline?"]}
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}, "report": items}]},
                        relay_keeps="required")
        result = self.result(out)
        self.assertEqual("PASS", result["status"], result.get("reason"))
        self.assertEqual(items, result["open"])
        gate_result = next(call["result"] for call in out["calls"] if call["label"] == "gate:value:L0r0")
        self.assertEqual("", gate_result["attempt_dir"])
        owner = e.load(self.root)["tasks"]["value"]
        self.assertEqual(items, {key: owner["report"][key] for key in items})
        self.assertEqual(items, e.status(self.root)["tasks"]["value"]["open"])

    def test_a_relay_that_drops_the_optional_resume_at_blocks_without_a_second_implementer_and_a_rerun_resumes(self):
        # resume_at stays optional (workflow_steps.STEP explains why): dropping it costs one BLOCKED loop, not the task.
        self.interrupted()
        out = self.loop(self.steps("args"), run_id="wf_loop-0002", relay_keeps="required")
        self.assertEqual(["prepare:value", "dispatch:value:r0"], self.labels(out))
        self.assertEqual("BLOCKED", self.result(out)["status"])
        self.assertIn("refused the dispatch", self.result(out)["reason"])
        self.assertEqual("REPORTED", e.load(self.root)["tasks"]["value"]["status"])
        out = self.loop(self.steps("args"), run_id="wf_loop-0003")
        self.assertEqual(["prepare:value", "gate:value:L0r0", "finish:value"], self.labels(out))
        self.assertEqual("PASS", self.result(out)["status"], self.result(out).get("reason"))

    # ---- relays that return an empty text as a text of two quote characters
    #
    # A live relay returned every empty text a step printed (`"blocked": ""` among them) as '""'. The
    # 1.10.0 loop (orchestrate 0.13.0) read that `blocked` as a reason and ended a healthy task BLOCKED
    # before its gate; the 0.13.1 loop reads a relayed text of only quote marks as empty.

    def relayed(self, out, label):
        return next(call["result"] for call in out["calls"] if call["label"] == label)

    def test_relays_that_quote_empty_texts_still_verify_a_reviewed_task_through_a_red_gate(self):
        self.begin()
        out = self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}}],
                                                                       "rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]},
                        relay_quotes_empty=True)
        result = self.result(out)
        self.assertEqual(("PASS", "", 1), (result["status"], result["reason"], result.get("rounds")), result.get("reason"))
        # Every relayed step of a task: prepare, dispatch, collect, gate, return, review-open, review-close, finish.
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0", "return:value:r0",
                          "dispatch:value:r1", "rework:value:L0r1", "collect:value:r1", "gate:value:L0r1",
                          "review-open:value:r1", "review:value:r1:conformance", "review-close:value:r1", "finish:value"], self.labels(out))
        for label in ("prepare:value", "dispatch:value:r0", "collect:value:r0", "gate:value:L0r0", "return:value:r0",
                      "review-open:value:r1", "review-close:value:r1", "finish:value"):
            with self.subTest(relayed=label):
                self.assertEqual('""', self.relayed(out, label)["blocked"])
        self.assertEqual(("", ""), (result["gate"]["blocked"], result["gate"]["attempt_dir"]))
        run = e.load(self.root)
        self.assertEqual(("VERIFIED", 1), (run["tasks"]["value"]["status"], run["tasks"]["value"]["rework_rounds"]))
        self.assertEqual(("value", "PASS"), (run["reviews"][-1]["task"], run["reviews"][-1]["verdict"]))

    def test_relays_that_quote_empty_texts_still_verify_a_plain_task_and_the_integrated_review(self):
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]}, relay_quotes_empty=True)
        result = self.result(out)
        self.assertEqual(("PASS", ""), (result["status"], result["reason"]), result.get("reason"))
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0", "finish:value"], self.labels(out))
        self.assertEqual('""', self.relayed(out, "collect:value:r0")["blocked"])
        self.assertEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])
        e.integrate(self.root)
        subprocess.run([sys.executable, "-B", str(SCRIPTS / "delivery.py"), "gate", "--run", str(self.root), "--case", "value-check"], check=True, capture_output=True)
        out = self.loop(self.steps("args", "--integration"), run_id="wf_loop-0002", relay_quotes_empty=True)
        integration = out["result"]["integration"]
        self.assertEqual(("PASS", ""), (integration["status"], integration["reason"]), integration.get("reason"))
        self.assertEqual(["review-open:integration", "review:integration:conformance", "review-close:integration"], self.labels(out))
        self.assertEqual(('""', '""'), (self.relayed(out, "review-open:integration")["blocked"], self.relayed(out, "review-close:integration")["blocked"]))
        review = e.load(self.root)["reviews"][-1]
        self.assertEqual((None, "PASS"), (review["task"], review["verdict"]))

    def test_relays_that_quote_empty_texts_keep_a_real_blocked_reason(self):
        # The engine's budget reason is real text, so it still ends the task with that reason.
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}}],
                                             "rework:value:L0r1": [{"write": {"value.txt": "still wrong\n"}}]}, relay_quotes_empty=True)
        result = self.result(out)
        self.assertEqual("BLOCKED", result["status"])
        self.assertIn("non_converging", result["reason"])
        self.assertEqual("BLOCKED", e.load(self.root)["state"])

    # ---- relays that return every top-level text as its JSON token, quote marks included
    #
    # In a live run through the 1.10.1 loop (orchestrate 0.13.1) three of five gate answers came back
    # with every top-level text wrapped: an empty text as '""' and the commit hash and staged tree with
    # a quote mark at each end, while the texts inside `results` stayed plain. That loop emptied the
    # quote-only texts but kept the quoted hash, reported a correct task's HEAD as moved and sent it to
    # rework until the budget blocked it. The 1.10.2 loop (orchestrate 0.13.2) reads a relayed JSON text
    # literal as the text it encodes.

    def assert_wrapped(self, out, label, *fields):
        answer = self.relayed(out, label)
        for field in fields:
            with self.subTest(relayed=label, field=field):
                text = answer[field]
                self.assertTrue(len(text) >= 2 and text[0] == '"' and text[-1] == '"', text)
                self.assertNotEqual(text, json.loads(text))

    def test_relays_that_quote_every_text_still_verify_a_reviewed_task_through_a_red_gate(self):
        self.begin()
        out = self.loop(self.steps("args", "--lens", "conformance"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}}],
                                                                       "rework:value:L0r1": [{"write": {"value.txt": "after\n"}}]},
                        relay_quotes_texts=True)
        result = self.result(out)
        self.assertEqual(("PASS", "", 1), (result["status"], result["reason"], result.get("rounds")), result.get("reason"))
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0", "return:value:r0",
                          "dispatch:value:r1", "rework:value:L0r1", "collect:value:r1", "gate:value:L0r1",
                          "review-open:value:r1", "review:value:r1:conformance", "review-close:value:r1", "finish:value"], self.labels(out))
        for label in ("prepare:value", "dispatch:value:r0", "collect:value:r0", "gate:value:L0r0", "return:value:r0",
                      "gate:value:L0r1", "review-open:value:r1", "review-close:value:r1", "finish:value"):
            self.assert_wrapped(out, label, "blocked")
        self.assert_wrapped(out, "prepare:value", "worktree", "head")
        self.assert_wrapped(out, "gate:value:L0r1", "head", "tree")
        # The red gate's rework names the gate failure, not a moved HEAD, and the prompt carries plain paths.
        rework = self.prompt(out, "rework:value:L0r1")
        self.assertNotIn("HEAD moved", rework)
        owner = e.load(self.root)["tasks"]["value"]
        self.assertIn(f"work only inside the worktree '{owner['path']}'", rework)
        self.assertEqual(json.loads(self.relayed(out, "gate:value:L0r1")["head"]), result["gate"]["head"])
        self.assertEqual(("", ""), (result["gate"]["blocked"], result["gate"]["attempt_dir"]))
        run = e.load(self.root)
        self.assertEqual(("VERIFIED", 1), (run["tasks"]["value"]["status"], run["tasks"]["value"]["rework_rounds"]))
        self.assertEqual(("value", "PASS"), (run["reviews"][-1]["task"], run["reviews"][-1]["verdict"]))

    def test_relays_that_quote_every_text_still_verify_a_plain_task_and_the_integrated_review(self):
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]}, relay_quotes_texts=True)
        result = self.result(out)
        self.assertEqual(("PASS", "", 0), (result["status"], result["reason"], result.get("rounds")), result.get("reason"))
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0", "finish:value"], self.labels(out))
        self.assert_wrapped(out, "gate:value:L0r0", "blocked", "head", "tree", "attempt_dir", "tail")
        # Texts inside the gate's results stay plain, as in the live answers.
        self.assertFalse(self.relayed(out, "gate:value:L0r0")["results"][0]["outcome"].startswith('"'))
        self.assertEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])
        e.integrate(self.root)
        subprocess.run([sys.executable, "-B", str(SCRIPTS / "delivery.py"), "gate", "--run", str(self.root), "--case", "value-check"], check=True, capture_output=True)
        out = self.loop(self.steps("args", "--integration"), run_id="wf_loop-0002", relay_quotes_texts=True)
        integration = out["result"]["integration"]
        self.assertEqual(("PASS", ""), (integration["status"], integration["reason"]), integration.get("reason"))
        self.assertEqual(["review-open:integration", "review:integration:conformance", "review-close:integration"], self.labels(out))
        self.assert_wrapped(out, "review-open:integration", "blocked")
        self.assert_wrapped(out, "review-close:integration", "blocked")
        review = e.load(self.root)["reviews"][-1]
        self.assertEqual((None, "PASS"), (review["task"], review["verdict"]))

    def test_gate_relays_that_quote_every_text_as_in_the_live_run_do_not_send_a_correct_task_to_rework(self):
        # Only the gate answers wrapped, as in the live run: the starting commit arrives plain from prepare.
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]}, relay_quotes_texts=["gate"])
        result = self.result(out)
        self.assertEqual(("PASS", "", 0), (result["status"], result["reason"], result.get("rounds")), result.get("reason"))
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0", "gate:value:L0r0", "finish:value"], self.labels(out))
        self.assertFalse(self.relayed(out, "prepare:value")["head"].startswith('"'))
        self.assert_wrapped(out, "gate:value:L0r0", "head", "tree", "blocked")
        self.assertEqual(self.relayed(out, "prepare:value")["head"], json.loads(self.relayed(out, "gate:value:L0r0")["head"]))
        self.assertEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])

    def test_relays_that_quote_every_text_still_resume_a_reported_task_at_the_gate(self):
        # prepare's resume_at arrives as '"gate"'; the task resumes at its gate without a second dispatch.
        self.interrupted()
        out = self.loop(self.steps("args"), run_id="wf_loop-0002", relay_quotes_texts=True)
        self.assert_wrapped(out, "prepare:value", "resume_at", "worktree", "head", "blocked")
        self.assertEqual(["prepare:value", "gate:value:L0r0", "finish:value"], self.labels(out))
        result = self.result(out)
        self.assertEqual(("PASS", "", 0), (result["status"], result["reason"], result.get("rounds")), result.get("reason"))
        self.assertEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])

    def relayed_reasons(self, out):
        """The non-empty `blocked` texts of every relayed answer, a wrapped one read as the text its JSON token encodes."""
        texts = [call["result"]["blocked"] for call in out["calls"] if call["label"].split(":")[0] in RELAYED and call["result"]]
        return [reason for reason in (json.loads(text) if text.startswith('"') else text for text in texts) if reason]

    def test_relays_that_quote_every_text_still_stop_a_task_whose_worker_committed(self):
        # Delivery's engine refuses a commit in the task worktree when the result is collected (and a
        # gate refuses it again), so the loop's own moved-HEAD check is a second line behind it. The
        # wrapped refusal must still stop the task, with the engine's text and no added quote marks.
        # Prepare's answer stays plain so a loop that keeps a quoted worktree path still reaches collect.
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}, "commit": "A worker committed its work"}]},
                        relay_quotes_texts=AFTER_PREPARE)
        self.assertEqual(["prepare:value", "dispatch:value:r0", "impl:value:L0", "collect:value:r0"], self.labels(out))
        self.assert_wrapped(out, "collect:value:r0", "blocked")
        result = self.result(out)
        self.assertEqual("BLOCKED", result["status"])
        self.assertEqual(json.loads(self.relayed(out, "collect:value:r0")["blocked"]), result["reason"])
        self.assertIn("task_commit_forbidden", result["reason"])
        self.assertFalse(result["reason"].startswith('"') or result["reason"].endswith('"'), result["reason"])
        self.assertNotEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])

    def test_relays_that_quote_every_text_keep_a_real_blocked_reason_without_quote_marks(self):
        # Prepare's answer stays plain, as in the commit test above; every later relay wraps its texts.
        self.begin()
        out = self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "wrong\n"}}],
                                             "rework:value:L0r1": [{"write": {"value.txt": "still wrong\n"}}]}, relay_quotes_texts=AFTER_PREPARE)
        result = self.result(out)
        self.assertEqual("BLOCKED", result["status"])
        self.assertIn("non_converging", result["reason"])
        self.assertFalse(result["reason"].startswith('"') or result["reason"].endswith('"'), result["reason"])
        # The relay wrapped the reason; the task ends with exactly the text inside the quote marks.
        self.assertTrue(any(call["result"]["blocked"].startswith('"non_converging') for call in out["calls"]
                            if call["label"].split(":")[0] in RELAYED and call["result"]), "the relay must wrap the budget reason")
        self.assertIn(result["reason"], self.relayed_reasons(out))
        self.assertEqual("BLOCKED", e.load(self.root)["state"])

    def test_a_verified_task_is_refused(self):
        self.begin()
        self.loop(self.steps("args"), {"impl:value:L0": [{"write": {"value.txt": "after\n"}}]})
        self.assertEqual("VERIFIED", e.load(self.root)["tasks"]["value"]["status"])
        self.refused("VERIFIED")


class StepSchemaTests(unittest.TestCase):
    """A relay returns structured output against its schema, so every field the loop reads must be listed."""

    def setUp(self):
        sys.path.insert(0, str(SCRIPTS))
        import workflow_steps
        self.steps = workflow_steps
        self.source = LOOP.read_text(encoding="utf-8")

    def reads(self, names, text=None):
        text = self.source if text is None else text
        fields = set()
        for name in names:
            fields |= set(re.findall(rf"(?<![\w.]){name}\.(\w+)", text))
            if re.search(rf"blockedBy\({name}\)", text):
                fields.add("blocked")
        return fields

    def assert_listed(self, schema, fields, optional=()):
        missing = sorted(fields - set(schema["properties"]))
        self.assertEqual([], missing, f"the loop reads fields its schema drops: {missing}")
        # A relay may leave out any field the schema does not require, and the loop reads a missing field as a refusal.
        loose = sorted(fields - set(schema["required"]) - set(optional))
        self.assertEqual([], loose, f"the loop reads fields its schema does not require: {loose}")

    def test_every_field_the_loop_reads_from_a_recorded_step_is_in_the_step_schema(self):
        authority = self.source[self.source.index("function record("):]
        names = set(re.findall(r"(?:const |let )?\b(\w+) = await record\(", authority))
        self.assertTrue({"prep", "reg", "got", "back", "open", "close"} <= names, names)
        fields = self.reads(names, authority)
        self.assertTrue({"worktree", "head", "branch", "spec_sha256", "dispatch", "accepted", "tokens", "verdict", "resume_at"} <= fields, fields)
        self.assert_listed(self.steps.STEP, fields, optional={"resume_at"})

    def test_the_step_schema_requires_every_printed_default_and_only_resume_at_is_optional(self):
        step = self.steps.STEP
        self.assertEqual(list(self.steps.STEP_DEFAULTS), step["required"])
        self.assertEqual({"resume_at"}, set(step["properties"]) - set(step["required"]))
        self.assertTrue(set(step["required"]) <= set(step["properties"]))
        types = {"integer": int, "string": str, "boolean": bool, "object": dict}
        for key, value in self.steps.STEP_DEFAULTS.items():
            self.assertIsInstance(value, types[step["properties"][key]["type"]], key)
        for schema in (self.steps.GATE, self.steps.FINISH):
            self.assertIn("blocked", schema["required"])

    def test_every_field_the_loop_reads_from_a_gate_or_finish_is_in_its_schema(self):
        self.assertIn("attempt_dir", self.reads(["gate"]))
        self.assert_listed(self.steps.GATE, self.reads(["gate"]))
        self.assert_listed(self.steps.FINISH, self.reads(["finish"]))
        defects = self.source[self.source.index("function gateDefects("):self.source.index("\n}\n", self.source.index("function gateDefects("))]
        self.assert_listed(self.steps.GATE["properties"]["results"]["items"], self.reads(["r"], defects))

    def test_the_open_items_the_loop_reads_from_a_report_are_required_in_the_report_schema(self):
        start = self.source.index("const openItems = ")
        fields = self.reads(["report"], self.source[start:self.source.index("\n})\n", start)])
        self.assertEqual({"not_done", "questions"}, fields)
        self.assert_listed(self.steps.REPORT, fields)
        for key in fields:
            self.assertEqual({"type": "array", "items": self.steps.TEXT}, self.steps.REPORT["properties"][key])
            self.assertIn(key, self.steps.REPORT_FORMAT)

    def test_the_loop_uses_only_schemas_the_args_ship(self):
        authority = self.source[self.source.index("function record("):]
        used = set(re.findall(r"A\.schemas\.(\w+)", authority))
        self.assertTrue(used <= {"step", "gate", "finish", "verdict", "report"}, used)


class StepClassificationTests(unittest.TestCase):
    """Which engine refusals block the task and which send it back to rework (engine calls mocked)."""

    def setUp(self):
        sys.path.insert(0, str(SCRIPTS))
        import workflow_steps
        self.steps = workflow_steps
        self.args = mock.Mock(run="/run", task="value", label="task-value-r0", reason="r", key=None)

    def test_a_gate_refusal_blocks_instead_of_counting_as_a_red_gate(self):
        plan_run = {"plan": {"tasks": [{"id": "value", "paths": ["value.txt"], "gates": [gate()]}]}, "tasks": {"value": {"path": "/wt"}}}
        with mock.patch.object(self.steps, "run_state", return_value=plan_run), \
                mock.patch.object(self.steps, "delivery", return_value=(False, {"code": "resource_recovery_required", "message": "recover job"})):
            out = self.steps.step_gate(self.args)
        self.assertIn("resource_recovery_required", out["blocked"])
        self.assertEqual(set(self.steps.GATE["required"]), set(out))
        self.assertEqual("", out["attempt_dir"])

    def test_the_gate_step_passes_each_planned_gate_timeout(self):
        gates = [{**gate(), "timeout": 1200}, gate()]
        plan_run = {"plan": {"tasks": [{"id": "value", "paths": ["value.txt"], "gates": gates}]}, "tasks": {"value": {"path": "/wt"}}}
        calls = []
        def fake(*arguments):
            calls.append(arguments)
            return True, {"passed": True, "unchanged": True, "outcome": "ok", "exit_code": 0, "log": "/log"}
        with mock.patch.object(self.steps, "run_state", return_value=plan_run), \
                mock.patch.object(self.steps, "delivery", side_effect=fake), \
                mock.patch.object(self.steps, "git", return_value=(1, "")), \
                mock.patch.object(self.steps, "worktree_state", return_value={"unstaged": [], "untracked": [], "outside_scope": []}):
            out = self.steps.step_gate(self.args)
        self.assertEqual(0, out["exit_code"])
        self.assertEqual(["--timeout", "1200"], list(calls[0][-2:]))
        self.assertNotIn("--timeout", calls[1])

    def test_a_journal_problem_blocks_without_abandoning(self):
        calls = []
        def fake(*arguments):
            calls.append(arguments[0])
            return False, {"code": "journal_missing", "message": "no host root"}
        with mock.patch.object(self.steps, "delivery", side_effect=fake):
            out = self.steps.step_collect(self.args)
        self.assertEqual((["task-import"], False), (calls, out["accepted"]))
        self.assertIn("journal_missing", out["blocked"])

    def test_a_refused_result_is_abandoned_and_reworked(self):
        calls = []
        def fake(*arguments):
            calls.append(arguments[0])
            if arguments[0] == "task-import":
                return False, {"code": "scope_violation", "message": "outside"}
            return True, {"tasks": {"value": {"status": "REWORK"}}}
        with mock.patch.object(self.steps, "delivery", side_effect=fake), mock.patch.object(self.steps, "blocker", return_value=""):
            out = self.steps.step_collect(self.args)
        self.assertEqual((["task-import", "task-abandon"], False, None), (calls, out["accepted"], out.get("blocked")))

    def test_a_reported_task_with_an_unanswered_fail_on_its_content_is_not_resumed(self):
        import run_engine
        run = {"state": "IMPLEMENTING", "integration": None, "tasks": {"value": {"status": "REPORTED", "path": "/wt", "branch": "b", "base_sha": "s",
                                                                                 "attempt": 1, "report": {"snapshot": {}}}}}
        with mock.patch.object(self.steps, "run_state", return_value=run), mock.patch.object(run_engine, "load", return_value=run), \
                mock.patch.object(run_engine, "snapshot", return_value={"content": "c", "base_sha": "s"}), \
                mock.patch.object(run_engine, "evidence_current", return_value=True), \
                mock.patch.object(run_engine, "_unoverridden_failures", return_value=[{"actor": "workflow-agent:wf_x/a1"}]):
            out = self.steps.step_prepare(self.args)
        self.assertEqual(1, out["exit_code"])
        self.assertNotIn("resume_at", out)
        self.assertIn("FAIL", out["output"])

    def printed(self, argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, self.steps.main(argv))
        return json.loads(out.getvalue())

    def test_every_recorded_step_prints_every_required_field_on_success_and_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tasks").mkdir()
            (Path(tmp) / "tasks" / "value.json").write_text("{}")
            owner = {"attempt": 1, "path": "/wt", "branch": "b", "base_sha": "s"}
            replies = {
                "task-prepare": {"tasks": {"value": owner}},
                "task-register": {"tasks": {"value": {"agent": {"dispatch_id": "d-1"}}}},
                "task-import": {},
                "task-rework": {"tasks": {"value": {"rework_rounds": 1}}},
                "review-token": {"token": "tok"},
                "review-import": {"reviews": [{"task": "value", "verdict": "PASS", "reviewers": ["r"]}]},
            }
            steps = {
                "prepare": (["prepare", "--task", "value"], {"worktree": "/wt", "head": "s", "branch": "b"}),
                "dispatch": (["dispatch", "--task", "value"], {"dispatch": "d-1"}),
                "collect": (["collect", "--task", "value"], {"accepted": True}),
                "rework": (["rework", "--task", "value", "--reason", "r"], {}),
                "review-open": (["review-open", "--task", "value", "--lens", "conformance"], {"tokens": {"conformance": "tok"}}),
                "review-close": (["review-close", "--task", "value", "--lens", "conformance"], {"verdict": "PASS"}),
            }
            self.assertEqual(self.steps.RECORDED, set(steps))
            for ok in (True, False):
                for name, (argv, own) in steps.items():
                    with self.subTest(step=name, ok=ok), \
                            mock.patch.object(self.steps, "run_state", return_value={"tasks": {}}), \
                            mock.patch.object(self.steps, "blocker", return_value=""), \
                            mock.patch.object(self.steps, "delivery",
                                              side_effect=lambda *a: (True, replies[a[0]]) if ok else (False, {"code": "refused", "message": "no"})):
                        out = self.printed(["--run", tmp, *argv])
                        self.assertEqual(set(self.steps.STEP["required"]), set(out) - {"resume_at"})
                        self.assertEqual(0 if ok else 1, out["exit_code"], out)
                        if ok:
                            self.assertEqual(own, {key: out[key] for key in own})
                        else:
                            self.assertIn("refused: no", out["output"])
                            self.assertIs(False, out["accepted"])

    def test_gate_and_finish_print_an_empty_blocked_when_nothing_blocks(self):
        plan_run = {"plan": {"tasks": [{"id": "value", "paths": ["value.txt"], "gates": [gate()]}]}, "tasks": {"value": {"path": "/wt"}}}
        receipt = {"passed": True, "unchanged": True, "outcome": "ok", "exit_code": 0, "log": "/log"}
        clean = {"unstaged": [], "untracked": [], "outside_scope": []}
        with mock.patch.object(self.steps, "run_state", return_value=plan_run), \
                mock.patch.object(self.steps, "delivery", return_value=(True, receipt)), \
                mock.patch.object(self.steps, "git", return_value=(0, "tree\n")), \
                mock.patch.object(self.steps, "worktree_state", return_value=clean):
            out = self.printed(["--run", "/run", "gate", "--task", "value"])
        self.assertEqual((0, "", ""), (out["exit_code"], out["blocked"], out["attempt_dir"]))
        self.assertTrue(set(self.steps.GATE["required"]) <= set(out))
        with mock.patch.object(self.steps, "task_owner", return_value={"status": "REWORK", "path": "/wt"}), \
                mock.patch.object(self.steps, "git", return_value=(0, "tree\n")), \
                mock.patch.object(self.steps, "paths", return_value=[]):
            out = self.printed(["--run", "/run", "finish", "--task", "value"])
        self.assertEqual((1, ""), (out["verify_clean_exit"], out["blocked"]))
        self.assertTrue(set(self.steps.FINISH["required"]) <= set(out))

    def red_gate_tail(self, log_lines, gates=1, readable=True):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "gate.log"
            if readable:
                log.write_text("".join(f"line {n}\n" for n in range(1, log_lines + 1)))
            plan_run = {"plan": {"tasks": [{"id": "value", "paths": ["value.txt"], "gates": [gate()] * gates}]},
                        "tasks": {"value": {"path": "/wt"}}}
            receipt = {"passed": False, "unchanged": True, "outcome": "failed", "exit_code": 1, "log": str(log)}
            with mock.patch.object(self.steps, "run_state", return_value=plan_run), \
                    mock.patch.object(self.steps, "delivery", return_value=(True, receipt)) as called, \
                    mock.patch.object(self.steps, "git", return_value=(0, "tree\n")), \
                    mock.patch.object(self.steps, "worktree_state", return_value={"unstaged": [], "untracked": [], "outside_scope": []}):
                out = self.steps.step_gate(self.args)
            self.assertEqual(1, called.call_count, "the gate step stops at the first red gate")
            self.assertEqual((1, ""), (out["exit_code"], out["attempt_dir"]))
            return out["tail"].splitlines(), str(log)

    def test_a_red_gate_tail_says_when_earlier_log_lines_were_cut_and_where_the_full_log_is(self):
        lines, log = self.red_gate_tail(55, gates=3)
        self.assertEqual(f"(the last 40 of 55 log lines; full log: {log})", lines[1])
        self.assertEqual([f"line {n}" for n in range(16, 56)], lines[2:42])
        self.assertEqual("(2 later planned gate(s) did not run after this failure)", lines[-1])
        self.assertEqual(43, len(lines))

    def test_a_short_red_gate_log_on_the_last_gate_has_no_markers(self):
        lines, _ = self.red_gate_tail(3)
        self.assertEqual(["line 1", "line 2", "line 3"], lines[1:])
        lines, _ = self.red_gate_tail(40)
        self.assertEqual(41, len(lines))
        self.assertFalse([line for line in lines if line.startswith("(")])

    def test_an_unreadable_gate_log_is_named_in_the_tail(self):
        lines, log = self.red_gate_tail(0, gates=2, readable=False)
        self.assertTrue(lines[1].startswith(f"(the gate log {log} could not be read: "), lines)
        self.assertEqual("(1 later planned gate(s) did not run after this failure)", lines[2])

    def test_an_unexpected_error_prints_an_object_every_step_schema_accepts(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch("sys.stdout") as stdout:
            code = self.steps.main(["--run", tmp, "gate", "--task", "value"])
        out = json.loads("".join(call.args[0] for call in stdout.write.call_args_list))
        self.assertEqual(2, code)
        for schema in (self.steps.GATE, self.steps.FINISH, self.steps.STEP):
            self.assertTrue(set(schema["required"]) <= set(out), schema["required"])
        self.assertEqual("", out["attempt_dir"])


class ReportOpenItemsTests(unittest.TestCase):
    """The engine's report check for the optional open items, and what status shows."""

    def report(self, **extra):
        return {"summary": "Changed the value.", "source_event": "fixture-event", "tests": [], "limitations": [], **extra}

    def test_missing_or_empty_open_items_are_accepted(self):
        e.validate_report(self.report())
        e.validate_report(self.report(not_done=[], questions=[]))
        e.validate_report(self.report(not_done=["Docs are not written."], questions=["Keep the newline?"]))

    def test_malformed_open_items_are_refused(self):
        cases = [({"not_done": "Docs are not written."}, "invalid_report"), ({"questions": None}, "invalid_report"),
                 ({"not_done": [""]}, "missing_text"), ({"questions": ["   "]}, "missing_text"), ({"not_done": [3]}, "missing_text")]
        for extra, code in cases:
            with self.subTest(extra=extra), self.assertRaises(e.RunError) as refused:
                e.validate_report(self.report(**extra))
            self.assertEqual(code, refused.exception.code)

    def test_status_open_items_are_empty_without_a_report_or_items(self):
        empty = {"not_done": [], "questions": []}
        self.assertEqual(empty, e.open_items(None))
        self.assertEqual(empty, e.open_items(self.report()))
        self.assertEqual({"not_done": ["x"], "questions": []}, e.open_items(self.report(not_done=["x"])))


if __name__ == "__main__":
    unittest.main()
