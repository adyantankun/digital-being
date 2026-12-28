"""Fly choice slot (Step 8, elements 9, 10, 19): one small central-complex-style
spiking choice network.

Motifs are from Hulse et al. 2021 (Drosophila central complex connectome):
  - contextual input reaches the fan-shaped body (here: 2 PFL-like context
    neurons, one active per trial),
  - columnar output neurons compete so that one choice wins (here: 2
    fan-shaped-body-column-like choice neurons, L and R, with mutual
    inhibition).
This is a hand-built model network, not a new FlyWire connectome cut. The
mutual inhibition is folded into one model edge (in the fly it runs through
local inhibitory neurons). The word "choice" here is a spiking winner-take-all
decision, not a claim that the being is conscious.

Task: a tiny fixed context-dependent choice. In context A, choice L gives
reward with probability 0.8 and R with 0.2; in context B it is the reverse.
Chance is 0.5. v0's chooser runs beside it with plain numbers (one value per
context-choice pair, alpha 0.2, no spikes).

All numbers are design choices; see Parameters.md section 16.
"""
import random

# --- circuit constants (design choices) ---
DT_MS = 1.0
TAU_MS = 10.0
DECAY = 0.9048                 # e^(-1/10)
REFRACTORY = 2                 # steps
TRIAL_STEPS = 60
CUE_END = 30                   # context cue in steps 0..29
CTX_CURRENT = 0.20             # context input during the cue window
W_START = 0.75                 # starting context -> choice weight
W_MIN = 0.05
W_MAX = 1.60
CROSS_INH = 0.10               # inhibition on the other column per spike
V_ALPHA = 0.20                 # value (reward prediction) learning rate
V_START = 0.50                 # neutral starting value: reward is 0 or 1
W_ETA = 0.12                   # weight learning rate (reward prediction error)
V_MIN, V_MAX = 0.0, 1.0

# --- the fixed choice task ---
CONTEXTS = ("A", "B")
CHOICES = ("L", "R")
CORRECT = {"A": "L", "B": "R"}          # context index == correct choice index
CONTEXT_INDEX = {"A": 0, "B": 1}
CHOICE_INDEX = {"L": 0, "R": 1}
REWARD_CORRECT = 0.8
REWARD_WRONG = 0.2
CHANCE = 0.5
TRAIN_PAIRS = 40               # 40 pairs = 80 trials (40 per context)
TEST_PER_CONTEXT = 20          # 40 probe trials after training


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _ctx_index(context):
    if context is None:
        return None
    if isinstance(context, str):
        return CONTEXT_INDEX[context]
    return int(context)


def correct_action(context):
    """Index of the rewarded choice for a context: A -> 0 (L), B -> 1 (R)."""
    return CONTEXT_INDEX[context] if isinstance(context, str) else int(context)


class FlyChoice:
    """Spiking central-complex-style chooser: context -> L or R.

    Two context neurons (PFL-like) send spikes through learned weights to two
    choice neurons (FB-column-like). The two choice neurons inhibit each other.
    The first choice neuron to spike wins (ties go to L). Reward updates only
    the chosen context-choice weight, by a reward prediction error.
    """

    def __init__(self, params=None):
        self.p = dict(DECAY=DECAY, REFRACTORY=REFRACTORY, TRIAL_STEPS=TRIAL_STEPS,
                      CUE_END=CUE_END, CTX_CURRENT=CTX_CURRENT, W_START=W_START,
                      W_MIN=W_MIN, W_MAX=W_MAX, CROSS_INH=CROSS_INH,
                      V_ALPHA=V_ALPHA, V_START=V_START, W_ETA=W_ETA)
        if params:
            self.p.update(params)
        w0 = self.p["W_START"]
        v0 = self.p["V_START"]
        self.w = [[w0, w0], [w0, w0]]          # w[context][choice]
        self.v = [[v0, v0], [v0, v0]]          # expected reward, per pair
        self.trials = 0

    # ---------- one trial of the spiking circuit ----------
    def _run(self, context):
        """Run one trial. No plasticity here; returns spikes and the winner.

        Steps: context neuron fires during the cue window. Its spikes drive both
        choice neurons through w[context][choice] (one-step delay). A choice
        spike inhibits the other choice neuron (one-step delay), so the first
        column to spike tends to shut its rival out.
        """
        p = self.p
        ctx = _ctx_index(context)
        ctx_v, ctx_ref, ctx_spk = [0.0, 0.0], [0, 0], [0, 0]
        ch_v, ch_ref, ch_spk = [0.0, 0.0], [0, 0], [0, 0]
        first = [None, None]
        prev_ctx, prev_ch = [0, 0], [0, 0]
        for t in range(p["TRIAL_STEPS"]):
            fire_ctx = [0, 0]
            for j in range(2):
                if ctx_ref[j] > 0:
                    ctx_ref[j] -= 1
                    ctx_v[j] = 0.0
                    continue
                cur = p["CTX_CURRENT"] if (ctx == j and t < p["CUE_END"]) else 0.0
                ctx_v[j] = ctx_v[j] * p["DECAY"] + cur
                if ctx_v[j] >= 1.0:
                    ctx_v[j] = 0.0
                    ctx_ref[j] = p["REFRACTORY"]
                    fire_ctx[j] = 1
                    ctx_spk[j] += 1
            fire_ch = [0, 0]
            for a in range(2):
                if ch_ref[a] > 0:
                    ch_ref[a] -= 1
                    ch_v[a] = 0.0
                    continue
                drive = sum(prev_ctx[j] * self.w[j][a] for j in range(2))
                drive -= p["CROSS_INH"] * prev_ch[1 - a]
                ch_v[a] = ch_v[a] * p["DECAY"] + drive
                if ch_v[a] >= 1.0:
                    ch_v[a] = 0.0
                    ch_ref[a] = p["REFRACTORY"]
                    fire_ch[a] = 1
                    ch_spk[a] += 1
                    if first[a] is None:
                        first[a] = t
            prev_ctx, prev_ch = fire_ctx, fire_ch
        return {"context_spikes": ctx_spk, "choice_spikes": ch_spk,
                "first_spike": first, "action": self._winner(first)}

    @staticmethod
    def _winner(first):
        """First column to spike wins. No spikes or a tie goes to L (index 0)."""
        if first[0] is None and first[1] is None:
            return 0
        if first[0] is None:
            return 1
        if first[1] is None:
            return 0
        return 0 if first[0] <= first[1] else 1

    def probe(self, context):
        """Pick a choice for the context. No reward, no learning."""
        return self._run(context)["action"]

    def trial(self, context, reward, learn=True):
        """One context trial with reward 0..1; learn updates only the chosen pair.

        delta = reward - v[context][chosen]
        v <- clamp(v + V_ALPHA * delta, 0, 1)
        w <- clamp(w + W_ETA * delta, W_MIN, W_MAX) when context and the
             chosen column both spiked (true on every trial here), else w.
        """
        ctx = _ctx_index(context)
        res = self._run(ctx)
        action = res["action"]
        delta = reward - self.v[ctx][action]
        w_before, v_before = self.w[ctx][action], self.v[ctx][action]
        if learn:
            self.v[ctx][action] = _clamp(v_before + self.p["V_ALPHA"] * delta,
                                         V_MIN, V_MAX)
            elig = 1.0 if (res["context_spikes"][ctx] > 0
                           and res["choice_spikes"][action] > 0) else 0.0
            if elig:
                self.w[ctx][action] = _clamp(
                    w_before + self.p["W_ETA"] * delta * elig,
                    self.p["W_MIN"], self.p["W_MAX"])
        self.trials += 1
        return {
            "context": ctx, "action": action, "action_name": CHOICES[action],
            "context_spikes": res["context_spikes"],
            "choice_spikes": res["choice_spikes"],
            "first_spike": res["first_spike"],
            "delta": round(delta, 4),
            "w_before": round(w_before, 6),
            "w_after": round(self.w[ctx][action], 6),
            "v_before": round(v_before, 4),
            "v_after": round(self.v[ctx][action], 4),
        }

    def weights(self):
        return [[round(x, 6) for x in row] for row in self.w]

    def values(self):
        return [[round(x, 4) for x in row] for row in self.v]


# ---------- v0 chooser, kept beside the fly slot for comparison ----------
# Plain number rule: one value per choice, starts at 0.5, updated by reward
# prediction error with alpha 0.2 (the being's Q rule with no next state,
# gamma 0). Pick the higher value; ties go to L.
V0_ALPHA = 0.2
V0_START = 0.5
V0_RULE = "q <- q + 0.2 * (r - q)"


class V0Chooser:
    """v0 choice: one number per context-choice pair, no spikes."""

    def __init__(self, alpha=V0_ALPHA, start=V0_START):
        self.alpha, self.start = alpha, start
        self.q = [[start, start], [start, start]]
        self.trials = 0

    def probe(self, context):
        ctx = _ctx_index(context)
        return 0 if self.q[ctx][0] >= self.q[ctx][1] else 1

    def trial(self, context, reward, learn=True):
        ctx = _ctx_index(context)
        action = self.probe(ctx)
        q_before = self.q[ctx][action]
        delta = reward - q_before
        if learn:
            self.q[ctx][action] = _clamp(q_before + self.alpha * delta,
                                         V_MIN, V_MAX)
        self.trials += 1
        return {"context": ctx, "action": action, "action_name": CHOICES[action],
                "delta": round(delta, 4), "q_before": round(q_before, 4),
                "q_after": round(self.q[ctx][action], 4)}

    def values(self):
        return [[round(x, 4) for x in row] for row in self.q]


# ---------- the tiny fixed task and the side-by-side check ----------
def _probe_accuracy(agent, n_per_context=TEST_PER_CONTEXT):
    """Fraction of probe trials that pick the rewarded choice."""
    per = {}
    ok = 0
    total = 0
    for name in CONTEXTS:
        hits = 0
        for _ in range(n_per_context):
            if agent.probe(name) == correct_action(name):
                hits += 1
        per[name] = round(hits / float(n_per_context), 4)
        ok += hits
        total += n_per_context
    return round(ok / float(total), 4), per


def _reward(u, action, context):
    """Reward for a choice under the shared luck draw u (same for both agents)."""
    p = REWARD_CORRECT if action == correct_action(context) else REWARD_WRONG
    return 1.0 if u < p else 0.0


def _train_and_test(agent, seed, train_pairs=TRAIN_PAIRS,
                    test_per_context=TEST_PER_CONTEXT):
    """Train one agent on the shared schedule; probe before, during, after."""
    rng = random.Random(seed)
    luck = {name: [rng.random() for _ in range(train_pairs)] for name in CONTEXTS}
    before, per_before = _probe_accuracy(agent, test_per_context)
    curve = [{"pairs": 0, "accuracy": before}]
    rewards = []
    for i in range(train_pairs):
        for name in CONTEXTS:
            action = agent.probe(name)
            r = _reward(luck[name][i], action, name)
            agent.trial(name, r)
            rewards.append(r)
        acc, _ = _probe_accuracy(agent, test_per_context)
        curve.append({"pairs": i + 1, "accuracy": acc})
    after, per_after = _probe_accuracy(agent, test_per_context)
    return {
        "before": before, "before_per_context": per_before,
        "accuracy": after, "per_context": per_after,
        "curve": curve,
        "train_trials": 2 * train_pairs,
        "test_trials": 2 * test_per_context,
        "mean_reward": round(sum(rewards) / float(len(rewards)), 4),
    }


def compare_with_v0(seed=0, train_pairs=TRAIN_PAIRS,
                    test_per_context=TEST_PER_CONTEXT):
    """Train the fly choice network and the v0 chooser on the same fixed task.

    Both get the same context order and the same luck draws. Returns accuracy
    before training, the full curve, accuracy on 40 probe trials after
    training, and each agent's learned numbers. No claim is made that one is
    "better": the numbers are reported side by side.
    """
    fly = FlyChoice()
    v0 = V0Chooser()
    fly_res = _train_and_test(fly, seed, train_pairs, test_per_context)
    v0_res = _train_and_test(v0, seed, train_pairs, test_per_context)
    return {
        "seed": seed, "chance": CHANCE,
        "contexts": list(CONTEXTS), "choices": list(CHOICES),
        "correct": dict(CORRECT),
        "reward_prob": {"correct": REWARD_CORRECT, "wrong": REWARD_WRONG},
        "train_trials": 2 * train_pairs, "test_trials": 2 * test_per_context,
        "fly": {
            "neurons": {"context": 2, "choice": 2},
            "w_start": [[round(fly.p["W_START"], 6)] * 2] * 2,
            "w": fly.weights(), "v": fly.values(),
            **fly_res,
        },
        "v0": {
            "rule": V0_RULE, "alpha": V0_ALPHA, "q_start": 0.5,
            "q": v0.values(),
            **v0_res,
        },
    }
