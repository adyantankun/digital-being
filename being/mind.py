"""Mind: attention, habits, strategies (elements 4, 10, 15, 19).

Step 2 numbers are in Parameters.md section 10. All numbers are design choices.
"""

from .drives import clamp

# --- attention (element 4) ---
ATTENTION_LIMIT = 7
NARROW_AT = 0.3
FOCUS_NARROW = 1

# --- habits (element 15) ---
HABIT_FIRE_AT = 0.6
HABIT_GAIN = 0.2
HABIT_LOSS = 0.1
HABIT_COST = 0.10
HABIT_OVERLAP = 0.6
HABIT_LEARNED_MARGIN = 0.05
STRESS_HIGH = 0.5
HABIT_ACTIONS = ("explore", "solve", "rest")

# --- overlapping waves / strategies (element 19) ---
STRATEGY_START = 0.5
STRATEGY_GAIN = 0.1
STRATEGY_LOSS = 0.1
STRATEGIES = ("compute", "recall", "guess")


def attention_limit(state):
    """7 focus items. A surprise (norepinephrine-like > 0.3) narrows to one."""
    if state.get("channels", {}).get("norepinephrine", 0.0) > NARROW_AT:
        return FOCUS_NARROW
    return ATTENTION_LIMIT


# ---------- habits: context -> action (element 15) ----------

def situation_tags(state, task):
    """The context now: the task at hand and the stress level."""
    tags = []
    if task:
        tags.append("task:" + task)
    stress = state["drives"]["stress"]["x"]
    tags.append("stress:high" if stress > STRESS_HIGH else "stress:low")
    return tags


def overlap(a, b):
    """Shared tags divided by all tags in either set (0..1)."""
    a, b = set(a), set(b)
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def habit_key(tags, action):
    return "|".join(sorted(tags)) + "=>" + action


def learn_habit(state, action, task, success):
    """+0.2 on success, -0.1 on failure, kept in 0..1. A failure keeps the link."""
    tags = situation_tags(state, task)
    key = habit_key(tags, action)
    table = state.setdefault("procedural", {})
    h = table.get(key)
    if h is None:
        h = {"tags": tags, "action": action, "task": task, "strength": 0.0,
             "hits": 0, "misses": 0, "fired": 0, "overridden": 0}
        table[key] = h
    if success:
        h["strength"] = round(clamp(h["strength"] + HABIT_GAIN), 4)
        h["hits"] = h.get("hits", 0) + 1
    else:
        h["strength"] = round(clamp(h["strength"] - HABIT_LOSS), 4)
        h["misses"] = h.get("misses", 0) + 1
    return h


def best_habit(state, task=None):
    """Strongest habit (>= 0.6) whose context matches the task at hand."""
    tags = situation_tags(state, task)
    cands = []
    for key, h in state.get("procedural", {}).items():
        if h.get("strength", 0.0) < HABIT_FIRE_AT:
            continue
        ov = overlap(tags, h.get("tags", []))
        if ov >= HABIT_OVERLAP:
            cands.append((-h["strength"], -ov, key, h))
    if not cands:
        return None
    cands.sort(key=lambda p: p[:3])
    return cands[0][3]


def safety_ok(habit, limits):
    """The fence overrides any habit that is not allowed in this context."""
    if habit.get("action") not in limits.get("allowed_actions", []):
        return False
    blocked = set(limits.get("blocked_habits", []))
    tags = habit.get("tags", [])
    if habit_key(tags, habit.get("action", "")) in blocked:
        return False
    if habit.get("action") in blocked:
        return False
    if any(t in blocked for t in tags):
        return False
    return True


def learned_value(state, action, task=None):
    """Learned value for one action/task, same key form as goals.q_key."""
    key = "%s:%s" % (action, task) if task else action
    return state.get("q", {}).get(key, 0.0)


def decide(state, habit, chosen, limits):
    """Return (status, habit_or_None).

    status is one of:
      fired             - the habit runs instead of the goal list
      overridden_goal   - a pushed need or a clearly better learned goal holds it back
      overridden_safety - the fence stops it (no willpower cost)
    When the goal is held, use the chosen goal. Otherwise use the habit.
    """
    if not safety_ok(habit, limits):
        return "overridden_safety", None
    if (chosen and chosen.get("action") == habit.get("action")
            and chosen.get("task") == habit.get("task")):
        return "fired", habit
    wp = state.get("willpower", 1.0)
    if chosen and chosen.get("feasibility", 0.0) > 0:
        gain = (learned_value(state, chosen.get("action"), chosen.get("task"))
                - learned_value(state, habit.get("action"), habit.get("task")))
        if gain >= HABIT_LEARNED_MARGIN:
            return "overridden_goal", None      # a better learned goal wins for free
    if chosen and chosen.get("pushed") and wp >= HABIT_COST:
        state["willpower"] = round(max(0.0, wp - HABIT_COST), 4)
        return "overridden_goal", None
    return "fired", habit


# ---------- overlapping waves: strategies (element 19) ----------

def strategy_table(state, task):
    """Keep 3 strategies alive for a task, each with a success score 0..1."""
    table = state.setdefault("strategies", {})
    row = table.setdefault(task, {})
    for name in STRATEGIES:
        row.setdefault(name, STRATEGY_START)
    return row


def pick_strategy(state, task):
    """Highest score wins. Ties follow the fixed order compute, recall, guess."""
    row = strategy_table(state, task)
    return max(STRATEGIES, key=lambda n: (row.get(n, 0.0), -STRATEGIES.index(n)))


def record_strategy(state, task, name, success):
    """+0.1 on success, -0.1 on failure. The other strategies stay in the table."""
    row = strategy_table(state, task)
    d = STRATEGY_GAIN if success else -STRATEGY_LOSS
    row[name] = round(clamp(row.get(name, STRATEGY_START) + d), 4)
    return row[name]
