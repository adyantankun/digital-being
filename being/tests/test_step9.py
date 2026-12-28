"""Step 9 checks: a long run of the being, and one side-by-side check that
turns habits off and on (the switch is limits.json habits.enabled).

Run from the files/ folder:
    python -m unittest being.tests.test_step9 -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
if FILES_DIR not in sys.path:
    sys.path.insert(0, FILES_DIR)

from being import long_demo, long_run  # noqa: E402
from being.loop import Being  # noqa: E402


class Step9Test(unittest.TestCase):
    def make_home(self):
        home = tempfile.mkdtemp(prefix="being_step9_")
        self.addCleanup(shutil.rmtree, home, True)
        return home

    def run_cycles(self, home, cycles, seed=7):
        b = Being(home, seed=seed)
        for _ in range(cycles):
            b.tick()
        return b

    # --- the switch: on by default, off stops every habit, old files keep on ---
    def test_habit_switch_default_on_and_off(self):
        home = self.make_home()
        with open(os.path.join(home, "limits.json"), "w", encoding="utf-8") as f:
            f.write(json.dumps({"allowed_actions": ["explore", "solve", "rest", "ask",
                                                    "sleep", "label", "reappraise"]}))
        self.assertEqual(Being(home).store.limits().get("habits", {}).get("enabled", True), True)
        # a fresh home copies the template, where the switch is on
        fresh = self.make_home()
        Being(fresh)
        self.assertTrue(Being(fresh).store.limits()["habits"]["enabled"])
        # turn it off: only that switch changes
        before = Being(fresh).store.limits()
        long_run.set_habits(fresh, False)
        after = Being(fresh).store.limits()
        self.assertFalse(after["habits"]["enabled"])
        for k in before:
            if k != "habits":
                self.assertEqual(before[k], after[k], k)
        long_run.set_habits(fresh, True)
        self.assertTrue(Being(fresh).store.limits()["habits"]["enabled"])

    def test_habits_off_never_fires_a_habit(self):
        off = self.make_home()
        Being(off)
        long_run.set_habits(off, False)
        b_off = self.run_cycles(off, 300)
        lines = b_off.store.log_lines()
        self.assertEqual(len(lines), 300)
        self.assertEqual([l["habit"] for l in lines if l.get("habit")], [])
        self.assertEqual(sum(h.get("fired", 0) for h in b_off.state["procedural"].values()), 0)
        # habits are still learned while the switch is off; they just do not fire
        self.assertGreater(len(b_off.state["procedural"]), 0)

        on = self.make_home()
        b_on = self.run_cycles(on, 300)
        lines = b_on.store.log_lines()
        self.assertEqual(len(lines), 300)
        self.assertGreater(b_on.state["procedural"] and
                           sum(h.get("fired", 0) for h in b_on.state["procedural"].values()), 0)
        self.assertGreater(sum(1 for l in lines if l.get("habit") == "fired"), 0)
        # an old limits file without the switch behaves as "on"
        old = self.make_home()
        Being(old)
        path = os.path.join(old, "limits.json")
        with open(path, "r", encoding="utf-8") as f:
            limits = json.load(f)
        del limits["habits"]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(limits, f)
        b_old = self.run_cycles(old, 300)
        self.assertGreater(sum(h.get("fired", 0) for h in b_old.state["procedural"].values()), 0)
        self.assertEqual(b_old.state["procedural"], b_on.state["procedural"])

    # --- the long run: cycles complete, numbers are sane, memory stays bounded ---
    def test_long_run_completes_and_stays_bounded(self):
        s = long_run.run_long(cycles=300, seed=7)
        self.assertEqual(s["cycle"], 300)
        self.assertEqual(s["cycles_asked"], 300)
        self.assertEqual(s["log_lines"], 300)
        self.assertGreater(s["seconds"], 0.0)
        self.assertGreater(s["cycles_per_second"], 0.0)
        self.assertEqual(sum(s["actions"].values()) + s["other_actions"], 300)
        self.assertEqual(s["other_actions"], 0)
        self.assertGreater(s["sleeps"], 0)
        self.assertEqual(s["actions"]["solve"], s["solve_attempts"])
        self.assertLessEqual(s["solve_successes"], s["solve_attempts"])
        self.assertLessEqual(s["memories"], 500)
        self.assertLessEqual(s["rules"], 8)
        self.assertTrue(-1.0 <= s["mood"] <= 1.0)
        self.assertLess(s["state_bytes"], 400000)
        self.assertTrue(set(s["unlocked"]) <= {"social_warmth", "explore_joy",
                                               "failure_tolerance", "solve_pride"})

    def test_long_run_records_stay_bounded(self):
        home = self.make_home()
        b = Being(home, seed=7)
        for _ in range(300):
            b.tick()
        st = b.state
        first = {"episodic": len(st["episodic"]), "sleep_log": len(st["sleep_log"]),
                 "self_mod_log": len(st["self_mod_log"]), "semantic": len(st["semantic"])}
        for _ in range(300):
            b.tick()
        st = b.state
        self.assertEqual(st["cycle"], 600)
        self.assertLessEqual(len(st["episodic"]), 500)       # memories are capped
        self.assertLessEqual(len(st["sleep_log"]), 100)
        self.assertLessEqual(len(st["procedural"]), 60)
        self.assertLessEqual(len(st["self_mod_log"]), 100)
        self.assertGreaterEqual(len(st["episodic"]), max(1, first["episodic"] - 500))
        self.assertGreater(st["sleeps"], 0)

    # --- side by side: same seed and cycles, habits on vs habits off ---
    def test_side_by_side_habits_on_vs_off(self):
        res = long_run.ablation(cycles=300, seed=7)
        on, off = res["habits_on"], res["habits_off"]
        self.assertEqual(res["seed"], 7)
        self.assertEqual(res["cycles"], 300)
        self.assertEqual(res["switch"], "limits.json habits.enabled")
        self.assertEqual(res["habit_fire_at"], 0.6)
        # both runs finish the same number of cycles
        self.assertEqual(on["cycle"], 300)
        self.assertEqual(off["cycle"], 300)
        self.assertEqual(sum(on["actions"].values()), 300)
        self.assertEqual(sum(off["actions"].values()), 300)
        # the only change is the switch: habits fire on, never off
        self.assertGreater(on["habit_log"]["fired"], 0)
        self.assertEqual(off["habit_log"]["fired"], 0)
        self.assertEqual(off["habit_log"]["overridden_goal"], 0)
        self.assertEqual(off["habits_fired"], 0)
        self.assertGreater(on["habits_fired"], 0)
        # the diff table is off minus on
        d = res["diff"]
        self.assertEqual(d["habit_log:fired"], -on["habit_log"]["fired"])
        for name in long_run.COUNTED_ACTIONS:
            self.assertEqual(d["action:" + name],
                             off["actions"][name] - on["actions"][name])
        self.assertEqual(d["solve_attempts"], off["solve_attempts"] - on["solve_attempts"])
        self.assertEqual(d["solve_successes"], off["solve_successes"] - on["solve_successes"])

    def test_side_by_side_is_deterministic(self):
        a = long_run.ablation(cycles=120, seed=7)
        b = long_run.ablation(cycles=120, seed=7)
        for r in (a, b):
            for k in ("habits_on", "habits_off"):
                r[k].pop("seconds", None)
                r[k].pop("cycles_per_second", None)
        self.assertEqual(a, b)

    # --- the demo writes its summary; the being's own state is untouched ---
    def test_demo_writes_step9_and_leaves_being_state_untouched(self):
        home = self.make_home()
        b = Being(home, seed=7)
        for _ in range(3):
            b.tick()
        keys = ("cycle", "q", "expect", "episodic", "semantic", "drives", "traits",
                "procedural", "affect")
        snap = json.dumps({k: b.state[k] for k in keys}, sort_keys=True)
        res = long_demo.run(cycles=60, ablation_cycles=80, home=home, seed=7)
        self.assertIn("Long run: seed 7, 60 cycles", res["long_run"]["table"])
        self.assertIn("Habits on vs off: seed 7, 80 cycles each", res["ablation"]["table"])
        self.assertIn("habits off", res["ablation"]["table"])
        self.assertIn("Columns: habits on, habits off, and off minus on.", res["ablation"]["table"])
        path = os.path.join(home, "step9.json")
        self.assertTrue(os.path.exists(path))
        with open(path, "r", encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved["long_run"]["cycle"], 60)
        self.assertEqual(saved["ablation"]["habits_on"]["cycle"], 80)
        self.assertEqual(saved["ablation"]["habits_off"]["habit_log"]["fired"], 0)
        self.assertEqual(saved["ablation"]["habits_off"]["cycle"], 80)
        # the being's own state is exactly as it was before the demo ran
        self.assertEqual(json.dumps({k: b.state[k] for k in keys}, sort_keys=True), snap)
        self.assertEqual(Being(home, seed=7).state["cycle"], 3)


if __name__ == "__main__":
    unittest.main()
