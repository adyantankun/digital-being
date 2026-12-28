"""Fly memory slot (Step 7, elements 13, 14, 19): one small spiking memory circuit.

The circuit is one gamma-lobe compartment of the right mushroom body from
FlyWire v783 (Dorkenwald 2024):
  - 120 Kenyon cells (KCg-m),
  - 20 dopamine neurons (PAM01),
  - 1 MBON (MBON22, cholinergic).
Edges come from the FlyWire connection table (synapse counts):
  - DAN -> KC: sets the learning gain of each KC (anatomy-constrained),
  - KC  -> MBON: starting synaptic weight (synapses x BASE_W).
One model edge is added, not in the subset: MBON -> DAN inhibition, the
feedback loop that lets dopamine carry a reward prediction error
(Lazar 2023). The word "dopamine" here is a signal in a model, not a feeling.

All numbers are design choices; see Parameters.md section 15.
"""
import csv
import os
import random

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fly_data")

# --- circuit constants (design choices) ---
DT_MS = 1.0
TAU_MS = 10.0
DECAY = 0.9048                 # e^(-1/10)
REFRACTORY = 2                 # steps
TRIAL_STEPS = 50
CUE_END = 30                   # cue in steps 0..29, food in steps 30..49
CUE_N = 12                     # KCs in one cue pattern (10% of 120)
KC_CURRENT = 0.20
BASE_W = 0.008                 # weight per KC->MBON synapse (before learning)
W_MAX_MULT = 12.0              # max weight = 12 x the largest starting weight
DAN_TONIC = 0.105              # baseline DAN drive (1 spike per trial)
FOOD_CURRENT = 0.25            # food drive to DAN (unconditional stimulus)
INH_PER_SPIKE = 0.06           # MBON inhibition on DAN per MBON spike
ETA = 0.02                     # learning rate (three-factor, DAN-gated)
BURST_MULT = 3.0               # burst to +1 at 4x baseline DAN spikes
DELTA_MIN, DELTA_MAX = -1.0, 1.0

CUE_A = "A"
CUE_B = "B"


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def load_subset(folder=DATA_DIR):
    """Read the FlyWire subset (neurons.csv, connections.csv). Pure stdlib."""
    neurons, conns = [], []
    with open(os.path.join(folder, "neurons.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            row["root_id"] = int(row["root_id"])
            neurons.append(row)
    with open(os.path.join(folder, "connections.csv"), newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            conns.append({"pre_root_id": int(row["pre_root_id"]),
                          "post_root_id": int(row["post_root_id"]),
                          "pre_role": row["pre_role"], "post_role": row["post_role"],
                          "synapses": int(row["synapses"])})
    return neurons, conns


class FlyMemory:
    """Spiking mushroom-body memory: cue -> MBON response, taught by DAN."""

    def __init__(self, folder=DATA_DIR, seed=0, params=None):
        self.neurons, self.conns = load_subset(folder)
        self.kcs = [n for n in self.neurons if n["role"] == "KC"]
        self.dans = [n for n in self.neurons if n["role"] == "DAN"]
        self.mbons = [n for n in self.neurons if n["role"] == "MBON"]
        if not self.kcs or not self.dans or len(self.mbons) != 1:
            raise ValueError("circuit needs KC, DAN and exactly one MBON")
        self.p = dict(DECAY=DECAY, REFRACTORY=REFRACTORY, TRIAL_STEPS=TRIAL_STEPS,
                      CUE_END=CUE_END, CUE_N=CUE_N, KC_CURRENT=KC_CURRENT,
                      BASE_W=BASE_W, W_MAX_MULT=W_MAX_MULT, DAN_TONIC=DAN_TONIC,
                      FOOD_CURRENT=FOOD_CURRENT, INH_PER_SPIKE=INH_PER_SPIKE,
                      ETA=ETA, BURST_MULT=BURST_MULT)
        if params:
            self.p.update(params)
        kc_out = {c["pre_root_id"]: c["synapses"] for c in self.conns
                  if c["pre_role"] == "KC" and c["post_role"] == "MBON"}
        dan_in = {}
        for c in self.conns:
            if c["pre_role"] == "DAN" and c["post_role"] == "KC":
                dan_in[c["post_root_id"]] = dan_in.get(c["post_root_id"], 0) + c["synapses"]
        self.kc_syn_to_mbon = [kc_out.get(n["root_id"], 0) for n in self.kcs]
        self.kc_syn_from_dan = [dan_in.get(n["root_id"], 0) for n in self.kcs]
        mean_gain = (sum(self.kc_syn_from_dan) / float(len(self.kcs))) or 1.0
        # anatomy sets the learning gain: KCs with more PAM01 input learn faster
        self.gain = [s / mean_gain for s in self.kc_syn_from_dan]
        self.w_start = [self.p["BASE_W"] * s for s in self.kc_syn_to_mbon]
        self.w_max = self.p["BASE_W"] * max(self.kc_syn_to_mbon) * self.p["W_MAX_MULT"]
        self.w = list(self.w_start)
        rng = random.Random(seed)
        picks = rng.sample(range(len(self.kcs)), min(2 * self.p["CUE_N"], len(self.kcs)))
        self.patterns = {CUE_A: frozenset(picks[:self.p["CUE_N"]]),
                         CUE_B: frozenset(picks[self.p["CUE_N"]:])}
        self.dan_baseline = 0
        self.dan_baseline = self._run(None, 0.0)["dan_spikes"]
        self.trials = 0

    # ---------- one trial of the spiking circuit ----------
    def _run(self, pattern, food):
        """Run one trial. No plasticity here; returns spike counts."""
        p = self.p
        n = len(self.kcs)
        kc_v = [0.0] * n
        kc_ref = [0] * n
        kc_spk = [0] * n
        mb_v, mb_ref, mb_spk = 0.0, 0, 0
        da_v = [0.0] * len(self.dans)
        da_ref = [0] * len(self.dans)
        da_spk = 0
        g_inh = 0.0
        prev_kc = []
        w = self.w
        for t in range(p["TRIAL_STEPS"]):
            # 1. Kenyon cells: cue current on the pattern for the cue window
            fire = []
            cue_on = pattern is not None and t < p["CUE_END"]
            for i in range(n):
                if kc_ref[i] > 0:
                    kc_ref[i] -= 1
                    kc_v[i] = 0.0
                    continue
                cur = p["KC_CURRENT"] if (cue_on and i in pattern) else 0.0
                kc_v[i] = kc_v[i] * p["DECAY"] + cur
                if kc_v[i] >= 1.0:
                    kc_v[i] = 0.0
                    kc_ref[i] = p["REFRACTORY"]
                    fire.append(i)
                    kc_spk[i] += 1
            # 2. MBON: current from KCs that spiked one step earlier
            if mb_ref > 0:
                mb_ref -= 1
                mb_v = 0.0
            else:
                mb_v = mb_v * p["DECAY"] + sum(w[i] for i in prev_kc)
                if mb_v >= 1.0:
                    mb_v = 0.0
                    mb_ref = p["REFRACTORY"]
                    mb_spk += 1
                    g_inh += 1.0          # MBON spike starts DAN inhibition
            prev_kc = fire
            # 3. Dopamine neurons: tonic drive + food - MBON inhibition
            food_on = food > 0.0 and t >= p["CUE_END"]
            drive = p["DAN_TONIC"] + (p["FOOD_CURRENT"] * food if food_on else 0.0) \
                - p["INH_PER_SPIKE"] * g_inh
            for j in range(len(self.dans)):
                if da_ref[j] > 0:
                    da_ref[j] -= 1
                    da_v[j] = 0.0
                    continue
                da_v[j] = da_v[j] * p["DECAY"] + max(0.0, drive)
                if da_v[j] >= 1.0:
                    da_v[j] = 0.0
                    da_ref[j] = p["REFRACTORY"]
                    da_spk += 1
            g_inh *= p["DECAY"]
        delta = self._delta(da_spk)
        return {"kc_spikes": kc_spk, "mbon_spikes": mb_spk,
                "dan_spikes": da_spk, "delta": delta}

    def _delta(self, da_spk):
        """Teaching signal from DAN spikes: burst +, pause -, around baseline."""
        base = max(1, self.dan_baseline)
        d = (da_spk - base) / float(base)
        if d > 0:
            d = d / self.p["BURST_MULT"]
        return round(_clamp(d, DELTA_MIN, DELTA_MAX), 4)

    def probe(self, cue=CUE_A):
        """MBON spikes to the cue alone. No food, no learning."""
        return self._run(self.patterns[cue], 0.0)["mbon_spikes"]

    def trial(self, cue=CUE_A, food=1.0, learn=True):
        """One cue + food (or no food) trial. Learn: DAN-gated weight change.

        d w_i = ETA * delta * (KC spikes on i) * gain_i, clipped to [0, w_max].
        """
        res = self._run(self.patterns[cue], food)
        res["w_before"] = sum(self.w)
        if learn and res["delta"] != 0.0:
            eta = self.p["ETA"] * res["delta"]
            for i, sp in enumerate(res["kc_spikes"]):
                if sp:
                    self.w[i] = _clamp(self.w[i] + eta * sp * self.gain[i], 0.0, self.w_max)
        res["w_after"] = sum(self.w)
        self.trials += 1
        return res

    def weights(self):
        return [round(x, 6) for x in self.w]


# ---------- v0 memory, kept beside the fly slot for comparison ----------
# The v0 rule is the being's existing number rule (loop.Being.learn):
#     delta = r + gamma * Q - Q ;  Q <- Q + alpha * delta
# with alpha = 0.2 and gamma = 0.8 (Parameters.md sections 4 and 11).
V0_ALPHA = 0.2
V0_GAMMA = 0.8


class V0Memory:
    """v0 memory for the same cue -> food task: a value number, not spikes."""

    def __init__(self, alpha=V0_ALPHA, gamma=V0_GAMMA):
        self.alpha, self.gamma = alpha, gamma
        self.q = 0.0
        self.trials = 0

    def probe(self, cue=CUE_A):
        """Predicted reward for the cue (a number in 0..1)."""
        return round(_clamp(self.q, 0.0, 1.0), 4)

    def trial(self, cue=CUE_A, food=1.0, learn=True):
        delta = food + self.gamma * self.q - self.q
        if learn:
            self.q = _clamp(self.q + self.alpha * delta, 0.0, 1.0)
        self.trials += 1
        return {"delta": round(delta, 4), "q": round(self.q, 4)}


# ---------- the side-by-side check: learn, then forget when reward stops ----------
PAIR_TRIALS = 12
EXTINCT_TRIALS = 15
FORGET_HALF = 0.5


def _half_trial(curve, start, target):
    """First trial number where the curve falls to target or below, or None."""
    for i, v in enumerate(curve, 1):
        if v <= target:
            return i
    return None


def compare_with_v0(seed=0, pair_trials=PAIR_TRIALS, extinction_trials=EXTINCT_TRIALS,
                    folder=DATA_DIR):
    """Run cue -> food, then cue without food, through the fly slot and v0.

    Returns both curves (probe after each trial), the learned level, the level
    after reward stops, and the trial at which each fell to half of its
    learned level. No claim is made that one is "better"; the numbers are
    reported side by side.
    """
    fly = FlyMemory(folder=folder, seed=seed)
    v0 = V0Memory()
    fly_curve, v0_curve = [], []
    fly_delta, v0_delta = [], []

    def probe_both():
        fly_curve.append(fly.probe(CUE_A))
        v0_curve.append(v0.probe(CUE_A))

    probe_both()                              # 0: before any pairing
    for _ in range(pair_trials):              # cue + food
        r = fly.trial(CUE_A, food=1.0)
        fly_delta.append(r["delta"])
        v0_delta.append(v0.trial(CUE_A, food=1.0)["delta"])
        probe_both()
    n_learn = len(fly_curve) - 1              # index of the last paired probe
    for _ in range(extinction_trials):        # cue alone, reward stops
        r = fly.trial(CUE_A, food=0.0)
        fly_delta.append(r["delta"])
        v0_delta.append(v0.trial(CUE_A, food=0.0)["delta"])
        probe_both()

    fly_learned = fly_curve[n_learn]
    v0_learned = v0_curve[n_learn]
    fly_end = fly_curve[-1]
    v0_end = v0_curve[-1]
    fly_forget = _half_trial(fly_curve[n_learn + 1:], n_learn, fly_learned * FORGET_HALF)
    v0_forget = _half_trial(v0_curve[n_learn + 1:], n_learn, v0_learned * FORGET_HALF)
    return {
        "seed": seed, "pair_trials": pair_trials, "extinction_trials": extinction_trials,
        "fly": {
            "neurons": {"KC": len(fly.kcs), "DAN": len(fly.dans), "MBON": len(fly.mbons)},
            "connections": len(fly.conns),
            "dan_baseline": fly.dan_baseline,
            "probe": fly_curve, "delta": fly_delta,
            "before": fly_curve[0], "learned": fly_learned, "after_extinction": fly_end,
            "forget_half_trial": fly_forget,
            "weights_start": round(sum(fly.w_start), 4), "weights_end": round(sum(fly.w), 4),
        },
        "v0": {
            "rule": "Q <- Q + %s * (r + %s * Q - Q)" % (V0_ALPHA, V0_GAMMA),
            "probe": v0_curve, "delta": v0_delta,
            "before": v0_curve[0], "learned": v0_learned, "after_extinction": v0_end,
            "forget_half_trial": v0_forget,
        },
    }
