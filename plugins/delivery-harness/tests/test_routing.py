"""Per-task routing: plan tier fields, the loop arguments they produce, and the execution path."""
from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest import mock

from tests.test_run_engine import RunFixture, SCRIPTS, e, plan

import sys
sys.path.insert(0, str(SCRIPTS))
import workflow_steps as w  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM = ROOT.parents[1] / "upstream/orchestrate/skill/routing.json"


def tiered(**fields):
    value = plan()
    value["tasks"][0].update(fields)
    return value


def two_tasks(**second):
    value = plan()
    extra = json.loads(json.dumps(value["tasks"][0]))
    extra.update(id="notes", title="Write notes", paths=["notes.txt"], **second)
    value["tasks"].append(extra)
    return value


class RoutingTableTests(unittest.TestCase):
    def test_the_table_equals_the_pinned_orchestrate_routing(self):
        if not UPSTREAM.is_file():
            self.skipTest("upstream submodule is not initialized (package test)")
        upstream = json.loads(UPSTREAM.read_text())
        ours = w.routing()
        for key in ("tiers", "reviewer_default_tier", "adversary", "utility"):
            self.assertEqual(upstream["claude"][key], ours[key], key)
        self.assertEqual((upstream["risky_tags"], upstream["risk_tags"]), (ours["risky_tags"], ours["risk_tags"]))

    def test_a_missing_or_malformed_table_is_a_run_error_only_for_routed_plans(self):
        good = json.loads(e.ROUTING_FILE.read_text())
        bad_tables = {"missing": None, "not json": "{", "no tiers": json.dumps({**good, "tiers": {}}),
                      "bool reviewer tier": json.dumps({**good, "reviewer_default_tier": True}),
                      "risky outside risk": json.dumps({**good, "risky_tags": ["speed"]})}
        for name, content in bad_tables.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "routing.json"
                if content is not None:
                    path.write_text(content)
                with mock.patch.object(e, "ROUTING_FILE", path):
                    with self.assertRaises(e.RunError) as caught:
                        e.validate_plan(tiered(tier=2))
                    self.assertEqual("invalid_routing", caught.exception.code)
                    e.validate_plan(plan())
                    with self.assertRaises(w.StepError):
                        w.routing()


class PlanFieldTests(unittest.TestCase):
    def refused(self, code, **fields):
        with self.assertRaises(e.RunError) as caught:
            e.validate_plan(tiered(**fields))
        self.assertEqual(code, caught.exception.code, caught.exception)

    def test_valid_routing_fields_pass_and_are_kept(self):
        [task] = e.validate_plan(tiered(tier=2, reviewer_tier=3, risk=["async", "ui"]))["tasks"]
        self.assertEqual((2, 3, ["async", "ui"]), (task["tier"], task["reviewer_tier"], task["risk"]))

    def test_a_plan_without_routing_fields_is_unchanged(self):
        [task] = e.validate_plan(plan())["tasks"]
        self.assertNotIn("tier", task)
        self.assertNotIn("reviewer_tier", task)

    def test_a_null_reviewer_tier_means_the_default(self):
        [task] = e.validate_plan(tiered(tier=2, reviewer_tier=None))["tasks"]
        self.assertEqual(2, task["tier"])
        e.validate_plan(tiered(reviewer_tier=None))

    def test_tier_must_be_one_to_three(self):
        for tier in (0, 4, "2", True, None, 2.0):
            with self.subTest(tier=tier):
                self.refused("invalid_tier", tier=tier)

    def test_reviewer_tier_needs_a_tier_and_may_not_be_below_it(self):
        self.refused("invalid_tier", reviewer_tier=3)
        self.refused("invalid_tier", tier=3, reviewer_tier=2)
        self.refused("invalid_tier", tier=2, reviewer_tier="3")

    def test_tier_one_is_reviewed_one_tier_up(self):
        self.refused("invalid_tier", tier=1, reviewer_tier=1)
        e.validate_plan(tiered(tier=1, reviewer_tier=2))

    def test_tier_one_never_takes_risky_work(self):
        for tag in sorted(e.routing_table()["risky_tags"]):
            with self.subTest(tag=tag):
                self.refused("invalid_tier", tier=1, risk=[tag])
        e.validate_plan(tiered(tier=1, risk=["tests"]))

    def test_risk_tags_are_known_distinct_names(self):
        self.refused("invalid_risk_tag", risk=["speed"])
        self.refused("invalid_risk_tag", risk=["ui", "ui"])
        self.refused("invalid_risk_tag", risk="async")
        self.refused("invalid_risk_tag", risk=[1])

    def test_the_plan_example_routes_every_task_to_its_tier(self):
        # SKILL.md offers the example as a plan shape; a copied task without a tier would run on the host's model.
        example = json.loads((ROOT / "examples/small-plan.json").read_text())
        table = e.routing_table()
        no_overrides = mock.Mock(model=None, effort=None, lens=None, review_model=None, review_effort=None)
        for task in e.validate_plan(example)["tasks"]:
            with self.subTest(task=task["id"]):
                self.assertIn("tier", task)
                self.assertIn("risk", task)
                step, _ = w.task_routing(table, task, no_overrides)
                self.assertEqual(task["tier"], step["tier"])
                self.assertTrue(step["model"], step)

    def test_the_skill_asks_before_spending_only_on_overrides_the_loop_accepts(self):
        # The approval line in SKILL.md must name actions, not an undefined "cost authority": each override it
        # lists has to be a real flag of `workflow_steps.py args`.
        text = " ".join((ROOT / "skills/delivery/SKILL.md").read_text().split())
        self.assertNotIn("cost authority", text)
        start = text.index("ask once before spending beyond what the plan routes")
        line = text[start:text.index(".", start)]
        named = sorted(set(re.findall(r"`(--[a-z-]+)`", line)))
        self.assertEqual(["--effort", "--lens", "--model", "--review-effort", "--review-model"], named)
        accepted = {option for action in w.parser()._subparsers._group_actions[0].choices["args"]._actions
                    for option in action.option_strings}
        self.assertLessEqual(set(named), accepted)


class ArgsRoutingTests(RunFixture):
    def args(self, *extra, integration=False):
        argv = ["--run", str(self.root), "args", *extra] + (["--integration"] if integration else [])
        return w.build_args(w.parser().parse_args(argv))

    def lenses(self, task):
        return [(lens["key"], lens["model"]) for lens in task["lenses"]]

    def test_a_tier_routes_the_implementer_and_the_default_reviewer(self):
        self.begin(tiered(tier=2))
        [task] = self.args()["tasks"]
        tiers = w.routing()["tiers"]
        self.assertEqual((2, "sonnet", tiers["2"]["effort"]), (task["chain"][0]["tier"], task["chain"][0]["model"], task["chain"][0]["effort"]))
        self.assertEqual([], task["lenses"], "a task without a risky tag is decided by its gates")
        [task] = self.args("--lens", "conformance")["tasks"]
        self.assertEqual([{"key": "conformance", "model": "opus", "effort": tiers["3"]["review_effort"]}], task["lenses"])

    def test_a_tier_reviews_at_its_review_effort_and_implements_at_its_effort(self):
        # The implementer levels were measured against reviewers at these levels; a reviewer
        # must not follow an implementer's level down.
        tiers = w.routing()["tiers"]
        self.assertEqual(("high", "xhigh", "medium", "high"), (tiers["2"]["effort"], tiers["2"]["review_effort"],
                                                               tiers["3"]["effort"], tiers["3"]["review_effort"]))
        self.begin(tiered(tier=3, risk=["data"]))
        [task] = self.args("--lens", "conformance")["tasks"]
        self.assertEqual({"tier": 3, "model": "opus", "effort": "medium"}, task["chain"][0])
        self.assertEqual([{"key": "conformance", "model": "opus", "effort": "high"}], task["lenses"][:1])
        self.assertTrue(all("review_effort" not in item for item in [*task["chain"], *task["lenses"]]))

    def test_tier_one_work_is_reviewed_at_tier_two_review_effort(self):
        self.begin(tiered(tier=1, reviewer_tier=2))
        [task] = self.args("--lens", "conformance")["tasks"]
        self.assertEqual([{"key": "conformance", "model": "sonnet", "effort": "xhigh"}], task["lenses"])

    def test_a_moved_adversary_takes_the_review_effort_of_its_new_tier(self):
        self.begin(tiered(tier=2, reviewer_tier=2, risk=["data"]))
        [task] = self.args("--lens", "conformance")["tasks"]
        self.assertEqual([{"key": "conformance", "model": "sonnet", "effort": "xhigh"},
                          {"key": "adversary", "model": "opus", "effort": "high"}], task["lenses"])

    def test_a_tier_without_a_review_effort_reviews_at_its_own_effort(self):
        for absent in ("missing", None, ""):
            with self.subTest(review_effort=absent):
                table = json.loads(json.dumps(w.routing()))
                for entry in table["tiers"].values():
                    if absent == "missing":
                        entry.pop("review_effort", None)
                    else:
                        entry["review_effort"] = absent
                self.assertEqual({"model": "opus", "effort": "medium"}, w.tier_lens(table, 3))
                self.assertEqual({"model": "sonnet", "effort": "high"}, w.tier_lens(table, 2))

    def test_tier_one_with_a_reviewer_one_tier_up(self):
        self.begin(tiered(tier=1, reviewer_tier=2))
        [task] = self.args("--lens", "conformance")["tasks"]
        self.assertEqual("haiku", task["chain"][0]["model"])
        self.assertEqual([("conformance", "sonnet")], self.lenses(task))

    def test_a_risky_tag_adds_an_adversary_off_the_implementers_model(self):
        self.begin(tiered(tier=2, risk=["async"]))
        [task] = self.args()["tasks"]
        # sonnet implements tier 2, so the sonnet adversary moves to the reviewer tier.
        self.assertEqual([{"key": "adversary", "model": "opus", "effort": "high"}], task["lenses"])
        self.setUp()
        self.begin(tiered(tier=3, risk=["async"]))
        [task] = self.args()["tasks"]
        # An adversary that names no effort reviews at the review level of the tier that runs its model.
        self.assertEqual([{"key": "adversary", "model": "sonnet", "effort": "xhigh"}], task["lenses"])
        self.assertEqual(["async"], task["risk"])

    def test_a_tier_change_chooses_the_adversary_again_off_the_new_implementers_model(self):
        # The loop arguments are built from the plan's current tier on every call, so a plan revised
        # to another tier gets an adversary chosen for that tier, never the implementer's model.
        self.begin(tiered(tier=2, risk=["async"]))
        [task] = self.args()["tasks"]
        self.assertEqual(("sonnet", [("adversary", "opus")]), (task["chain"][0]["model"], self.lenses(task)))
        e.revise(self.root, "move the task to tier 3")
        e.set_plan(self.root, tiered(tier=3, risk=["async"]))
        e.authorize(self.root, "implement", "fixture-user", "Synthetic unit fixture authority, not a real approval.")
        e.start(self.root, within_request=True)
        [task] = self.args()["tasks"]
        self.assertEqual(("opus", [("adversary", "sonnet")]), (task["chain"][0]["model"], self.lenses(task)))
        # Every tier and reviewer tier a stored plan can hold keeps the adversary off the implementer.
        for tier, reviewer in ((3, None), (3, 3), (2, 2), (2, 3)):
            with self.subTest(tier=tier, reviewer_tier=reviewer):
                self.corrupt(tier=tier, reviewer_tier=reviewer)
                [task] = self.args()["tasks"]
                [(key, model)] = self.lenses(task)
                self.assertEqual("adversary", key)
                self.assertNotEqual(task["chain"][0]["model"], model)
                self.assertEqual({3: "sonnet", 2: "opus"}[tier], model)

    def test_an_adversary_whose_reviewer_tier_runs_the_implementers_model_moves_one_tier_more(self):
        self.begin(tiered(tier=2, reviewer_tier=2, risk=["data"]))
        [task] = self.args()["tasks"]
        self.assertEqual([("adversary", "opus")], self.lenses(task))

    def test_a_security_tag_adds_the_adversary_and_security_lenses(self):
        self.begin(tiered(tier=3, risk=["security"]))
        [task] = self.args()["tasks"]
        self.assertEqual([("adversary", "sonnet"), ("security", "opus")], self.lenses(task))

    def test_security_adds_the_security_lens_once(self):
        self.begin(tiered(tier=3, risk=["security"]))
        [task] = self.args("--lens", "conformance", "--lens", "security")["tasks"]
        self.assertEqual([("conformance", "opus"), ("security", "opus"), ("adversary", "sonnet")], self.lenses(task))

    def test_a_selected_model_overrides_every_tier(self):
        self.begin(tiered(tier=1, reviewer_tier=2, risk=["tests"]))
        [task] = self.args("--model", "opus", "--effort", "high", "--lens", "conformance")["tasks"]
        self.assertEqual(("opus", "high", 0), (task["chain"][0]["model"], task["chain"][0]["effort"], task["chain"][0]["tier"]))
        self.assertEqual([("conformance", "opus")], self.lenses(task))

    def test_a_selected_review_model_overrides_the_reviewer_tier_only(self):
        self.begin(tiered(tier=2))
        [task] = self.args("--review-model", "sonnet", "--lens", "conformance")["tasks"]
        self.assertEqual(("sonnet", [("conformance", "sonnet")]), (task["chain"][0]["model"], self.lenses(task)))

    def test_an_untiered_task_keeps_the_configured_model(self):
        self.begin()
        [task] = self.args()["tasks"]
        self.assertEqual((None, 0, []), (task["chain"][0]["model"], task["chain"][0]["tier"], self.lenses(task)))

    def test_relay_steps_use_the_table_utility_unless_overridden(self):
        self.begin(tiered(tier=2))
        self.assertEqual({"tier": 0, "model": "haiku", "effort": "low"}, self.args()["utility"])
        self.assertEqual("sonnet", self.args("--utility-model", "sonnet")["utility"]["model"])

    def test_a_selected_effort_reaches_the_implementer_and_every_reviewer(self):
        self.begin(tiered(tier=2, risk=["async"]))
        [task] = self.args("--effort", "medium")["tasks"]
        self.assertEqual(["medium", "medium"], [task["chain"][0]["effort"]] + [lens["effort"] for lens in task["lenses"]])
        [task] = self.args("--review-effort", "high")["tasks"]
        tier_effort = w.routing()["tiers"]["2"]["effort"]
        self.assertEqual([tier_effort, "high"], [task["chain"][0]["effort"]] + [lens["effort"] for lens in task["lenses"]])

    def corrupt(self, **fields):
        run = json.loads((self.root / "run.json").read_text())
        run["plan"]["tasks"][0].update(fields)
        (self.root / "run.json").write_text(json.dumps(run))

    def test_stored_fields_of_the_wrong_type_are_refused_as_json(self):
        for fields in ({"risk": None}, {"risk": 5}, {"risk": [["a"]]}, {"tier": "2"}, {"tier": 7}, {"reviewer_tier": "high"}):
            with self.subTest(fields=fields):
                self.setUp()
                self.begin(tiered(tier=2))
                self.corrupt(**fields)
                for step in ("args", "path"):
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        code = w.main(["--run", str(self.root), step])
                    reply = json.loads(out.getvalue())
                    self.assertEqual(2, code)
                    self.assertIn("revise the plan", reply["blocked"])

    def test_integration_reviews_a_tiered_plan_at_the_top_tier(self):
        self.begin(two_tasks(tier=1, reviewer_tier=2))
        self.assertEqual([("conformance", "opus")], self.integration_lenses())

    def test_integration_is_one_conformance_review_even_after_risky_tasks(self):
        # A risky task had its own adversary; the integrated diff gets the one final review.
        self.begin(two_tasks(tier=2, risk=["async"]))
        self.assertEqual([("conformance", "opus")], self.integration_lenses())

    def test_a_selected_review_model_also_drives_the_integration_review(self):
        self.begin(two_tasks(tier=2, risk=["async"]))
        run = e.load(self.root)
        run["integration"] = {"path": str(self.root), "base_sha": "0" * 40}
        stored = self.root / "run.json"
        original = stored.read_text()
        stored.write_text(json.dumps(run))
        try:
            flow = self.args("--review-model", "sonnet", integration=True)
        finally:
            stored.write_text(original)
        self.assertEqual([("conformance", "sonnet")],
                         [(lens["key"], lens["model"]) for lens in flow["integration"]["lenses"]])

    def test_integration_of_an_untiered_plan_keeps_the_configured_model(self):
        self.begin()
        self.assertEqual([("conformance", None)], self.integration_lenses())

    def integration_lenses(self):
        run = e.load(self.root)
        run["integration"] = {"path": str(self.root), "base_sha": "0" * 40}
        stored = self.root / "run.json"
        original = stored.read_text()
        stored.write_text(json.dumps(run))
        try:
            flow = self.args(integration=True)
        finally:
            stored.write_text(original)
        return [(lens["key"], lens["model"]) for lens in flow["integration"]["lenses"]]


class PathTests(RunFixture):
    def path(self, value):
        e.set_plan(self.root, value)
        return w.choose_path(w.parser().parse_args(["--run", str(self.root), "path"]))

    def test_a_small_independent_task_without_risk_takes_the_direct_path(self):
        out = self.path(tiered(tier=2))
        self.assertEqual(("direct", []), (out["path"], out["reasons"]))
        tiers = w.routing()["tiers"]
        self.assertEqual({"model": "sonnet", "effort": tiers["2"]["effort"]}, out["tasks"][0]["implementer"])
        self.assertEqual([], out["tasks"][0]["reviewers"], "the gates decide a task without a risky tag")

    def test_a_dependency_on_a_verified_task_does_not_link_the_open_ones(self):
        e.set_plan(self.root, two_tasks(depends_on=["value"]))
        run = json.loads((self.root / "run.json").read_text())
        run["tasks"] = {"value": {"status": "VERIFIED"}}
        (self.root / "run.json").write_text(json.dumps(run))
        out = w.choose_path(w.parser().parse_args(["--run", str(self.root), "path"]))
        self.assertEqual(("direct", ["notes"]), (out["path"], [t["id"] for t in out["tasks"]]))

    def test_a_run_without_a_plan_is_refused(self):
        with self.assertRaises(w.StepError):
            w.choose_path(w.parser().parse_args(["--run", str(self.root), "path"]))

    def test_risk_dependencies_size_or_level_need_the_loop(self):
        cases = {
            "risky tags: async": tiered(tier=2, risk=["async"]),
            "tasks depend on each other: notes": two_tasks(depends_on=["value"]),
            "classification is medium, not small": {**tiered(tier=2), "scores": {**{key: 0 for key in e.AXES}, "product": 2, "ux": 2, "technical": 2}},
        }
        for reason, value in cases.items():
            with self.subTest(reason=reason):
                self.setUp()
                out = self.path(value)
                self.assertEqual("loop", out["path"])
                self.assertIn(reason, out["reasons"])

    def test_no_open_task_needs_no_path(self):
        e.set_plan(self.root, tiered(tier=2))
        run = json.loads((self.root / "run.json").read_text())
        run["tasks"] = {"value": {"status": "VERIFIED"}}
        (self.root / "run.json").write_text(json.dumps(run))
        out = w.choose_path(w.parser().parse_args(["--run", str(self.root), "path"]))
        self.assertEqual(("none", []), (out["path"], out["tasks"]))

    def test_more_than_two_open_tasks_need_the_loop(self):
        value = two_tasks()
        third = json.loads(json.dumps(value["tasks"][0]))
        third.update(id="extra", title="Extra", paths=["extra.txt"])
        value["tasks"].append(third)
        out = self.path(value)
        self.assertEqual("loop", out["path"])
        self.assertIn("3 open tasks, more than 2", out["reasons"])


if __name__ == "__main__":
    unittest.main()
