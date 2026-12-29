"""Step 1.1 checks (delta v0.2: developmental affect, limited self-regulation).

Run from the files/ folder:
    python -m unittest being.tests.test_step11 -v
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

from being import appraisal, goals, memory, narrator, reflect  # noqa: E402
from being.loop import Being, new_state  # noqa: E402


class Step11Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def _bad_day(self, state, n=4, affect=-0.4):
        for i in range(n):
            memory.add_episode(state, "bad event %d" % i, ["x"], affect=affect)

    def _block(self, being, names):
        limits = being.store.limits()
        limits["blocked_self_mods"] = list(names)
        with open(being.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)

    # --- reflection: request waits for sleep, then applies with evidence ---
    def test_reflection_proposes_and_sleep_applies(self):
        b, _ = self.make()
        st = b.state
        st["cycle"] = 20
        self._bad_day(st)
        b.reflect()
        entry = st["reflect_log"][-1]
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(entry["target"], "param")
        self.assertEqual(entry["name"], "stress_sensitivity")
        self.assertAlmostEqual(entry["delta"], -0.02, places=6)
        self.assertIsInstance(entry["evidence"], int)
        self.assertEqual(st["affect_params"]["stress_sensitivity"], 0.5)   # not yet
        self.assertEqual(len(st["proposals"]), 1)

        b.sleep_once()
        self.assertAlmostEqual(st["affect_params"]["stress_sensitivity"], 0.48, places=6)
        last = st["self_mod_log"][-1]
        self.assertEqual(last["status"], "applied")
        self.assertEqual(last["evidence"], entry["evidence"])
        self.assertAlmostEqual(last["delta"], -0.02, places=6)
        self.assertEqual(st["proposals"], [])

    def test_lower_stress_sensitivity_lowers_stress_effect(self):
        s0, s1 = new_state(), new_state()
        s1["affect_params"]["stress_sensitivity"] = 0.1
        s0["drives"]["stress"]["x"] = 0.9
        s1["drives"]["stress"]["x"] = 0.9
        ev = {"kind": "caution", "newness": 1.0, "goal_fit": 0.0, "certainty": 0.5}
        a0 = appraisal.appraise(s0, ev)
        a1 = appraisal.appraise(s1, ev)
        self.assertLess(a1["arousal"], a0["arousal"])
        self.assertGreater(a1["valence"], a0["valence"])   # less negative pull from stress

    # --- a request over the cap is rejected at once and never queued ---
    def test_reflection_rejects_over_cap_request(self):
        st = new_state()
        old = st["traits"]["curiosity"]
        entry = reflect.request(st, "trait", "curiosity", 0.10, 1)
        self.assertEqual(entry["status"], "rejected")
        self.assertEqual(entry["delta"], 0.0)
        self.assertEqual(st["proposals"], [])
        self.assertEqual(st["traits"]["curiosity"], old)
        memory.apply_proposals(st, {"blocked_self_mods": []})
        self.assertEqual(st["traits"]["curiosity"], old)
        # a normal positive day gives one small pending trait request
        for i in range(4):
            memory.add_episode(st, "good event %d" % i, ["x"], affect=0.4)
        text, entry = reflect.run(st)
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(entry["trait"], "creativity")
        self.assertLessEqual(abs(entry["delta"]), 0.02 + 1e-9)
        self.assertIsInstance(entry["evidence"], int)
        self.assertIn("next sleep", text)

    # --- total change per sleep is capped; bounds hold ---
    def test_sleep_change_cap_and_bounds(self):
        st = new_state()
        reflect.request(st, "trait", "curiosity", 0.02, 1)
        reflect.request(st, "trait", "caution", 0.02, 2)
        reflect.request(st, "param", "stress_sensitivity", 0.02, 3)
        before = dict(st["traits"])
        used, log = memory.apply_proposals(st, {"blocked_self_mods": []})
        self.assertLessEqual(used, 0.03 + 1e-9)
        total = sum(abs(st["traits"][k] - before[k]) for k in before)
        self.assertLessEqual(total, 0.03 + 1e-9)
        self.assertEqual(len(st["proposals"]), 1)          # the rest waits
        self.assertEqual(st["proposals"][0]["status"], "pending")

        st2 = new_state()
        st2["traits"]["curiosity"] = 0.895
        reflect.request(st2, "trait", "curiosity", 0.02, 1)
        memory.apply_proposals(st2, {"blocked_self_mods": []})
        self.assertLessEqual(st2["traits"]["curiosity"], 0.9 + 1e-9)

    # --- the fence can permanently block a class of self-change ---
    def test_fence_blocks_self_mod_and_unlock(self):
        b, _ = self.make()
        st = b.state
        self._block(b, ["trait:creativity", "unlock:social_warmth"])
        for _ in range(3):
            b.user_message("hi")
            b.tick()
        self.assertEqual(st["counters"]["social_exchange"], 3)
        st["appraisals"] = []          # so only the blocked proposal could move the trait
        reflect.request(st, "trait", "creativity", 0.02, 1)
        c0 = st["traits"]["creativity"]
        b.sleep_once()
        self.assertEqual(st["traits"]["creativity"], c0)
        self.assertEqual(st["self_mod_log"][-1]["status"], "blocked")
        self.assertFalse(st["unlocks"]["social_warmth"])
        blocked = [x for x in st["unlock_log"] if x["name"] == "social_warmth"]
        self.assertEqual(blocked[-1]["status"], "blocked")

    # --- channels: oxytocin-like and cortisol-like have small visible jobs ---
    def test_positive_social_exchange_raises_oxytocin_and_social_weight(self):
        b, _ = self.make()
        st = b.state
        self.assertAlmostEqual(st["channels"]["oxytocin"], 0.5, places=6)
        b.user_message("hello")
        b.tick()
        self.assertGreater(st["channels"]["oxytocin"], 0.5)
        self.assertEqual(st["counters"]["social_exchange"], 1)

        def ask_score(s):
            s["cycle"] = 20
            s["last_ask"] = -10
            s["drives"]["social"]["x"] = 0.35
            ask = [c for c in goals.generate(s, b.world) if c["action"] == "ask"][0]
            return goals.score(s, ask)

        with_ot = ask_score(st)
        st["channels"]["oxytocin"] = 0.5
        without_ot = ask_score(st)
        self.assertGreater(with_ot, without_ot)

    def test_high_cortisol_lowers_exploration(self):
        b, _ = self.make()
        low, high = new_state(), new_state()
        for k in ("curiosity", "social", "order", "competence"):
            high["drives"][k]["x"] = 0.15
        for _ in range(15):
            appraisal.update_channels(low)
            appraisal.update_channels(high)
        self.assertLess(low["channels"]["cortisol"], 0.6)
        self.assertGreater(high["channels"]["cortisol"], 0.6)
        ex_lo = [c for c in goals.generate(low, b.world) if c["action"] == "explore"][0]
        ex_hi = [c for c in goals.generate(high, b.world) if c["action"] == "explore"][0]
        self.assertEqual(ex_lo["feasibility"], 1.0)
        self.assertEqual(ex_hi["feasibility"], 0.5)

    # --- growth: a new social-affect rule unlocks in sleep after a counter ---
    def test_unlock_after_three_exchanges_and_sleep(self):
        b, _ = self.make()
        st = b.state
        for _ in range(3):
            b.user_message("hi")
            b.tick()
        self.assertFalse(st["unlocks"]["social_warmth"])   # not in a cycle
        b.sleep_once()
        self.assertTrue(st["unlocks"]["social_warmth"])
        log = st["unlock_log"][-1]
        self.assertEqual(log["name"], "social_warmth")
        self.assertEqual(log["status"], "unlocked")
        self.assertEqual(log["evidence"], 3)

        ev = {"kind": "social", "goal_fit": 0.5, "certainty": 0.9}
        s0, s1 = new_state(), new_state()
        s1["unlocks"]["social_warmth"] = True
        self.assertGreater(appraisal.appraise(s1, ev)["valence"],
                           appraisal.appraise(s0, ev)["valence"])

    # --- narrator: a little more alive, still tied to numbers and honest ---
    def test_narrator_soft_but_honest(self):
        st = new_state()
        st["drives"]["curiosity"]["x"] = 0.29
        st["drives"]["stress"]["x"] = 0.12
        text = narrator.line(st, "rest", "rest", "rested")
        self.assertIn("Curiosity is 0.29", text)
        self.assertIn("Something in me keeps turning toward new files.", text)
        st["drives"]["curiosity"]["x"] = 0.80
        st["drives"]["stress"]["x"] = 0.55
        text2 = narrator.line(st, "rest", "rest", "rested")
        self.assertIn("Stress is 0.55", text2)
        self.assertIn("I want quieter cycles.", text2)
        with self.assertRaises(ValueError):
            narrator.guard("I feel calm now.")
        with self.assertRaises(ValueError):
            narrator.guard("I am sad.")

    # --- old state files load after the new fields were added ---
    def test_old_state_file_is_upgraded(self):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home)
        del b.state["channels"]["oxytocin"]
        del b.state["affect_params"]
        del b.state["counters"]
        del b.state["unlocks"]
        b.store.save(b.state)
        b2 = Being(home)
        self.assertIn("oxytocin", b2.state["channels"])
        self.assertEqual(b2.state["affect_params"]["stress_sensitivity"], 0.5)
        self.assertEqual(b2.state["counters"]["social_exchange"], 0)
        self.assertFalse(b2.state["unlocks"]["social_warmth"])


if __name__ == "__main__":
    unittest.main()
