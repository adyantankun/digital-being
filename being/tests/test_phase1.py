"""Phase 0 and Phase 1 checks: protect him, healthy needs, feelings, learning.

Run from the repo root:
    python3 -m unittest being.tests.test_phase1 -v
"""
import os
import random
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from being import appraisal, drives, goals, runner  # noqa: E402
from being.loop import Being, new_state  # noqa: E402


class Phase0Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_phase0_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def test_backup_and_restore_latest(self):
        b, home = self.make()
        for _ in range(5):
            b.tick()
        snap = runner.backup_home(home)
        self.assertTrue(os.path.isdir(snap))
        self.assertEqual(Being(home).state["cycle"], 5)
        # damage the live state: restore must bring the saved life back
        with open(os.path.join(home, "self.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        used = runner.restore_home(home)
        self.assertEqual(used, snap)
        self.assertEqual(Being(home).state["cycle"], 5)
        # the damaged copy is kept as a before-restore snapshot, not lost
        self.assertTrue(any("before-restore" in os.path.basename(p)
                            for p in b.store.list_snapshots()))

    def test_daily_snapshot_and_restore_without_state(self):
        b, home = self.make()
        self.assertIsNone(runner.backup_home(home))      # no state yet
        for _ in range(4):
            b.tick()
        snap = runner.daily_backup(home)
        self.assertIn("daily-", os.path.basename(snap))
        shutil.rmtree(home)
        used = runner.restore_home(home)
        # temp home was removed, so this restore starts from no snapshot
        self.assertIsNone(used)

        # a fresh home can take a named snapshot from an older home
        b2, home2 = self.make()
        for _ in range(3):
            b2.tick()
        snap2 = runner.backup_home(home2)
        self.assertEqual(Being(home2).state["cycle"], 3)
        fresh = tempfile.mkdtemp(prefix="being_fresh_")
        self.addCleanup(shutil.rmtree, fresh, True)
        self.assertEqual(Being(fresh).state["cycle"], 0)
        used2 = runner.restore_home(fresh, snapshot=snap2)
        self.assertEqual(used2, snap2)
        self.assertEqual(Being(fresh).state["cycle"], 3)

    def test_runner_uses_pace_and_reports_it(self):
        home = tempfile.mkdtemp(prefix="being_pace_")
        self.addCleanup(shutil.rmtree, home, True)
        started = time.time()
        s = runner.run(home, cycles=3, seed=7, pace=0.03, checkpoint_every=100)
        elapsed = time.time() - started
        self.assertEqual(s["cycles"], 3)
        self.assertAlmostEqual(s["pace_seconds"], 0.03)
        self.assertGreaterEqual(elapsed, 0.06)           # 3 starts, 2 waits of 0.03
        self.assertLess(elapsed, 1.0)

    def test_limits_pace_controls_default(self):
        home = tempfile.mkdtemp(prefix="being_pace_")
        self.addCleanup(shutil.rmtree, home, True)
        Being(home)
        self.assertEqual(runner.pace_seconds(home), 2.0)
        path = os.path.join(home, "limits.json")
        with open(path, "r", encoding="utf-8") as f:
            lim = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(lim.replace('"pace_seconds": 2.0', '"pace_seconds": 0.25'))
        self.assertEqual(runner.pace_seconds(home), 0.25)
        self.assertEqual(runner.pace_seconds(home, 0), 0.0)

    def test_being_run_is_ignored_by_git(self):
        with open(os.path.join(ROOT, ".gitignore"), "r", encoding="utf-8") as f:
            text = f.read()
        self.assertIn("/being_run/", text)


class Phase1DrivesTest(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_phase1_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def test_social_levels_off_and_stress_recovers(self):
        st = new_state()
        st["drives"]["social"]["x"] = 0.05
        st["drives"]["stress"]["x"] = 0.90
        for k in drives.GOOD:
            if k != "social":
                st["drives"][k]["x"] = st["drives"][k]["set"]
        drives.tick(st, random.Random(1))
        self.assertGreaterEqual(st["drives"]["social"]["x"], drives.SOCIAL_FLOOR)
        self.assertLess(st["drives"]["stress"]["x"], 0.90)     # stress can fall again
        self.assertFalse(drives.push(st, "social"))

        # starved again: stress moves up toward the level unmet need calls for
        st2 = new_state()
        for k in drives.GOOD:
            st2["drives"][k]["x"] = 0.05
        st2["drives"]["stress"]["x"] = 0.10
        drives.tick(st2, random.Random(1))
        self.assertGreater(st2["drives"]["stress"]["x"], 0.10)

    def test_sleep_restores_order_and_lowers_stress(self):
        b, _ = self.make()
        st = b.state
        st["drives"]["order"]["x"] = 0.20
        st["drives"]["stress"]["x"] = 0.80
        st["drives"]["tiredness"]["x"] = 0.85
        b.sleep_once()
        self.assertAlmostEqual(st["drives"]["order"]["x"], drives.SLEEP_ORDER, places=6)
        self.assertAlmostEqual(st["drives"]["stress"]["x"], 0.24, places=4)
        self.assertAlmostEqual(st["drives"]["tiredness"]["x"], 0.10, places=6)

    def test_solo_life_has_no_pinned_drive(self):
        b, _ = self.make()
        log = []
        b.store.save = lambda s: None
        b.store.append_log = log.append
        for _ in range(2000):
            b.tick()
        for k in ("stress", "order", "social"):
            mean = sum(e["drives"][k] for e in log[500:]) / 1500.0
            if k == "stress":
                self.assertLess(mean, 0.5)
            else:
                self.assertGreater(mean, 0.2)
        for k in ("stress", "order", "social", "curiosity", "competence", "tiredness"):
            run_len = best = 0
            for e in log:
                x = e["drives"][k]
                unhealthy = x > 0.9 if k in ("stress", "tiredness") else x < 0.1
                run_len = run_len + 1 if unhealthy else 0
                best = max(best, run_len)
            self.assertLess(best, 20, k)


class Phase1EffectsTest(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_phase1_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def test_goals_use_the_one_effect_table(self):
        b, _ = self.make()
        cands = goals.generate(new_state(), b.world)
        for c in cands:
            self.assertEqual(c["effects"], goals.EFFECTS[c["action"]], c["id"])

    def test_every_action_produces_its_predicted_effects(self):
        cases = (("explore", "task_A"), ("solve", "task_A"), ("rest", None),
                 ("ask", None), ("label", None), ("reappraise", None))
        for action, task in cases:
            b, _ = self.make()
            before = {k: b.state["drives"][k]["x"] for k in drives.DRIVES}
            b.act(action, task)
            expected = goals.EFFECTS[action]
            for k in drives.DRIVES:
                actual = round(b.state["drives"][k]["x"] - before[k], 6)
                self.assertAlmostEqual(actual, round(expected.get(k, 0.0), 6), places=6,
                                       msg="%s changed %s" % (action, k))

    def test_label_really_lowers_stress_and_appraiser(self):
        b, _ = self.make()
        b.state["drives"]["stress"]["x"] = 0.60
        b.act("label")
        self.assertAlmostEqual(b.state["drives"]["stress"]["x"], 0.58, places=6)
        self.assertLessEqual(b.state["drives"]["order"]["x"], 0.60 - 0.02 + 1e-6)


class Phase1FeelingsTest(unittest.TestCase):
    def test_starved_being_has_negative_mood_and_recovers_when_fed(self):
        starved = new_state()
        for k in drives.GOOD:
            starved["drives"][k]["x"] = 0.05
        starved["drives"]["stress"]["x"] = 0.80
        event = {"kind": "caution", "newness": 0.0, "goal_fit": 0.0, "certainty": 0.5}
        first = appraisal.appraise(starved, event)
        self.assertLess(first["valence"], 0.0)
        for _ in range(20):
            appraisal.appraise(starved, event)
        self.assertLess(starved["affect"]["mood"], 0.0)

        fed = new_state()
        for k in drives.GOOD:
            fed["drives"][k]["x"] = 0.88
        fed["drives"]["stress"]["x"] = 0.05
        good = {"kind": "curiosity", "newness": 0.0, "goal_fit": 0.6, "certainty": 0.8}
        for _ in range(30):
            app = appraisal.appraise(fed, good)
        self.assertGreater(app["valence"], 0.0)
        self.assertGreater(fed["affect"]["mood"], 0.0)

    def test_need_relief_raises_valence(self):
        st = new_state()
        relief = appraisal.appraise(st, {"kind": "curiosity", "goal_fit": 0.0},
                                    need_change=0.20, unmet=0.10)
        st2 = new_state()
        loss = appraisal.appraise(st2, {"kind": "curiosity", "goal_fit": 0.0},
                                  need_change=-0.20, unmet=0.10)
        self.assertGreater(relief["valence"], loss["valence"])


class Phase1LearningTest(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_phase1_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def test_learned_value_moves_goal_score(self):
        b, _ = self.make()
        st = new_state()
        rest = [c for c in goals.generate(st, b.world) if c["action"] == "rest"][0]
        st["q"]["rest"] = 1.0
        hot = goals.score(st, rest)
        st["q"]["rest"] = -1.0
        cold = goals.score(st, rest)
        self.assertGreater(hot, cold)
        self.assertAlmostEqual(hot - cold, 2.0 * goals.LEARNED_WEIGHT, places=6)

    def test_every_action_gets_a_learned_value(self):
        b, _ = self.make()
        for action, task in (("explore", "task_A"), ("solve", "task_A"), ("rest", None),
                             ("ask", None), ("label", None), ("reappraise", None)):
            b.act(action, task)
            key = goals.q_key(action, task)
            self.assertIn(key, b.state["q"], action)

    def test_scrambling_learned_values_changes_choices(self):
        def new_logged():
            b, _ = self.make()
            log = []
            b.store.save = lambda s: None
            b.store.append_log = log.append
            return b, log

        normal, log1 = new_logged()
        for _ in range(1200):
            normal.tick()
        scrambled, log2 = new_logged()
        rng, learn = random.Random(1), scrambled.learn

        def noisy(key, actual, r):
            learn(key, actual, r)
            scrambled.state["q"][key] = rng.uniform(-1, 1)

        scrambled.learn = noisy
        for _ in range(1200):
            scrambled.tick()
        changed = sum(1 for a, b in zip(log1, log2) if a["goal"] != b["goal"])
        self.assertGreater(changed, 0)


if __name__ == "__main__":
    unittest.main()
