"""Heart: appraisal, core affect, mood, channels, unlock effects (elements 8, 17, 19).

Step 1 kept the six checks and two linear formulas.
Step 3 (Parameters.md section 11) makes the appraisal fuller (causality, control,
norm fit), adds the burst fade, the serotonin-like patience channel, and makes
unlocks add a small valence bonus on their own event kind.
Phase 2 lets the meaning of a user message (from -1 to +1) move the same burst
and mood, with a small arousal boost for strong words.
"""
from .drives import clamp, unmet_need
from .memory import UNLOCKS

DEFAULTS = {"newness": 0.0, "goal_fit": 0.0, "certainty": 0.5,
            "causality": 0.0, "control": 0.5, "norm_fit": 1.0}
CHECKS = tuple(DEFAULTS)
HABITUATION = 0.7
NEWNESS_FLOOR = 0.05
MOOD_RATE = 0.05
SENSITIVITY_START = 0.5      # stress_sensitivity 0.5 gives stress weight 1.0
CHANNEL_BASE = 0.5
FADE = 0.7                   # emotion burst fade per cycle (~5 cycles)
LABEL_VALENCE = 0.9          # labeling a bad state softens it by 10%
LABEL_AROUSAL = 0.9          # labeling cuts arousal by 10%
SEROTONIN_KEEP = 3           # same goal kept for 3 cycles: patience rises
SEROTONIN_GAIN = 0.02
SEROTONIN_DECAY = 0.95
GAMMA_BASE = 0.8             # discount factor for a later reward
GAMMA_GAIN = 0.1             # +0.05 at most (at serotonin-like 1.0)
NEED_CHANGE_GAIN = 2.0       # valence gain from need relief
UNMET_WEIGHT = 0.8           # valence drop from current unmet need
MESSAGE_GAIN = 0.8           # valence from the meaning of user words (-1..1)
MESSAGE_AROUSAL = 0.25       # strong words (either kind or cruel) wake him up


def effective_newness(newness, seen):
    if newness <= 0:
        return 0.0
    return max(NEWNESS_FLOOR, newness * (HABITUATION ** int(seen)))


def temperament_gain(traits, kind):
    return 0.8 + 0.4 * traits.get(kind, 0.5)


def stress_weight(state):
    """1.0 at the starting sensitivity 0.5. A lower value makes stress bite less."""
    sens = state.get("affect_params", {}).get("stress_sensitivity", SENSITIVITY_START)
    return 0.5 + sens


def unlock_bonus(state, kind, fit):
    """Each unlocked affect rule adds its bonus to its own event kind."""
    total = 0.0
    unlocks = state.get("unlocks", {})
    for name, rule in UNLOCKS.items():
        if unlocks.get(name) and rule["kind"] == kind and fit * rule["sign"] > 0:
            total += rule["bonus"]
    return total


# ---------- channels with jobs (element 8, 19) ----------

def gamma(state):
    """Discount on a later reward. Rises with the serotonin-like channel."""
    s = state.get("channels", {}).get("serotonin", CHANNEL_BASE)
    return GAMMA_BASE + GAMMA_GAIN * max(0.0, s - CHANNEL_BASE)


def note_goal_kept(state, goal_id):
    """Count how many cycles the same goal is kept. Patience rises at 3."""
    w = state.setdefault("work", {})
    if goal_id is not None and goal_id == w.get("last_goal"):
        w["goal_cycles"] = w.get("goal_cycles", 0) + 1
    else:
        w["goal_cycles"] = 1
    w["last_goal"] = goal_id
    if w["goal_cycles"] >= SEROTONIN_KEEP:
        ch = state["channels"]
        ch["serotonin"] = round(clamp(ch.get("serotonin", CHANNEL_BASE) + SEROTONIN_GAIN), 4)
    return w["goal_cycles"]


def update_channels(state):
    """Cortisol-like follows unmet drives + uncertainty. Oxytocin-like fades home.

    Serotonin-like fades toward its 0.5 baseline; it rises in note_goal_kept.
    """
    ch = state["channels"]
    d = state["drives"]
    goods = [k for k in d if d[k]["kind"] == "good"]
    mean_need = sum(max(0.0, d[k]["set"] - d[k]["x"]) for k in goods) / float(len(goods))
    uncertainty = 1.0 - state.get("last_certainty", 0.5)
    target = clamp(mean_need + 0.3 * uncertainty)
    c = ch.get("cortisol", CHANNEL_BASE)
    o = ch.get("oxytocin", CHANNEL_BASE)
    s = ch.get("serotonin", CHANNEL_BASE)
    ch["cortisol"] = round(clamp(0.9 * c + 0.1 * target), 4)
    ch["oxytocin"] = round(clamp(0.8 * o + 0.2 * CHANNEL_BASE), 4)
    ch["serotonin"] = round(clamp(SEROTONIN_DECAY * s + (1.0 - SEROTONIN_DECAY) * CHANNEL_BASE), 4)
    return ch


def fade(state):
    """The emotion burst fades by 0.7 each cycle. Mood is not touched."""
    aff = state["affect"]
    aff["valence"] = round(aff["valence"] * FADE, 4)
    aff["arousal"] = round(aff["arousal"] * FADE, 4)
    return aff


def appraise(state, event, regulation=None, need_change=None, unmet=None,
             message=0.0):
    """Six checks -> valence and arousal (the fast burst) and a slow mood.

    regulation='label' applies the affect-labeling prediction to the burst:
    a negative valence moves 10% toward zero, arousal drops 10%.
    Unmet need now and the change in need from the action enter valence, so a
    starved being can have negative mood and recover when its needs are met.
    message is the meaning of the user's words (-1 cruel .. +1 kind); it moves
    valence and mood directly, so kind and cruel words feel different.
    """
    e = dict(DEFAULTS)
    e.update(event)
    stress = state["drives"]["stress"]["x"] * stress_weight(state)
    n = effective_newness(e["newness"], e.get("seen", 0))
    fit = e["goal_fit"]
    gain = temperament_gain(state["traits"], e.get("kind", "caution"))
    base = (0.5 * fit + 0.3 * e["certainty"] - 0.3 * n * stress
            + 0.2 * e["causality"] * fit          # my own doing weighs more
            + 0.1 * e["control"] * fit            # I could change it
            + 0.1 * (e["norm_fit"] - 1.0))        # breaking a value lowers it
    bonus = unlock_bonus(state, e.get("kind"), fit)
    change = 0.0 if need_change is None else float(need_change)
    missing = unmet_need(state["drives"]) if unmet is None else float(unmet)
    msg = clamp(float(message), -1.0, 1.0)
    valence = clamp((base + bonus) * gain + NEED_CHANGE_GAIN * change
                    - UNMET_WEIGHT * missing + MESSAGE_GAIN * msg, -1.0, 1.0)
    arousal = clamp((0.6 * abs(n) + 0.4 * abs(fit) + 0.5 * stress
                     + 0.2 * abs(e["causality"])
                     + 0.2 * abs(e["control"] - 0.5)) * gain
                    + MESSAGE_AROUSAL * abs(msg), 0.0, 1.0)
    if regulation == "label":
        if valence < 0:
            valence = valence * LABEL_VALENCE
        arousal = arousal * LABEL_AROUSAL
    state["last_certainty"] = e["certainty"]
    aff = state["affect"]
    aff["valence"] = round(valence, 4)
    aff["arousal"] = round(arousal, 4)
    aff["mood"] = round(0.95 * aff["mood"] + MOOD_RATE * valence, 4)
    return {
        "checks": {k: e[k] for k in CHECKS},
        "newness": round(n, 4),
        "valence": aff["valence"],
        "arousal": aff["arousal"],
        "mood": aff["mood"],
        "gain": round(gain, 4),
        "need_change": round(change, 4),
        "unmet": round(missing, 4),
        "message": round(msg, 4),
    }
