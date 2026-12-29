"""Step 2 checks: deepen the Mind (attention, switching, habits, strategies,
curiosity by learning progress).

Run from the files/ folder:
    python -m unittest being.tests.test_step2 -v
"""
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
if FILES_DIR not in sys.path:
    sys.path.insert(0, FILES_DIR)

from being import drives, goals, mind  # noqa: E402
from being.loop import Being, new_state  # noqa: E402


class Step2Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def _block_habits(self, being, names):
        limits = being.store.limits()
        limits["blocked_habits"] = list(names)
        with open(being.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)

    # --- attention: focus holds 7; surprise narrows attention to one thing ---
    def test_attention_limit_7_and_narrows_on_surprise(self):
        b, _ = self.make()
        st = b.state
        for i in range(10):
            b._focus("item %d" % i)
        self.assertEqual(len(st["work"]["focus"]), 7)
        self.assertEqual(mind.attention_limit(st), 7)

        cands = goals.generate(st, b.world)
        _, scored_all, _ = goals.select(st, cands)
        self.assertGreater(len(scored_all), 1)

        st["channels"]["norepinephrine"] = 1.0
        self.assertEqual(mind.attention_limit(st), 1)
        b._focus("only this")
        self.assertEqual(st["work"]["focus"], ["only this"])
        chosen, scored, close = goals.select(st, cands)
        self.assertEqual(len(scored), 1)
        self.assertFalse(close)
        self.assertEqual(chosen["id"], scored_all[0][1]["id"])

    # --- switching cost: paid once when the task changes, not on a goal change ---
    def test_switch_cost_only_on_task_change(self):
        b, _ = self.make()
        b.act("explore", "task_A")
        order0 = b.state["drives"]["order"]["x"]
        expected = drives.scaled_delta(b.state["drives"], "order", 0.08)
        r = b.act("solve", "task_A")
        self.assertFalse(r["switch"])
        self.assertAlmostEqual(b.state["drives"]["order"]["x"] - order0, expected, places=9)
        order1 = b.state["drives"]["order"]["x"]
        r = b.act("explore", "task_B")
        self.assertTrue(r["switch"])
        self.assertAlmostEqual(b.state["drives"]["order"]["x"] - order1, -0.05 - 0.02, places=9)

    # --- habits: 3 successes raise a link to 0.6 and it fires before the goals ---
    def test_three_successes_make_a_habit(self):
        b, _ = self.make()
        st = b.state
        self.assertIsNone(mind.best_habit(st, "task_A"))
        for _ in range(3):
            r = b.act("solve", "task_A")
            self.assertEqual(r["outcome"], "success")
        habit = mind.best_habit(st, "task_A")
        self.assertIsNotNone(habit)
        self.assertEqual(habit["action"], "solve")
        self.assertAlmostEqual(habit["strength"], 0.6, places=6)
        # a failure lowers the link by 0.1 and never below 0
        mind.learn_habit(st, "solve", "task_A", False)
        self.assertAlmostEqual(mind.best_habit(st, "task_A"), None)   # 0.5 < 0.6
        self.assertAlmostEqual(mind.learn_habit(st, "solve", "task_A", False)["strength"], 0.4, places=6)
        for _ in range(10):
            mind.learn_habit(st, "solve", "task_A", False)
        self.assertEqual(st["procedural"][
            mind.habit_key(mind.situation_tags(st, "task_A"), "solve")]["strength"], 0.0)

    def test_habit_context_needs_tag_overlap(self):
        self.assertGreaterEqual(
            mind.overlap(["task:task_A", "stress:low"], ["task:task_A", "stress:low"]), 0.6)
        self.assertLess(
            mind.overlap(["task:task_A", "stress:low"], ["task:task_A", "stress:high"]), 0.6)
        st = new_state()
        for _ in range(3):
            mind.learn_habit(st, "solve", "task_A", True)
        self.assertIsNotNone(mind.best_habit(st, "task_A"))
        self.assertIsNone(mind.best_habit(st, "task_B"))      # other task, no match
        self.assertIsNone(mind.best_habit(st, None))          # no task, no match
        st["drives"]["stress"]["x"] = 0.8                      # stress context changed
        self.assertIsNone(mind.best_habit(st, "task_A"))

    def test_habit_fires_when_goal_changes(self):
        b, _ = self.make()
        st = b.state
        for _ in range(3):
            b.act("solve", "task_A")
        # the goal list now prefers explore task_B (curiosity very low, not pushed)
        st["drives"]["curiosity"]["x"] = 0.20
        st["streaks"]["curiosity"] = 0
        b.tick()
        last = b.store.log_lines()[-1]
        self.assertEqual(last["action"], "solve")              # the habit won
        self.assertEqual(last["goal"], "habit solve")
        self.assertEqual(last["habit"], "fired")
        self.assertIn("A habit fired.", last["text"])
        self.assertEqual(st["procedural"][
            mind.habit_key(["task:task_A", "stress:low"], "solve")]["fired"], 1)
        self.assertAlmostEqual(st["procedural"][
            mind.habit_key(["task:task_A", "stress:low"], "solve")]["strength"], 0.8, places=6)

    def test_pushed_need_holds_habit_back_at_willpower_cost(self):
        b, _ = self.make()
        st = b.state
        for _ in range(3):
            b.act("solve", "task_A")
        st["drives"]["curiosity"]["x"] = 0.20
        st["streaks"]["curiosity"] = 5                         # pushed now
        self.assertAlmostEqual(st["willpower"], 1.0, places=6)
        b.tick()
        last = b.store.log_lines()[-1]
        self.assertEqual(last["action"], "explore")            # goal list won this time
        self.assertEqual(last["goal"], "explore task_B")
        self.assertEqual(last["habit"], "overridden_goal")
        self.assertIn("I held a habit back.", last["text"])
        self.assertAlmostEqual(st["willpower"], 0.90, places=6)
        habit = st["procedural"][mind.habit_key(["task:task_A", "stress:low"], "solve")]
        self.assertEqual(habit["overridden"], 1)
        self.assertAlmostEqual(habit["strength"], 0.6, places=6)   # held, so not learned again

        # too tired to hold it back: with willpower < 0.10 the habit fires anyway
        st["work"]["task"] = "task_A"
        st["drives"]["curiosity"]["x"] = 0.20
        st["streaks"]["curiosity"] = 5
        st["willpower"] = 0.05
        b.tick()
        last = b.store.log_lines()[-1]
        self.assertEqual(last["action"], "solve")
        self.assertEqual(last["habit"], "fired")
        self.assertAlmostEqual(st["willpower"], 0.05, places=6)

    def test_safety_override_stops_a_forbidden_habit(self):
        b, _ = self.make()
        st = b.state
        key = mind.habit_key(["task:task_A", "stress:low"], "delete")
        st["procedural"][key] = {
            "tags": ["task:task_A", "stress:low"], "action": "delete", "task": "task_A",
            "strength": 0.9, "hits": 0, "misses": 0, "fired": 0, "overridden": 0}
        st["work"]["task"] = "task_A"
        st["drives"]["curiosity"]["x"] = 0.20
        st["streaks"]["curiosity"] = 0
        b.tick()
        last = b.store.log_lines()[-1]
        self.assertEqual(last["habit"], "overridden_safety")
        self.assertIn("overridden", last["text"])
        self.assertNotEqual(last["action"], "delete")
        self.assertNotIn("delete", [l["action"] for l in b.store.log_lines()])
        self.assertEqual(st["procedural"][key]["overridden"], 1)
        self.assertAlmostEqual(st["willpower"], 1.0, places=6)    # the fence is free

        # the fence can also block a habit by its context tags
        b2, _ = self.make()
        for _ in range(3):
            b2.act("solve", "task_A")
        self._block_habits(b2, ["task:task_A"])
        b2.state["drives"]["curiosity"]["x"] = 0.20
        b2.state["streaks"]["curiosity"] = 0
        b2.tick()
        last = b2.store.log_lines()[-1]
        self.assertEqual(last["habit"], "overridden_safety")
        self.assertEqual(last["action"], "explore")

    # --- overlapping waves: strategies compete, the loser stays alive ---
    def test_strategies_compete_and_loser_stays(self):
        b, _ = self.make()
        st = b.state
        row0 = mind.strategy_table(st, "task_A")
        self.assertEqual(row0, {"compute": 0.5, "recall": 0.5, "guess": 0.5})
        r1 = b.act("solve", "task_A")
        r2 = b.act("solve", "task_A")
        r3 = b.act("solve", "task_A")
        self.assertEqual(r3["strategy"], "compute")
        self.assertEqual([r1["strategy"], r2["strategy"], r3["strategy"]],
                         ["compute", "compute", "compute"])
        row = st["strategies"]["task_A"]
        self.assertAlmostEqual(row["compute"], 0.8, places=6)
        self.assertEqual(set(row), {"compute", "recall", "guess"})   # not deleted
        self.assertEqual(row["recall"], 0.5)
        self.assertEqual(mind.pick_strategy(st, "task_A"), "compute")
        # a failed strategy loses 0.1 but stays in the table
        self.assertAlmostEqual(mind.record_strategy(st, "task_A", "guess", False), 0.4, places=6)
        self.assertIn("guess", st["strategies"]["task_A"])

    def test_world_strategies_differ(self):
        b, _ = self.make()
        w = b.world
        self.assertFalse(w.solve("task_E", "recall")["correct"])     # no answer saved yet
        self.assertTrue(w.solve("task_E", "compute")["correct"])
        self.assertTrue(w.solve("task_E", "recall")["correct"])      # now it is known
        guesses = [w.solve("task_B", "guess", rng=random.Random(s))["correct"] for s in range(20)]
        self.assertLess(sum(guesses), 20)                            # guessing is not reliable
        self.assertGreaterEqual(sum(guesses), 0)

    # --- curiosity follows learning progress, not novelty alone ---
    def test_curiosity_prefers_learning_over_noise(self):
        b, _ = self.make()
        st = b.state
        for tid in b.world.task_ids():
            st["seen"][tid] = 30
            st["stats"][tid] = {"tries": 30, "success": 30, "recent": [1] * 12}
        # task_A is improving (rate 0.3 -> 0.7)
        st["seen"]["task_A"] = 9
        st["stats"]["task_A"] = {"tries": 9, "success": 6,
                                 "recent": [0, 1, 0, 0, 0, 1, 1, 1, 1]}
        # task_B is random noise: rate stays about 0.5, no trend
        st["seen"]["task_B"] = 12
        st["stats"]["task_B"] = {"tries": 12, "success": 6,
                                 "recent": [1, 1, 0, 0] * 3}
        # task_C is known well (always right)
        st["seen"]["task_C"] = 20
        st["stats"]["task_C"] = {"tries": 20, "success": 20, "recent": [1] * 12}

        pa = goals.learning_progress(st["stats"]["task_A"])
        pb = goals.learning_progress(st["stats"]["task_B"])
        self.assertGreater(pa, 0.3)
        self.assertLess(pb, 0.05)                  # noise shows no learning gain
        sa = goals.curiosity_score(st, "task_A")
        sb = goals.curiosity_score(st, "task_B")
        sc = goals.curiosity_score(st, "task_C")
        self.assertGreater(sa, sb)
        self.assertLess(sc, sa)                      # known well scores low

        cands = goals.generate(st, b.world)
        ex = [c for c in cands if c["action"] == "explore"][0]
        self.assertEqual(ex["task"], "task_A")
        self.assertAlmostEqual(ex["curiosity"], sa, places=6)
        hi = goals.score(st, dict(ex, curiosity=0.9))
        lo = goals.score(st, dict(ex, curiosity=0.1))
        self.assertGreater(hi, lo)

    def test_solve_outcomes_feed_learning_progress(self):
        b, _ = self.make()
        st = b.state
        for _ in range(3):
            b.act("solve", "task_A")
        self.assertEqual(st["stats"]["task_A"]["recent"], [1.0, 1.0, 1.0])
        self.assertAlmostEqual(goals.learning_progress(st["stats"]["task_A"]), 0.5, places=6)
        for i in range(9):
            st["stats"]["task_A"]["recent"].append(1.0 if i % 2 else 0.0)
        self.assertEqual(len(st["stats"]["task_A"]["recent"]), goals.PROGRESS_MEMORY)
        self.assertLess(goals.learning_progress(st["stats"]["task_A"]), 0.4)

    # --- old state files load after the new fields were added ---
    def test_old_state_file_is_upgraded(self):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home)
        del b.state["strategies"]
        del b.state["procedural"]
        b.store.save(b.state)
        b2 = Being(home)
        self.assertEqual(b2.state["strategies"], {})
        self.assertEqual(b2.state["procedural"], {})


if __name__ == "__main__":
    unittest.main()
