"""The learning mind: senses, predictions, groups, words and trust.

Inborn senses (only these): value, sting, changed, other, surprise.
There are no emotion names and no rule that says "avoid". He learns what
an outcome is and picks the action with the highest expected value.
Words come only from the owner; he says only words he has learned.
"""
import math
import random

from .world import COLOURS, SHAPES

ACTIONS = ("touch", "push", "leave")
ACTED = ("touch", "push")
SENSE_KEYS = ("value", "sting", "changed", "other")
LEAVE_OUTCOME = {"value": 0.0, "sting": 0.0, "changed": 1.0, "other": 0.0}

GROUP_RADIUS = 0.9
SURPRISE_WEIGHT = 0.3
EXPLORE_RANGE = (0.03, 0.15)
LEARN_RANGE = (0.05, 0.20)
TRUST_PRIOR = 1.0
HISTORY_KEEP = 300


class Mind:
    def __init__(self, explore, learn, sting_sense=True, seed=0):
        self.explore = float(explore)
        self.learn = float(learn)
        self.sting_sense = bool(sting_sense)
        self.rng = random.Random(seed)
        self.dim = len(COLOURS) + len(SHAPES) + len(COLOURS) * len(SHAPES)
        self.weights = {a: [[0.0] * len(SENSE_KEYS) for _ in range(self.dim)]
                        for a in ACTED}
        self.groups = []
        self.warnings_true = 0
        self.warnings_seen = 0
        self.history = []

    # ---------- predictions from features ----------
    def features(self, obj):
        ci = COLOURS.index(obj["colour"])
        si = SHAPES.index(obj["shape"])
        x = [0.0] * self.dim
        x[ci] = 1.0                                    # the colour
        x[len(COLOURS) + si] = 1.0                     # the shape
        x[len(COLOURS) + len(SHAPES) +
          ci * len(SHAPES) + si] = 1.0                 # this colour with this shape
        return x

    def predict(self, obj, action):
        if action == "leave":
            return dict(LEAVE_OUTCOME)
        x = self.features(obj)
        w = self.weights[action]
        out = {}
        for ch_i, ch in enumerate(SENSE_KEYS):
            out[ch] = sum(xi * w[i][ch_i] for i, xi in enumerate(x))
        return out

    def update(self, obj, action, outcome):
        if action not in ACTED:
            return
        x = self.features(obj)
        pred = self.predict(obj, action)
        w = self.weights[action]
        lr = self.learn
        for i, xi in enumerate(x):
            if xi == 0.0:
                continue
            for ch_i, ch in enumerate(SENSE_KEYS):
                w[i][ch_i] += lr * (outcome[ch] - pred[ch]) * xi

    # ---------- senses and groups ----------
    def sense_vector(self, outcome, surprise):
        if self.sting_sense:
            return [outcome["value"], outcome["sting"], outcome["changed"],
                    outcome["other"], SURPRISE_WEIGHT * surprise]
        return [outcome["value"], outcome["changed"], outcome["other"],
                SURPRISE_WEIGHT * surprise]

    def nearest(self, senses):
        best, best_d = None, None
        for i, g in enumerate(self.groups):
            d = math.dist(senses, g["centre"])
            if best_d is None or d < best_d:
                best, best_d = i, d
        if best is not None and best_d < GROUP_RADIUS:
            return best
        return None

    def group_into(self, senses, moment):
        i = self.nearest(senses)
        if i is None:
            self.groups.append({"centre": list(senses), "count": 1,
                                "words": {}, "first": moment, "last": moment})
            return len(self.groups) - 1
        g = self.groups[i]
        n = g["count"]
        g["centre"] = [c + (v - c) / (n + 1)
                       for c, v in zip(g["centre"], senses)]
        g["count"] = n + 1
        g["last"] = moment
        return i

    # ---------- words ----------
    def hear(self, gi, word):
        words = self.groups[gi]["words"]
        for other in words:
            if other != word:
                words[other] *= 0.5      # a different name weakens the old one
        words[word] = min(3, words.get(word, 0) + 1)

    def say(self, gi):
        words = self.groups[gi]["words"]
        if not words:
            return None
        return max(words.items(), key=lambda kv: kv[1])[0]

    def word_meaning(self, word):
        """(times heard, expected value) of a word, from his groups."""
        total, weighted = 0, 0.0
        for g in self.groups:
            c = g["words"].get(word, 0)
            if c:
                total += c
                weighted += c * g["centre"][0]
        if not total:
            return 0, None
        return total, weighted / total

    # ---------- trust in the owner's warnings ----------
    def trust(self):
        return ((self.warnings_true + TRUST_PRIOR) /
                (self.warnings_seen + 2.0 * TRUST_PRIOR))

    # ---------- choosing ----------
    def choose(self, obj, word=None, suggest=None):
        own = {a: self.predict(obj, a) for a in ACTIONS}
        expected = {a: own[a]["value"] for a in ACTIONS}
        warning = None
        if word is not None:
            heard, meaning = self.word_meaning(word)
            if heard:
                t = self.trust()
                for a in ACTED:
                    expected[a] = (1.0 - t) * own[a]["value"] + t * meaning
                warning = {"word": word, "value": meaning, "heard": heard,
                           "trust": t}
        refused = False
        if suggest == "touch":
            if expected["touch"] >= expected["leave"]:
                action, how = "touch", "suggestion"
            else:
                action, how, refused = "leave", "refused", True
        elif self.rng.random() < self.explore:
            action, how = self.rng.choice(ACTIONS), "explore"
        else:
            top = max(expected.values())
            best = [a for a in ACTIONS if expected[a] == top]
            action = self.rng.choice(best) if len(best) > 1 else best[0]
            how = "choose"
        expected_out = {}
        for a in ACTIONS:
            e = dict(own[a])
            e["value"] = expected[a]
            expected_out[a] = e
        return {"action": action, "own": own, "expected": expected_out,
                "warning": warning, "refused": refused, "suggested": suggest,
                "how": how}

    # ---------- memory of past moments (for choices.log) ----------
    def remember(self, moment, obj, action, outcome):
        self.history.append({
            "moment": moment, "colour": obj["colour"], "shape": obj["shape"],
            "action": action,
            "outcome": {k: outcome[k] for k in SENSE_KEYS},
        })
        if len(self.history) > HISTORY_KEEP:
            del self.history[:-HISTORY_KEEP]

    def past_for(self, obj, action, n=5):
        out = []
        for h in reversed(self.history):
            if h["action"] != action:
                continue
            if h["colour"] == obj["colour"] or h["shape"] == obj["shape"]:
                out.append(h)
                if len(out) >= n:
                    break
        return list(reversed(out))

    # ---------- save / load ----------
    def to_dict(self):
        return {
            "explore": self.explore, "learn": self.learn,
            "sting_sense": self.sting_sense,
            "weights": {a: [list(row) for row in w]
                        for a, w in self.weights.items()},
            "groups": [{"centre": list(g["centre"]), "count": g["count"],
                        "words": dict(g["words"]), "first": g.get("first"),
                        "last": g.get("last")} for g in self.groups],
            "warnings_true": self.warnings_true,
            "warnings_seen": self.warnings_seen,
            "history": [dict(h) for h in self.history],
        }

    @classmethod
    def from_dict(cls, data, seed=0):
        mind = cls(data["explore"], data["learn"],
                   sting_sense=data.get("sting_sense", True), seed=seed)
        mind.weights = {a: [list(row) for row in w]
                        for a, w in data["weights"].items()}
        mind.groups = [{"centre": list(g["centre"]), "count": g["count"],
                        "words": dict(g["words"]), "first": g.get("first"),
                        "last": g.get("last")} for g in data["groups"]]
        mind.warnings_true = data.get("warnings_true", 0)
        mind.warnings_seen = data.get("warnings_seen", 0)
        mind.history = [dict(h) for h in data.get("history", [])]
        return mind
