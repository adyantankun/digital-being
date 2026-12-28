"""Step 3 checks: deepen the Heart (fuller appraisal, mood, more sleep unlocks
and self-change targets, regulation actions).

Run from the files/ folder:
    python -m unittest being.tests.test_step3 -v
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


class Step3Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def _block(self, being, names):
        limits = being.store.limits()
        limits["blocked_self_mods"] = list(names)
        with open(being.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)

    # --- fuller appraisal: causality, control and norm fit now count ---
    def test_fuller_appraisal_uses_causality_control_norm(self):
        base = {"kind": "creativity", "newness": 0.0, "goal_fit": 0.6,
                "certainty": 0.8, "causality": 0.0, "control": 0.5, "norm_fit": 1.0}

        def val(**kw):
            st = new_state()
            ev = dict(base)
            ev.update(kw)
            return appraisal.appraise(st, ev)["valence"]

        v0 = val()
        self.assertGreater(val(causality=1.0), v0)       # my own good act weighs more
        self.assertGreater(val(control=1.0), v0)         # I could change it
        self.assertLess(val(norm_fit=-1.0), v0)          # it breaks a value
        self.assertLess(val(goal_fit=-0.8, certainty=0.8, control=0.5), 0.0)

    def test_arousal_rises_with_causality_and_low_control(self):
        ev = {"kind": "caution", "newness": 0.0, "goal_fit": 0.0, "certainty": 0.5,
              "causality": 0.0, "control": 0.5}
        a0 = appraisal.appraise(new_state(), ev)["arousal"]
        a1 = appraisal.appraise(new_state(), dict(ev, causality=1.0))["arousal"]
        a2 = appraisal.appraise(new_state(), dict(ev, control=0.0))["arousal"]
        self.assertGreater(a1, a0)
        self.assertGreater(a2, a0)

    # --- burst fades x0.7 per cycle; mood is the slow average ---
    def test_emotion_burst_fades_and_mood_stays_slow(self):
        st = new_state()
        appraisal.appraise(st, {"kind": "creativity", "goal_fit": 1.0, "certainty": 0.8})
        v, ar, m = st["affect"]["valence"], st["affect"]["arousal"], st["affect"]["mood"]
        self.assertGreater(v, 0.0)
        appraisal.fade(st)
        self.assertAlmostEqual(st["affect"]["valence"], round(v * 0.7, 4), places=6)
        self.assertAlmostEqual(st["affect"]["arousal"], round(ar * 0.7, 4), places=6)
        self.assertAlmostEqual(st["affect"]["mood"], m, places=9)
        for _ in range(4):
            appraisal.fade(st)
        self.assertLess(abs(st["affect"]["valence"]), 0.2 * abs(v))
        st2 = new_state()
        for _ in range(10):
            appraisal.appraise(st2, {"kind": "creativity", "goal_fit": 1.0, "certainty": 0.8})
        self.assertGreater(st2["affect"]["mood"], 0.0)
        self.assertLess(st2["affect"]["mood"], st2["affect"]["valence"])
        self.assertLessEqual(abs(st2["affect"]["mood"]), 1.0)

    def test_mood_moves_goal_scores(self):
        b, _ = self.make()
        st = new_state()
        cands = goals.generate(st, b.world)
        ex = [c for c in cands if c["action"] == "explore"][0]
        rest = [c for c in cands if c["action"] == "rest"][0]
        e0, r0 = goals.score(st, ex), goals.score(st, rest)
        st["affect"]["mood"] = 0.5
        e_hi = goals.score(st, ex)
        st["affect"]["mood"] = -0.5
        e_lo, r_lo = goals.score(st, ex), goals.score(st, rest)
        self.assertGreater(e_hi, e0)
        self.assertLess(e_lo, e0)
        self.assertGreater(r_lo, r0)

    # --- more sleep unlocks, one per sleep, each with a valence job ---
    def test_new_unlocks_after_counters_one_per_sleep(self):
        b, _ = self.make()
        st = b.state
        st["counters"]["social_exchange"] = 3
        st["counters"]["explore"] = 3
        b.sleep_once()
        self.assertTrue(st["unlocks"]["social_warmth"])
        self.assertFalse(st["unlocks"]["explore_joy"])      # waits: one per sleep
        self.assertEqual(len(st["unlock_log"]), 1)
        b.sleep_once()
        self.assertTrue(st["unlocks"]["explore_joy"])
        self.assertEqual(len(st["unlock_log"]), 2)

        st["counters"]["solve_success"] = 5
        st["counters"]["frustration"] = 4
        b.sleep_once()
        self.assertTrue(st["unlocks"]["failure_tolerance"])  # first in list order
        self.assertFalse(st["unlocks"]["solve_pride"])
        b.sleep_once()
        self.assertTrue(st["unlocks"]["solve_pride"])

        def val(name, kind, fit):
            s0, s1 = new_state(), new_state()
            if name:
                s1["unlocks"][name] = True
            ev = {"kind": kind, "goal_fit": fit, "certainty": 0.8}
            return appraisal.appraise(s0, ev)["valence"], appraisal.appraise(s1, ev)["valence"]

        for name, kind, fit in (("explore_joy", "curiosity", 0.5),
                                ("solve_pride", "creativity", 0.5),
                                ("failure_tolerance", "caution", -0.6)):
            a, b_ = val(name, kind, fit)
            self.assertGreater(b_, a, name)                 # +0.05 valence
        # the sign must fit the event: tolerance does not boost a good event
        a, b_ = val("failure_tolerance", "caution", 0.3)
        self.assertAlmostEqual(a, b_, places=6)

    def test_unlock_can_be_blocked_by_fence(self):
        b, _ = self.make()
        st = b.state
        self._block(b, ["unlock:solve_pride"])
        st["counters"]["solve_success"] = 5
        b.sleep_once()
        self.assertFalse(st["unlocks"]["solve_pride"])
        self.assertEqual(st["unlock_log"][-1]["status"], "blocked")

    # --- serotonin-like channel: patience when a goal is kept; raises gamma ---
    def test_serotonin_rises_when_goal_is_kept(self):
        st = new_state()
        self.assertAlmostEqual(appraisal.gamma(st), 0.8, places=6)
        for _ in range(2):
            appraisal.note_goal_kept(st, "solve task_A")
        self.assertAlmostEqual(st["channels"]["serotonin"], 0.5, places=6)   # 2 cycles: no rise
        appraisal.note_goal_kept(st, "solve task_A")
        self.assertEqual(st["work"]["goal_cycles"], 3)
        self.assertGreater(st["channels"]["serotonin"], 0.5)
        self.assertGreater(appraisal.gamma(st), 0.8)
        appraisal.note_goal_kept(st, "explore task_B")      # goal changed
        self.assertEqual(st["work"]["goal_cycles"], 1)
        st["channels"]["serotonin"] = 1.0
        self.assertAlmostEqual(appraisal.gamma(st), 0.85, places=6)          # +0.05 max
        appraisal.update_channels(st)
        self.assertLess(st["channels"]["serotonin"], 1.0)   # fades toward 0.5

    def test_patience_changes_learning_delta(self):
        b, _ = self.make()
        b.act("solve", "task_A")
        self.assertGreater(b.state["q"]["solve:task_A"], 0.0)
        low = b.learn("solve:task_A", 1.0, 0.0)             # gamma 0.8
        self.assertLess(low["delta"], 0.0)
        b.state["channels"]["serotonin"] = 1.0              # gamma 0.85
        hot = b.learn("solve:task_A", 1.0, 0.0)
        self.assertGreater(hot["delta"], low["delta"])

    # --- self-change targets: drive set-points and decay rates ---
    def test_reflect_asks_drive_set_point_on_mixed_day(self):
        st = new_state()
        st["cycle"] = 20
        for i in range(4):
            memory.add_episode(st, "mixed %d" % i, ["x"], affect=0.0)
        st["drives"]["curiosity"]["x"] = 0.20                # need 0.70 > 0.5
        text, entry = reflect.run(st)
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(entry["target"], "drive_set")
        self.assertEqual(entry["name"], "curiosity")
        self.assertAlmostEqual(entry["delta"], -0.02, places=6)
        self.assertIn("next sleep", text)
        used, log = memory.apply_proposals(st, {"blocked_self_mods": []})
        self.assertAlmostEqual(st["drives"]["curiosity"]["set"], 0.88, places=6)
        self.assertEqual(log[-1]["status"], "applied")
        self.assertEqual(log[-1]["target"], "drive_set")

        st2 = new_state()                                    # nothing unmet: no change
        st2["cycle"] = 20
        for i in range(4):
            memory.add_episode(st2, "mixed %d" % i, ["x"], affect=0.0)
        text, entry = reflect.run(st2)
        self.assertEqual(entry["status"], "none")

    def test_reflect_asks_decay_change_and_target_limits(self):
        st = new_state()
        st["cycle"] = 20
        for i in range(4):
            memory.add_episode(st, "bad %d" % i, ["x"], affect=-0.4)
        st["drives"]["social"]["x"] = 0.15                   # need 0.70 > 0.6
        text, entry = reflect.run(st)
        self.assertEqual(entry["target"], "drive_decay")
        self.assertEqual(entry["name"], "social")
        self.assertAlmostEqual(entry["delta"], -0.002, places=6)
        decay0 = st["drives"]["social"]["decay"]
        memory.apply_proposals(st, {"blocked_self_mods": []})
        self.assertAlmostEqual(st["drives"]["social"]["decay"], decay0 - 0.002, places=6)

        st2 = new_state()                                    # too big for a set point
        e = reflect.request(st2, "drive_set", "curiosity", 0.05, 1)
        self.assertEqual(e["status"], "rejected")
        self.assertEqual(st2["proposals"], [])

        st3 = new_state()                                    # the fence can block it
        reflect.request(st3, "drive_set", "curiosity", -0.02, 1)
        used, log = memory.apply_proposals(st3, {"blocked_self_mods": ["drive_set:curiosity"]})
        self.assertEqual(log[-1]["status"], "blocked")
        self.assertAlmostEqual(st3["drives"]["curiosity"]["set"], 0.90, places=6)

        st4 = new_state()                                    # bounds hold
        st4["drives"]["curiosity"]["decay"] = 0.001
        reflect.request(st4, "drive_decay", "curiosity", -0.002, 1)
        memory.apply_proposals(st4, {"blocked_self_mods": []})
        self.assertAlmostEqual(st4["drives"]["curiosity"]["decay"], 0.0, places=6)

    # --- regulation actions: label, rest, reappraise ---
    def test_label_softens_a_bad_burst(self):
        ev = {"kind": "caution", "newness": 0.0, "goal_fit": -0.8, "certainty": 0.8,
              "causality": 0.5, "control": 0.3}
        raw = appraisal.appraise(new_state(), ev)
        lab = appraisal.appraise(new_state(), ev, regulation="label")
        self.assertLess(raw["valence"], 0.0)
        self.assertGreater(lab["valence"], raw["valence"])   # less negative
        self.assertLess(lab["arousal"], raw["arousal"])
        self.assertAlmostEqual(lab["valence"], round(raw["valence"] * 0.9, 4), places=4)
        self.assertAlmostEqual(lab["arousal"], round(raw["arousal"] * 0.9, 4), places=4)
        # a good burst is not cut by labeling
        pos = {"kind": "creativity", "goal_fit": 0.8, "certainty": 0.8}
        self.assertAlmostEqual(
            appraisal.appraise(new_state(), pos, regulation="label")["valence"],
            appraisal.appraise(new_state(), pos)["valence"], places=6)

        b, _ = self.make()
        r = b.act("label")
        self.assertEqual(r["outcome"], "labelled")
        text = narrator.line(b.state, "label", "label", r["outcome"])
        self.assertIn("I name the state", text)
        self.assertIn("valence", text)
        self.assertIn("label", b.state["episodic"][-1]["tags"])

    def test_reappraise_changes_weight_not_facts(self):
        b, _ = self.make()
        st = b.state
        ep = memory.add_episode(st, "solve task_B: failure", ["solve", "task_B", "failure"],
                                affect=-0.4)
        ep2 = memory.add_episode(st, "explore task_A: seen", ["explore", "task_A", "seen"],
                                 affect=0.3)
        r = b.act("reappraise")
        self.assertTrue(r["outcome"].startswith("reappraised event"))
        self.assertEqual(ep["event"], "solve task_B: failure")      # the record stays
        self.assertAlmostEqual(ep["valence"], -0.35, places=6)
        self.assertEqual(ep["reappraised"], 1)
        self.assertAlmostEqual(ep2["valence"], 0.3, places=6)       # good memory untouched
        text = narrator.line(b.state, "reappraise", "reappraise", r["outcome"])
        self.assertIn("I do not change what happened.", text)

        b2, _ = self.make()
        r2 = b2.act("reappraise")
        self.assertEqual(r2["outcome"], "nothing to reappraise")

    def test_regulation_goals_appear_when_needed(self):
        b, _ = self.make()
        st = new_state()
        st["affect"]["valence"] = 0.2
        st["affect"]["arousal"] = 0.1
        cands = goals.generate(st, b.world)
        self.assertEqual(len(cands), 5)
        lbl = [c for c in cands if c["id"] == "label"][0]
        self.assertEqual(lbl["feasibility"], 0.0)
        self.assertFalse([c for c in cands if c["id"] == "reappraise"])

        st["affect"]["arousal"] = 0.8
        lbl = [c for c in goals.generate(st, b.world) if c["id"] == "label"][0]
        self.assertEqual(lbl["feasibility"], 1.0)

        memory.add_episode(st, "solve task_B: failure", ["solve", "task_B", "failure"],
                           affect=-0.4)
        st["affect"]["valence"] = -0.4
        cands = goals.generate(st, b.world)
        re_ = [c for c in cands if c["id"] == "reappraise"][0]
        self.assertEqual(re_["feasibility"], 1.0)
        self.assertFalse([c for c in cands if c["id"] == "label"])
        rest = [c for c in cands if c["id"] == "rest"][0]
        self.assertGreater(goals.score(st, re_), goals.score(st, rest))

    def test_tick_chooses_label_under_high_arousal(self):
        b, _ = self.make()
        st = b.state
        for k in ("curiosity", "social", "order", "competence"):
            st["drives"][k]["x"] = st["drives"][k]["set"]   # good drives satisfied
        st["drives"]["stress"]["x"] = 0.70
        st["affect"]["valence"] = -0.5
        st["affect"]["arousal"] = 0.9
        self.assertEqual(b.tick(), "label")                  # returns the chosen goal id
        last = b.store.log_lines()[-1]
        self.assertEqual(last["action"], "label")
        self.assertEqual(last["outcome"], "labelled")

    # --- old state files load after the Step 3 fields were added ---
    def test_old_state_file_is_upgraded(self):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home)
        del b.state["channels"]["serotonin"]
        del b.state["unlocks"]["explore_joy"]
        del b.state["unlocks"]["failure_tolerance"]
        del b.state["unlocks"]["solve_pride"]
        b.state["work"].pop("goal_cycles", None)
        b.state["work"].pop("last_goal", None)
        b.store.save(b.state)
        b2 = Being(home)
        self.assertAlmostEqual(b2.state["channels"]["serotonin"], 0.5, places=6)
        self.assertFalse(b2.state["unlocks"]["explore_joy"])
        self.assertFalse(b2.state["unlocks"]["failure_tolerance"])
        self.assertFalse(b2.state["unlocks"]["solve_pride"])
        self.assertEqual(b2.state["work"]["goal_cycles"], 0)
        self.assertIsNone(b2.state["work"]["last_goal"])


if __name__ == "__main__":
    unittest.main()
