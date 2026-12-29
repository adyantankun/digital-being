"""Phase 0 and Phase 1 checks: protect him, healthy needs, feelings, learning.

Run from the repo root:
    python3 -m unittest being.tests.test_phase1 -v
"""
import collections
import json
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

from being import appraisal, drives, goals, memory, runner  # noqa: E402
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

    def test_lost_self_json_loses_at_most_one_cycle(self):
        b, home = self.make(seed=1)
        for _ in range(5):
            b.tick()
        snap = runner.backup_home(home)              # old full-home snapshot
        with open(os.path.join(snap, "self.json"), "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f)["cycle"], 5)
        for _ in range(595):
            b.tick()
        self.assertEqual(b.state["cycle"], 600)
        state_path = os.path.join(home, "self.json")
        backups_before = set(os.listdir(os.path.join(home, "backups")))
        for bad in (None, "{\"cycle\": 1", "not json"):
            if bad is None:
                os.remove(state_path)
            else:
                with open(state_path, "w", encoding="utf-8") as f:
                    f.write(bad)
            b2 = Being(home)
            self.assertGreaterEqual(b2.state["cycle"], 599)
            self.assertLessEqual(b2.state["cycle"], 600)
            self.assertEqual(len(b2.store.log_lines()), 600)
            self.assertEqual(set(os.listdir(os.path.join(home, "backups"))), backups_before)
            self.assertGreater(b2.state["cycle"], 5)  # not the old snapshot

    def test_backup_trim_sorts_by_cycle_number(self):
        b, home = self.make()
        backup_dir = os.path.join(home, "backups")
        for cycle in range(999995, 1000007):
            path = os.path.join(backup_dir, "self.%06d.json" % cycle)
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"cycle": cycle, "drives": {}}, f)
        b.store._trim_backups()
        names = set(os.listdir(backup_dir))
        self.assertEqual(len(names), 10)
        self.assertIn("self.1000006.json", names)
        self.assertIn("self.1000005.json", names)
        self.assertNotIn("self.999995.json", names)
        self.assertNotIn("self.999996.json", names)

    def test_runner_takes_snapshots_during_a_long_run(self):
        home = tempfile.mkdtemp(prefix="being_snap_")
        self.addCleanup(shutil.rmtree, home, True)
        seen = []

        def progress(entry):
            if "stop_reason" not in entry and entry["cycle"] == 20:
                snap = Being(home).store.latest_snapshot()
                with open(os.path.join(snap, "self.json"), "r", encoding="utf-8") as f:
                    seen.append(json.load(f)["cycle"])

        s = runner.run(home, cycles=60, seed=1, pace=0, checkpoint_every=20, progress=progress)
        self.assertEqual(seen, [20])
        self.assertEqual(s["cycle"], 60)
        snap = Being(home).store.latest_snapshot()
        with open(os.path.join(snap, "self.json"), "r", encoding="utf-8") as f:
            self.assertEqual(json.load(f)["cycle"], 60)

    def test_restore_never_overwrites_a_newer_healthy_state(self):
        b, home = self.make()
        for _ in range(5):
            b.tick()
        snap = runner.backup_home(home)
        for _ in range(5):
            b.tick()
        self.assertEqual(Being(home).state["cycle"], 10)
        self.assertIsNone(runner.restore_home(home))      # healthy newer state: no restore
        self.assertEqual(Being(home).state["cycle"], 10)
        self.assertFalse(any("before-restore" in os.path.basename(p)
                             for p in b.store.list_snapshots()))
        # an explicit forced restore is still a deliberate rollback
        self.assertEqual(runner.restore_home(home, force=True), snap)
        self.assertEqual(Being(home).state["cycle"], 5)
        self.assertTrue(any("before-restore" in os.path.basename(p)
                            for p in b.store.list_snapshots()))

    def test_start_restores_only_when_state_is_missing_or_damaged(self):
        b, home = self.make()
        for _ in range(4):
            b.tick()
        snap = runner.backup_home(home)
        self.assertEqual(Being(home).state["cycle"], 4)   # healthy: no rollback
        for bad in ("{", "{}"):
            with open(os.path.join(home, "self.json"), "w", encoding="utf-8") as f:
                f.write(bad)
            b2 = Being(home)                             # damaged: restore latest snapshot
            self.assertEqual(b2.state["cycle"], 4)
            self.assertTrue(os.path.isdir(snap))
        os.remove(os.path.join(home, "self.json"))
        self.assertEqual(Being(home).state["cycle"], 4)  # missing: restore latest snapshot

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

    def test_sleep_follows_tiredness_not_idle_or_pressure(self):
        st = new_state()
        st["idle"] = 500
        st["sleep_pressure"] = 5.0
        self.assertFalse(drives.sleep_due(st))
        st["drives"]["tiredness"]["x"] = drives.SLEEP_AT - 0.01
        self.assertFalse(drives.sleep_due(st))
        st["drives"]["tiredness"]["x"] = drives.SLEEP_AT
        self.assertTrue(drives.sleep_due(st))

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
            before_drives = {k: dict(v) for k, v in b.state["drives"].items()}
            b.act(action, task)
            expected = goals.EFFECTS[action]
            for k in drives.DRIVES:
                actual = round(b.state["drives"][k]["x"] - before[k], 6)
                want = drives.scaled_delta(before_drives, k, expected.get(k, 0.0))
                self.assertAlmostEqual(actual, round(want, 6), places=6,
                                       msg="%s changed %s" % (action, k))

    def test_prediction_and_action_match_when_need_is_near_full(self):
        """A goal predicts the same shrunk change the action gives."""
        cases = (("explore", "task_A"), ("solve", "task_A"), ("rest", None),
                 ("ask", None), ("label", None), ("reappraise", None))
        for action, task in cases:
            b, _ = self.make()
            st = b.state
            st["drives"]["competence"]["x"] = 0.45
            st["drives"]["curiosity"]["x"] = 0.70
            if action == "reappraise":
                st["affect"]["valence"] = -0.5
                memory.add_episode(st, "bad event", ["x"], affect=-0.5)
            cands = goals.generate(st, b.world, rng=random.Random(1))
            cand = [c for c in cands if c["action"] == action][0]
            before = {k: dict(v) for k, v in st["drives"].items()}
            predicted = {k: drives.scaled_delta(before, k, v)
                         for k, v in cand["effects"].items()}
            b.act(action, task)
            for k, dx in predicted.items():
                actual = st["drives"][k]["x"] - before[k]["x"]
                self.assertAlmostEqual(actual, dx, places=6,
                                       msg="%s predicted %s" % (action, k))

    def test_predicted_reward_uses_shrunk_gain(self):
        st = new_state()
        st["drives"]["competence"]["x"] = 0.45
        n = drives.need(st["drives"], "competence")
        shrunk = drives.scaled_delta(st["drives"], "competence", 0.15)
        self.assertLess(shrunk, 0.15)
        self.assertGreater(shrunk, 0.0)
        want = goals.clamp(n * min(shrunk, n) * goals.PREDICTED_SCALE)
        self.assertAlmostEqual(goals.predicted_reward(st, {"competence": 0.15}),
                               want, places=9)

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

    def test_task_pay_moves_live_choices_on_five_seeds(self):
        """In his real loop, task A pays double for 5,000 cycles, then task B."""
        seeds = (1, 2, 3, 7, 99)
        for seed in seeds:
            home = tempfile.mkdtemp(prefix="being_pay_")
            self.addCleanup(shutil.rmtree, home, True)
            b = Being(home, seed=seed)
            b.store.save = lambda s: None
            b.store.append_log = lambda e: None
            high = {"task": "task_A"}
            b.world.pay = lambda tid, h=high: 2.0 if tid == h["task"] else 1.0
            solves = collections.Counter()
            act = b.act

            def counting_act(action, task=None, goal_id=None, about=None):
                if action == "solve" and task:
                    solves[task] += 1
                return act(action, task, goal_id=goal_id, about=about)

            b.act = counting_act
            for _ in range(5000):
                b.tick()
            first = (solves["task_A"], solves["task_B"])
            self.assertGreater(first[0], 3 * first[1], seed)
            solves.clear()
            high["task"] = "task_B"
            for _ in range(5000):
                b.tick()
            second = (solves["task_A"], solves["task_B"])
            self.assertGreater(second[1], second[0], seed)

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
