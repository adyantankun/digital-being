"""Mind: goal generator and selector (elements 9, 10). Numbers from the v0.1 delta.

Step 2: curiosity follows learning progress (Parameters.md section 10).
Step 3: mood moves the score; label and reappraise are regulation goals
(Parameters.md section 11).
Step 5: ask only when unsure and no habit or rule covers the task
(Parameters.md section 13).
"""
from . import memory, mind, social
from .drives import clamp, need, push

TRAITS_BY_ACTION = {"explore": "curiosity", "solve": "creativity",
                    "rest": "caution", "ask": "sociability"}
ASK_GAP = 10
PUSH_BONUS = 0.25
PREDICTED_SCALE = 2.0
CLOSE_CALL = 0.05
CORTISOL_HIGH = 0.6
LOW_EXPLORE = 0.5
REST_CAUTION = 0.2
PROGRESS_WINDOW = 3      # last 3 tries
PROGRESS_MEMORY = 12     # keep last 12 tries (window + up to 9 earlier)
PROGRESS_PRIOR = 0.5
# --- Step 3: mood and regulation ---
MOOD_WEIGHT = 0.2        # mood +0.5 -> explore/ask score x1.1
REST_MOOD = 0.2          # negative mood adds a rest bonus
LABEL_AROUSAL_AT = 0.25  # label is offered when arousal is above this
LABEL_VALENCE_AT = -0.15 # or when valence is below this
LABEL_BONUS = 0.6
REAPPRAISE_VALENCE_AT = -0.05
REAPPRAISE_BONUS = 0.6
# --- Phase 1: one effect table for predictions and actions; learned values ---
LEARNED_WEIGHT = 1.5     # goal score += 1.5 * learned value q[action:task]
TASK_CURIOSITY = 0.5     # solve target also sees task curiosity
TASK_OPTIMISM = 0.25     # untried tasks keep some pull, so a moved payoff is found
TASK_EXPLORE = 0.35      # share of solve choices that try another seen task
TASK_PAY_GAIN = 0.80     # pay above 1.0 adds this much to the solve's learned reward
EFFECTS = {
    "explore": {"curiosity": 0.20, "competence": 0.02, "order": -0.02},
    "solve": {"competence": 0.15, "order": 0.08},      # +0.10 - 0.02 cost
    "rest": {"stress": -0.10, "order": -0.02},
    "ask": {"order": -0.02},                           # the reply is not an effect
    "label": {"stress": -0.02, "order": -0.02},
    "reappraise": {"stress": -0.02, "order": -0.02},
    "sleep": {"order": 0.0},
}
FAILURE_EFFECTS = {"solve": {"competence": -0.02, "stress": 0.05, "order": -0.02}}


def q_key(action, task=None):
    """Learned-value key for any action. Task actions keep the old key form."""
    return "%s:%s" % (action, task) if task else action


def task_pay_reward(pay):
    """Extra learned reward for a task that pays more than the base 1.0."""
    return TASK_PAY_GAIN * (float(pay) - 1.0)


def effects_for(action, scale=1.0):
    """Copy of the one effect table entry for an action, scaled by task pay."""
    return {k: v * scale for k, v in EFFECTS.get(action, {}).items()}


def information_gap(seen):
    """1 for a brand-new task, small for a well-known one."""
    seen = max(0, int(seen))
    return 1.0 - seen / float(seen + 3)


def learning_progress(stats):
    """Change in success rate on a task: last 3 tries minus earlier tries (-1..1).

    With no earlier tries the base is the 0.5 prior, so the first 3 wins count
    as +0.5. Random noise (rate stays 0.5) gives about 0.
    """
    recent = list(stats.get("recent", []))
    if not recent:
        return 0.0
    last = recent[-PROGRESS_WINDOW:]
    before = recent[:-PROGRESS_WINDOW]
    base = (sum(before) / float(len(before))) if before else PROGRESS_PRIOR
    return round(clamp(sum(last) / float(len(last)) - base, -1.0, 1.0), 4)


def curiosity_score(state, tid):
    """Curiosity for a task: an information gap plus learning progress (0..1)."""
    gap = information_gap(state.get("seen", {}).get(tid, 0))
    progress = learning_progress(state.get("stats", {}).get(tid, {}))
    return round(clamp(0.5 * gap + 0.5 * clamp(0.5 + 0.5 * progress)), 4)


def regulate_candidate(state):
    """One regulation goal: reappraise a bad memory, or label a high-arousal state."""
    val = state["affect"]["valence"]
    aro = state["affect"]["arousal"]
    ep = memory.last_negative(state)
    if ep is not None and val < REAPPRAISE_VALENCE_AT:
        return {"id": "reappraise", "action": "reappraise", "task": None,
                "drive": "stress", "trait": "creativity", "feasibility": 1.0,
                "effects": effects_for("reappraise"), "gap": 0.0, "curiosity": 0.0}
    ok = val < LABEL_VALENCE_AT or aro > LABEL_AROUSAL_AT
    return {"id": "label", "action": "label", "task": None,
            "drive": "stress", "trait": "caution", "feasibility": 1.0 if ok else 0.0,
            "effects": effects_for("label"), "gap": 0.0, "curiosity": 0.0}


def predicted_reward(state, effects):
    """Weighted drive-error reduction for a candidate goal (0..1)."""
    total = 0.0
    for d, dx in effects.items():
        nd = state["drives"][d]
        n = max(0.0, need(state["drives"], d))
        red = dx if nd["kind"] == "good" else -dx
        if red > 0:
            total += n * min(red, n)
    return clamp(total * PREDICTED_SCALE)


def task_value(state, action, tid):
    """Learned value plus task curiosity and a small optimism bonus for low tries."""
    q = state.get("q", {}).get(q_key(action, tid), 0.0)
    tries = int(state.get("stats", {}).get(tid, {}).get("tries", 0))
    return (LEARNED_WEIGHT * q + TASK_CURIOSITY * curiosity_score(state, tid)
            + TASK_OPTIMISM / (1.0 + tries))


def generate(state, world, rng=None):
    d = state["drives"]
    ids = world.task_ids()
    cur = {t: curiosity_score(state, t) for t in ids}
    out = []
    target = None
    if ids:
        target = min(ids, key=lambda t: (-cur[t], state["seen"].get(t, 0), t))
    out.append({
        "id": "explore " + (target or "?"), "action": "explore", "task": target,
        "drive": "curiosity", "trait": "curiosity",
        "feasibility": (1.0 if target else 0.0) * (
            LOW_EXPLORE if state["channels"].get("cortisol", 0.5) > CORTISOL_HIGH else 1.0),
        "effects": effects_for("explore"),
        "gap": information_gap(state["seen"].get(target or "", 0)),
        "curiosity": cur.get(target, 0.0),
    })
    seen = world.seen(state)
    best = None
    if seen:
        best = min(seen, key=lambda t: (-task_value(state, "solve", t),
                                        state["stats"].get(t, {}).get("tries", 0), t))
        if rng is not None and len(seen) > 1 and rng.random() < TASK_EXPLORE:
            best = rng.choice(seen)
    out.append({
        "id": "solve " + (best or "?"), "action": "solve", "task": best,
        "drive": "competence", "trait": "creativity",
        "feasibility": 0.9 if best else 0.0,
        "effects": effects_for("solve"),
        "gap": information_gap(state["seen"].get(best or "", 0)),
        "curiosity": cur.get(best, 0.0),
    })
    out.append({
        "id": "rest", "action": "rest", "task": None,
        "drive": "stress", "trait": "caution", "feasibility": 1.0,
        "effects": effects_for("rest"), "gap": 0.0, "curiosity": 0.0,
    })
    ask_ok = state["cycle"] - state.get("last_ask", -ASK_GAP) >= ASK_GAP
    about = social.ask_target(state, ids) if ask_ok else None
    ask_ok = ask_ok and about is not None
    out.append({
        "id": "ask", "action": "ask", "task": None, "about": about,
        "drive": "social", "trait": "sociability",
        "feasibility": 0.8 if ask_ok else 0.0,
        "effects": effects_for("ask"), "gap": 0.0, "curiosity": 0.0,
    })
    out.append(regulate_candidate(state))
    for c in out:
        c["pushed"] = push(state, c["drive"])
        c["predicted_reward"] = predicted_reward(state, c["effects"])
    return out[:5]


def score(state, c):
    if c["feasibility"] <= 0:
        return 0.0
    push_w = clamp(need(state["drives"], c["drive"]))
    trait = state["traits"][c["trait"]]
    s = push_w * (0.5 + trait) + 0.5 * c["predicted_reward"]
    q = state.get("q", {}).get(q_key(c["action"], c.get("task")), 0.0)
    s += LEARNED_WEIGHT * q
    if c.get("pushed"):
        s += PUSH_BONUS
    mood = state.get("affect", {}).get("mood", 0.0)
    aro = state.get("affect", {}).get("arousal", 0.0)
    val = state.get("affect", {}).get("valence", 0.0)
    if c["action"] == "explore":
        s *= 0.5 + c.get("curiosity", 0.5)
    if c["action"] == "ask":
        s *= 0.5 + state["channels"].get("oxytocin", 0.5)
    if c["action"] in ("explore", "ask"):
        s *= 1.0 + MOOD_WEIGHT * mood            # a good mood opens the world
    if c["action"] == "rest":
        cortisol = state["channels"].get("cortisol", 0.5)
        s += REST_CAUTION * max(0.0, cortisol - CORTISOL_HIGH) * trait
        s += REST_MOOD * max(0.0, -mood) * trait  # a low mood favors rest
    if c["action"] == "label":
        s += LABEL_BONUS * max(0.0, aro - LABEL_AROUSAL_AT)
    if c["action"] == "reappraise":
        s += REAPPRAISE_BONUS * max(0.0, -val)
    return c["feasibility"] * s


def select(state, cands):
    """Pick the best feasible goal. A tie at zero falls back to rest.

    Under surprise (attention narrowed), only the top goal stays in the list.
    """
    feasible = [c for c in cands if c["feasibility"] > 0]
    if not feasible:
        feasible = [c for c in cands if c["action"] == "rest"] or list(cands)
    scored = [(score(state, c), c) for c in feasible]
    scored.sort(key=lambda p: (-p[0], 0 if p[1]["action"] == "rest" else 1, p[1]["id"]))
    limit = mind.attention_limit(state)
    if len(scored) > limit:
        scored = scored[:limit]
    top_score, top = scored[0]
    close = len(scored) > 1 and top_score > 0 and (top_score - scored[1][0]) <= CLOSE_CALL
    return top, scored, close
