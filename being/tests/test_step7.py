"""Step 7 checks: the fly memory slot (one small spiking mushroom-body circuit
from FlyWire, with dopamine-like reward prediction error), compared with v0.

Run from the files/ folder:
    python -m unittest being.tests.test_step7 -v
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

from being import appraisal, fly_demo, fly_memory as fm  # noqa: E402
from being.loop import Being  # noqa: E402


class Step7Test(unittest.TestCase):
    def make(self, seed=0, params=None):
        return fm.FlyMemory(seed=seed, params=params)

    # --- the subset is real FlyWire data and small ---
    def test_subset_is_small_real_flywire(self):
        f = self.make()
        self.assertEqual(len(f.neurons), 141)
        self.assertEqual((len(f.kcs), len(f.dans), len(f.mbons)), (120, 20, 1))
        self.assertEqual(len(f.conns), 374)
        for n in f.neurons:
            self.assertGreater(n["root_id"], 10 ** 16)          # FlyWire root ids
            self.assertEqual(n["side"], "right")
            self.assertIn(n["cell_type"], ("KCg-m", "PAM01", "MBON22"))
        for c in f.conns:
            self.assertGreater(c["synapses"], 0)
            self.assertIn((c["pre_role"], c["post_role"]),
                          (("DAN", "KC"), ("KC", "MBON")))
        # every KC in the cut has real DAN input and real MBON output
        self.assertTrue(all(s > 0 for s in f.kc_syn_to_mbon))
        self.assertTrue(all(s > 0 for s in f.kc_syn_from_dan))
        self.assertEqual(sum(f.kc_syn_to_mbon), 604)
        self.assertEqual(sum(f.kc_syn_from_dan), 286)
        # the data files stay small (no big download at run time)
        for name in ("neurons.csv", "connections.csv"):
            p = os.path.join(fm.DATA_DIR, name)
            self.assertLess(os.path.getsize(p), 30 * 1024)

    # --- it really is a spiking circuit ---
    def test_circuit_spikes_and_probes_do_not_learn(self):
        f = self.make()
        self.assertEqual(f.dan_baseline, 40)                    # 20 DAN x 2 spikes
        idle = f._run(None, 0.0)                                # no cue, no food
        self.assertEqual(idle["mbon_spikes"], 0)
        self.assertEqual(idle["dan_spikes"], f.dan_baseline)
        self.assertEqual(sum(idle["kc_spikes"]), 0)
        cue = f._run(f.patterns[fm.CUE_A], 0.0)                 # cue alone, untrained
        self.assertEqual(cue["mbon_spikes"], 0)
        self.assertTrue(all(cue["kc_spikes"][i] == 3 for i in f.patterns[fm.CUE_A]))
        self.assertTrue(all(cue["kc_spikes"][i] == 0
                            for i in range(len(f.kcs)) if i not in f.patterns[fm.CUE_A]))
        self.assertEqual(f.probe(fm.CUE_B), 0)
        w = list(f.w)
        f.probe(fm.CUE_A)
        self.assertEqual(f.w, w)                                # a probe never learns

    # --- it learns cue -> food ---
    def test_learns_cue_food(self):
        f = self.make()
        before = f.probe(fm.CUE_A)
        w_before = list(f.w)
        for _ in range(fm.PAIR_TRIALS):
            res = f.trial(fm.CUE_A, food=1.0)
            self.assertGreater(res["delta"], 0.0)               # food is better than expected
        learned = f.probe(fm.CUE_A)
        self.assertEqual(before, 0)
        self.assertEqual(learned, 3)                            # MBON now answers the cue
        self.assertGreaterEqual(learned, before + 2)
        self.assertEqual(f.probe(fm.CUE_B), 0)                  # the other cue stays quiet
        # only KCs that carried the cue got stronger
        for i in f.patterns[fm.CUE_A]:
            self.assertGreater(f.w[i], w_before[i])
        for i in range(len(f.kcs)):
            if i not in f.patterns[fm.CUE_A]:
                self.assertEqual(f.w[i], w_before[i])

    # --- dopamine carries a reward prediction error ---
    def test_dopamine_carries_prediction_error(self):
        f = self.make()
        first = f.trial(fm.CUE_A, food=1.0)
        self.assertEqual(first["dan_spikes"], 80)               # 4 spikes/DAN: burst
        self.assertAlmostEqual(first["delta"], 0.3333, places=4)
        for _ in range(fm.PAIR_TRIALS - 1):
            last = f.trial(fm.CUE_A, food=1.0)
        # after learning, the same food causes a smaller burst (it is predicted)
        self.assertLess(last["delta"], first["delta"])
        self.assertGreater(last["delta"], 0.0)
        # reward stops: the cue now predicts food, so DAN is silent (pause)
        stopped = f.trial(fm.CUE_A, food=0.0)
        self.assertEqual(stopped["dan_spikes"], 0)
        self.assertLess(stopped["delta"], 0.0)
        self.assertAlmostEqual(stopped["delta"], -1.0, places=3)
        # once the cue predicts nothing again, DAN returns to its tonic baseline
        for _ in range(fm.EXTINCT_TRIALS):
            res = f.trial(fm.CUE_A, food=0.0)
        self.assertEqual(res["dan_spikes"], f.dan_baseline)
        self.assertEqual(res["delta"], 0.0)

    # --- it forgets when reward stops ---
    def test_forgets_when_reward_stops(self):
        f = self.make()
        for _ in range(fm.PAIR_TRIALS):
            f.trial(fm.CUE_A, food=1.0)
        learned = f.probe(fm.CUE_A)
        w_learned = list(f.w)
        probes = []
        for _ in range(fm.EXTINCT_TRIALS):
            f.trial(fm.CUE_A, food=0.0)
            probes.append(f.probe(fm.CUE_A))
        self.assertEqual(learned, 3)
        self.assertEqual(probes[:4], [3, 1, 0, 0])              # cue answer drops to zero
        self.assertEqual(probes[-1], 0)                         # back to the untrained level
        half = fm._half_trial(probes, 0, learned * fm.FORGET_HALF)
        self.assertEqual(half, 2)
        for i in f.patterns[fm.CUE_A]:
            self.assertLess(f.w[i], w_learned[i])
        # forgetting is not damage: the same cue can be learned again
        for _ in range(6):
            f.trial(fm.CUE_A, food=1.0)
        self.assertEqual(f.probe(fm.CUE_A), 3)
        self.assertEqual(f.probe(fm.CUE_B), 0)

    # --- learning needs dopamine and a KC spike ---
    def test_learning_is_dopamine_gated_and_matches_the_rule(self):
        f = self.make()
        w = list(f.w)
        r = f.trial(fm.CUE_A, food=1.0, learn=False)            # teaching signal, no learning
        self.assertAlmostEqual(r["delta"], 0.3333, places=4)
        self.assertEqual(f.w, w)
        # zero dopamine means zero change
        f2 = self.make()
        for _ in range(fm.PAIR_TRIALS + fm.EXTINCT_TRIALS):
            f2.trial(fm.CUE_A, food=1.0 if f2.trials < fm.PAIR_TRIALS else 0.0)
        w2 = list(f2.w)
        z = f2.trial(fm.CUE_A, food=0.0)                        # MBON silent: delta 0
        self.assertEqual(z["delta"], 0.0)
        self.assertEqual(f2.w, w2)
        # the weight change follows the stated rule exactly
        f3 = self.make()
        before = list(f3.w)
        r3 = f3.trial(fm.CUE_A, food=1.0)
        for i, sp in enumerate(r3["kc_spikes"]):
            want = before[i] + (fm.ETA * r3["delta"] * sp * f3.gain[i] if sp else 0.0)
            want = max(0.0, min(f3.w_max, want))
            self.assertAlmostEqual(f3.w[i], want, places=9)

    # --- anatomy sets the learning gain ---
    def test_anatomy_sets_learning_gain(self):
        f = self.make()
        kcs = f.kcs
        mean_syn = sum(f.kc_syn_from_dan) / float(len(kcs))
        for i in range(len(kcs)):
            self.assertAlmostEqual(f.gain[i], f.kc_syn_from_dan[i] / mean_syn, places=9)
        hi = max(range(len(kcs)), key=lambda i: f.kc_syn_from_dan[i])
        lo = min(range(len(kcs)), key=lambda i: f.kc_syn_from_dan[i])
        self.assertGreater(f.kc_syn_from_dan[hi], f.kc_syn_from_dan[lo])
        self.assertGreater(f.gain[hi], f.gain[lo])
        # same spikes and same delta: the KC with more PAM01 input grows more
        self.assertGreater(f.gain[hi] / f.gain[lo], 2.0)
        # starting weights are the real KC->MBON synapse counts x BASE_W
        for i in range(len(kcs)):
            self.assertAlmostEqual(f.w_start[i], fm.BASE_W * f.kc_syn_to_mbon[i], places=12)

    # --- side by side with v0 memory ---
    def test_compare_with_v0_side_by_side(self):
        res = fm.compare_with_v0(seed=0)
        fly, v0 = res["fly"], res["v0"]
        n = 1 + res["pair_trials"] + res["extinction_trials"]
        self.assertEqual(len(fly["probe"]), n)
        self.assertEqual(len(v0["probe"]), n)
        # v0 keeps its old number rule and constants
        self.assertEqual(fm.V0_ALPHA, 0.2)
        self.assertEqual(fm.V0_GAMMA, appraisal.GAMMA_BASE)
        self.assertIn("Q <- Q + 0.2 * (r + 0.8 * Q - Q)", v0["rule"])
        # both learn cue -> food
        self.assertEqual(fly["before"], 0)
        self.assertEqual(fly["learned"], 3)
        self.assertEqual(v0["before"], 0.0)
        self.assertEqual(v0["learned"], 1.0)
        # both forget when reward stops
        self.assertEqual(fly["after_extinction"], 0)
        self.assertEqual(fly["after_extinction"], fly["before"])
        self.assertLess(v0["after_extinction"], v0["learned"])
        self.assertAlmostEqual(v0["after_extinction"], 0.96 ** 15, places=4)
        # the fly circuit forgets faster in this run; the numbers are reported
        self.assertEqual(fly["forget_half_trial"], 2)
        self.assertIsNone(v0["forget_half_trial"])
        # the fly curve is a spiking one; v0 is a number in 0..1
        self.assertTrue(all(isinstance(x, int) for x in fly["probe"]))
        self.assertTrue(all(0.0 <= x <= 1.0 for x in v0["probe"]))
        # first delta of v0 is the plain rule too
        self.assertAlmostEqual(v0["delta"][0], 1.0, places=6)
        self.assertLess(v0["delta"][res["pair_trials"]], 0.0)
        # the check is deterministic
        self.assertEqual(fm.compare_with_v0(seed=0), res)

    def test_learning_holds_across_seeds(self):
        for seed in (0, 1, 2, 7):
            f = self.make(seed=seed)
            self.assertEqual(f.probe(fm.CUE_A), 0)
            for _ in range(fm.PAIR_TRIALS):
                f.trial(fm.CUE_A, food=1.0)
            self.assertEqual(f.probe(fm.CUE_A), 3, seed)
            self.assertEqual(f.probe(fm.CUE_B), 0, seed)
            for _ in range(fm.EXTINCT_TRIALS):
                f.trial(fm.CUE_A, food=0.0)
            self.assertEqual(f.probe(fm.CUE_A), 0, seed)

    # --- the demo writes its comparison; the being's v0 memory is untouched ---
    def test_demo_writes_result_and_being_state_is_untouched(self):
        home = tempfile.mkdtemp(prefix="being_fly_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home, seed=7)
        for _ in range(3):
            b.tick()
        snap = json.dumps({k: b.state[k] for k in ("cycle", "q", "expect", "episodic",
                                                   "semantic", "drives", "traits")},
                          sort_keys=True)
        res = fly_demo.run(seed=0, home=home)
        self.assertIn("Fly memory slot vs v0 memory", res["table"])
        self.assertIn("fly (MBON spikes)", res["table"])
        path = os.path.join(home, "fly_comparison.json")
        self.assertTrue(os.path.exists(path))
        with open(path, "r", encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved["fly"]["learned"], 3)
        self.assertEqual(saved["v0"]["learned"], 1.0)
        self.assertEqual(saved["fly"]["after_extinction"], 0)
        self.assertEqual(saved["v0"]["after_extinction"], res["v0"]["after_extinction"])
        # the fly slot runs beside v0; it changes no being number
        self.assertEqual(json.dumps({k: b.state[k] for k in ("cycle", "q", "expect",
                                                             "episodic", "semantic",
                                                             "drives", "traits")},
                                    sort_keys=True), snap)


if __name__ == "__main__":
    unittest.main()
