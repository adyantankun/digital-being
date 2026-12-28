"""Step 8 checks: the fly choice slot (one small central-complex-style spiking
network that learns a tiny fixed context-choice task), beside v0's chooser.

Run from the files/ folder:
    python -m unittest being.tests.test_step8 -v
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

from being import appraisal, choice_demo, fly_choice as fc  # noqa: E402
from being.loop import Being  # noqa: E402


class Step8Test(unittest.TestCase):
    def make(self, params=None):
        return fc.FlyChoice(params=params)

    def train(self, agent, seed=0, pairs=fc.TRAIN_PAIRS):
        """Train one agent on the same fixed task schedule as compare_with_v0."""
        import random
        rng = random.Random(seed)
        luck = {name: [rng.random() for _ in range(pairs)] for name in fc.CONTEXTS}
        for i in range(pairs):
            for name in fc.CONTEXTS:
                action = agent.probe(name)
                r = fc._reward(luck[name][i], action, name)
                agent.trial(name, r)

    # --- the circuit is small and spiking, and chance is 0.50 before learning ---
    def test_small_spiking_circuit_and_untrained_chance(self):
        f = self.make()
        self.assertEqual(len(f.w), 2)                 # 2 context neurons
        self.assertEqual(len(f.w[0]), 2)              # 2 choice neurons
        # no cue: no spikes
        idle = f._run(None)
        self.assertEqual(idle["context_spikes"], [0, 0])
        self.assertEqual(idle["choice_spikes"], [0, 0])
        self.assertEqual(idle["action"], 0)
        # one context cue: that context fires, the other stays quiet
        a = f._run("A")
        self.assertEqual(a["context_spikes"], [3, 0])
        self.assertEqual(a["choice_spikes"], [1, 1])  # tie at the start
        self.assertEqual(a["first_spike"], [16, 16])
        self.assertEqual(a["action"], 0)              # tie goes to L
        b = f._run("B")
        self.assertEqual(b["context_spikes"], [0, 3])
        self.assertEqual(b["action"], 0)              # still the tie rule (L)
        # untrained: L in both contexts = 50% correct on the balanced task
        acc, per = fc._probe_accuracy(f)
        self.assertEqual(acc, fc.CHANCE)
        self.assertEqual(per, {"A": 1.0, "B": 0.0})
        self.assertEqual(fc.CHANCE, 0.5)
        # a probe never learns
        w, v, trials = [row[:] for row in f.w], [row[:] for row in f.v], f.trials
        f.probe("A")
        f.probe("B")
        self.assertEqual(f.w, w)
        self.assertEqual(f.v, v)
        self.assertEqual(f.trials, trials)

    def test_winner_take_all_and_mutual_inhibition(self):
        f = self.make()
        # stronger weight on the right column makes the right choice win
        f.w = [[0.60, 0.90], [0.60, 0.90]]
        res = f._run("A")
        self.assertEqual(res["action"], 1)
        self.assertIsNotNone(res["first_spike"][1])
        # the faster winner either silences its rival or makes it much slower
        self.assertTrue(res["first_spike"][0] is None
                        or res["first_spike"][1] < res["first_spike"][0])
        # the winner spikes first; the slower rival is held back by inhibition
        ctx = {"A": 0, "B": 1}
        for name in fc.CONTEXTS:
            f2 = fc.FlyChoice()
            self.train(f2, seed=0)
            r = f2._run(name)
            want = ctx[name]
            self.assertEqual(r["action"], want)
            self.assertLess(r["first_spike"][want], r["first_spike"][1 - want])
            self.assertEqual(r["first_spike"][want], 16)
            self.assertEqual(r["first_spike"][1 - want], 25)

    # --- it learns the fixed task and beats chance ---
    def test_learns_task_and_beats_chance(self):
        f = self.make()
        before = fc._probe_accuracy(f)[0]
        self.assertEqual(before, 0.5)
        self.train(f, seed=0)
        acc, per = fc._probe_accuracy(f)
        self.assertGreater(acc, fc.CHANCE + 0.25)      # beats chance by a wide margin
        self.assertGreaterEqual(acc, 0.75)
        self.assertGreaterEqual(per["A"], 0.75)
        self.assertGreaterEqual(per["B"], 0.75)
        # the correct context-choice weight is now the higher one
        self.assertGreater(f.w[0][0], f.w[0][1])       # A: L > R
        self.assertGreater(f.w[1][1], f.w[1][0])       # B: R > L
        # and the wrong pair fell, while the correct pair rose or held
        self.assertLess(f.w[0][1], fc.W_START)
        self.assertLess(f.w[1][0], fc.W_START)

    def test_learning_holds_across_seeds(self):
        for seed in (0, 1, 2, 7):
            res = fc.compare_with_v0(seed=seed)
            self.assertEqual(res["fly"]["before"], 0.5, seed)
            self.assertEqual(res["v0"]["before"], 0.5, seed)
            self.assertGreaterEqual(res["fly"]["accuracy"], 0.75, seed)
            self.assertGreaterEqual(res["fly"]["per_context"]["A"], 0.75, seed)
            self.assertGreaterEqual(res["fly"]["per_context"]["B"], 0.75, seed)
            # the last point of the curve equals the final probe accuracy
            self.assertEqual(res["fly"]["curve"][-1]["accuracy"], res["fly"]["accuracy"])

    # --- reward prediction error, chosen-pair-only plasticity ---
    def test_learning_rule_and_prediction_error(self):
        # reward 1 at start: positive delta; the rule matches exactly
        f = self.make()
        w0 = [row[:] for row in f.w]
        r = f.trial("A", 1.0)
        self.assertEqual(r["action"], 0)
        self.assertEqual(r["delta"], 0.5)              # 1.0 - 0.5
        self.assertEqual(r["context_spikes"], [3, 0])
        self.assertGreater(r["choice_spikes"][0], 0)
        self.assertAlmostEqual(f.v[0][0], 0.5 + fc.V_ALPHA * 0.5, places=9)
        self.assertAlmostEqual(f.w[0][0], fc.W_START + fc.W_ETA * 0.5, places=9)
        # exactly one pair changed; the other three stay at their start values
        self.assertEqual(f.w[0][1], w0[0][1])
        self.assertEqual(f.w[1], w0[1])
        self.assertEqual(f.v[0][1], fc.V_START)
        self.assertEqual(f.v[1], [fc.V_START, fc.V_START])
        # repeated reward 1 makes delta fall (reward becomes predicted)
        r2 = f.trial("A", 1.0)
        self.assertEqual(r2["action"], 0)
        self.assertLess(r2["delta"], r["delta"])
        self.assertGreater(r2["delta"], 0.0)
        # reward stops for that chosen option: negative delta, weight falls
        w_before = f.w[0][0]
        r3 = f.trial("A", 0.0)
        self.assertEqual(r3["action"], 0)
        self.assertLess(r3["delta"], 0.0)
        self.assertLess(f.w[0][0], w_before)
        # a trial with learn=False changes no number
        w, v = [row[:] for row in f.w], [row[:] for row in f.v]
        r4 = f.trial("A", 0.0, learn=False)
        self.assertLess(r4["delta"], 0.0)
        self.assertEqual(f.w, w)
        self.assertEqual(f.v, v)
        # an unrewarded choice drops below the other option: the next probe switches
        f2 = self.make()
        self.assertEqual(f2.probe("A"), 0)
        f2.trial("A", 0.0)
        self.assertLess(f2.w[0][0], f2.w[0][1])
        self.assertEqual(f2.probe("A"), 1)

    # --- side by side with v0's chooser ---
    def test_compare_with_v0_side_by_side(self):
        res = fc.compare_with_v0(seed=0)
        fly, v0 = res["fly"], res["v0"]
        self.assertEqual(res["chance"], 0.5)
        self.assertEqual(res["correct"], {"A": "L", "B": "R"})
        self.assertEqual(res["train_trials"], 80)
        self.assertEqual(res["test_trials"], 40)
        self.assertEqual(fly["neurons"], {"context": 2, "choice": 2})
        self.assertEqual(len(fly["curve"]), res["train_trials"] // 2 + 1)
        self.assertEqual(len(v0["curve"]), res["train_trials"] // 2 + 1)
        # both start at chance and beat it after training
        self.assertEqual(fly["before"], 0.5)
        self.assertEqual(v0["before"], 0.5)
        self.assertGreater(fly["accuracy"], 0.5 + 0.25)
        self.assertGreater(v0["accuracy"], 0.5)
        self.assertEqual(fly["test_trials"], 40)
        self.assertEqual(v0["test_trials"], 40)
        # v0 keeps its plain number rule and constants
        self.assertEqual(fc.V0_ALPHA, 0.2)
        self.assertEqual(fc.V0_RULE, "q <- q + 0.2 * (r - q)")
        self.assertIn("0.2", v0["rule"])
        self.assertEqual(v0["q_start"], 0.5)
        # fly has spiking weights; v0 has one number per pair
        self.assertEqual(len(fly["w"]), 2)
        self.assertEqual(len(fly["v"]), 2)
        self.assertEqual(len(v0["q"]), 2)
        for row in fly["w"] + fly["v"] + v0["q"]:
            self.assertEqual(len(row), 2)
        # the check is deterministic
        self.assertEqual(fc.compare_with_v0(seed=0), res)
        # v0's number rule follows exactly: q <- q + 0.2 * (r - q)
        v = fc.V0Chooser()
        d = v.trial("A", 1.0)
        self.assertEqual(d["action"], 0)
        self.assertAlmostEqual(d["delta"], 0.5, places=4)
        self.assertAlmostEqual(v.q[0][0], 0.6, places=6)
        self.assertAlmostEqual(v.q[0][1], 0.5, places=6)

    # --- the demo writes its comparison; the being's state is untouched ---
    def test_demo_writes_result_and_being_state_is_untouched(self):
        home = tempfile.mkdtemp(prefix="being_choice_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home, seed=7)
        for _ in range(3):
            b.tick()
        keys = ("cycle", "q", "expect", "episodic", "semantic", "drives", "traits")
        snap = json.dumps({k: b.state[k] for k in keys}, sort_keys=True)
        res = choice_demo.run(seed=0, home=home)
        self.assertIn("Fly choice slot vs v0 chooser", res["table"])
        self.assertIn("fly (spikes)", res["table"])
        self.assertIn("v0 (numbers)", res["table"])
        self.assertIn("Chance = 0.50", res["table"])
        path = os.path.join(home, "fly_choice.json")
        self.assertTrue(os.path.exists(path))
        with open(path, "r", encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved["fly"]["before"], 0.5)
        self.assertEqual(saved["v0"]["before"], 0.5)
        self.assertEqual(saved["fly"]["accuracy"], res["fly"]["accuracy"])
        self.assertGreater(saved["fly"]["accuracy"], 0.5)
        # the fly choice slot runs beside v0; it changes no being number
        self.assertEqual(json.dumps({k: b.state[k] for k in keys}, sort_keys=True), snap)
        # v0 constant 0.2 is the same as the being's learning rate (element 19)
        self.assertEqual(appraisal.GAMMA_BASE, 0.8)


if __name__ == "__main__":
    unittest.main()
