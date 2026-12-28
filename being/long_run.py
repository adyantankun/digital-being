"""Step 9: a long run, and one side-by-side check with habits off and on.

The habit mechanism has one switch in the limits file (``limits.json``):
``habits.enabled``. With it off, the being chooses every action from its goal
list and never lets a habit fire. With it on (the default), habits fire as
they did in Step 2. Nothing else changes: same code, same seed, same cycles.

Run homes are temporary folders; only the summary is kept.
"""
import json
import os
import shutil
import tempfile
import time

from . import mind
from .loop import Being

DEFAULT_CYCLES = 5000
DEFAULT_ABLATION_CYCLES = 2000
DEFAULT_SEED = 7
COUNTED_ACTIONS = ("explore", "solve", "rest", "ask", "label", "reappraise", "sleep")
HABIT_LOG_KEYS = ("fired", "overridden_goal", "overridden_safety")


def set_habits(home, enabled):
    """Turn the habit switch on or off in one home's ``limits.json``.

    Only that switch is written; every other limit stays as it is.
    """
    path = os.path.join(home, "limits.json")
    with open(path, "r", encoding="utf-8") as f:
        limits = json.load(f)
    limits.setdefault("habits", {})["enabled"] = bool(enabled)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(limits, f, indent=1)


def _log_lines(home):
    path = os.path.join(home, "consciousness.log")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def summarize(home):
    """Read a finished run from disk and return its numbers."""
    with open(os.path.join(home, "self.json"), "r", encoding="utf-8") as f:
        st = json.load(f)
    actions = {name: 0 for name in COUNTED_ACTIONS}
    other = 0
    habit_log = {name: 0 for name in HABIT_LOG_KEYS}
    lines = _log_lines(home)
    for line in lines:
        a = line.get("action")
        if a in actions:
            actions[a] += 1
        else:
            other += 1
        h = line.get("habit")
        if h in habit_log:
            habit_log[h] += 1
    habits = st.get("procedural", {})
    stats = st.get("stats", {})
    return {
        "cycle": st["cycle"],
        "sleeps": st["sleeps"],
        "memories": len(st["episodic"]),
        "rules": len(st["semantic"]),
        "self_changes": len(st.get("self_mod_log", [])),
        "unlocked": sorted(k for k, v in st.get("unlocks", {}).items() if v),
        "actions": actions,
        "other_actions": other,
        "habits_stored": len(habits),
        "habits_fired": sum(h.get("fired", 0) for h in habits.values()),
        "habits_overridden": sum(h.get("overridden", 0) for h in habits.values()),
        "habit_log": habit_log,
        "solve_attempts": sum(int(v.get("tries", 0)) for v in stats.values()),
        "solve_successes": sum(int(v.get("success", 0)) for v in stats.values()),
        "mood": round(float(st["affect"].get("mood", 0.0)), 4),
        "state_bytes": os.path.getsize(os.path.join(home, "self.json")),
        "log_lines": len(lines),
        "log_bytes": os.path.getsize(os.path.join(home, "consciousness.log")),
    }


def _run_in(home, cycles, seed):
    """Run one being from an empty home. Returns (summary, seconds)."""
    t0 = time.time()
    b = Being(home, seed=seed)
    for _ in range(cycles):
        if b.tick() == "stopped":
            break
    seconds = time.time() - t0
    summary = summarize(home)
    summary["seconds"] = round(seconds, 2)
    summary["cycles_per_second"] = (round(summary["cycle"] / seconds, 1)
                                    if seconds > 0 else 0.0)
    return summary


def run_long(cycles=DEFAULT_CYCLES, seed=DEFAULT_SEED, home=None):
    """Run one fresh being for ``cycles`` cycles and return its numbers.

    If ``home`` is given, the run's files stay there; otherwise the run uses a
    temporary folder that is removed at the end.
    """
    own = home is None
    home = home or tempfile.mkdtemp(prefix="being_long_")
    try:
        s = _run_in(home, cycles, seed)
        s["cycles_asked"] = cycles
        s["seed"] = seed
        return s
    finally:
        if own:
            shutil.rmtree(home, ignore_errors=True)


def _diff(on, off):
    """Numbers for habits off minus numbers for habits on (off - on)."""
    d = {}
    for name in COUNTED_ACTIONS:
        d["action:" + name] = off["actions"][name] - on["actions"][name]
    for name in ("cycle", "sleeps", "memories", "rules", "self_changes",
                 "habits_stored", "habits_fired", "habits_overridden",
                 "solve_attempts", "solve_successes"):
        d[name] = off[name] - on[name]
    for name in HABIT_LOG_KEYS:
        d["habit_log:" + name] = off["habit_log"][name] - on["habit_log"][name]
    return d


def ablation(cycles=DEFAULT_ABLATION_CYCLES, seed=DEFAULT_SEED):
    """Side-by-side: same seed, same cycles, habits on in one home and off in the other."""
    out = {"seed": seed, "cycles": cycles,
           "switch": "limits.json habits.enabled",
           "habit_fire_at": mind.HABIT_FIRE_AT,
           "habit_gain": mind.HABIT_GAIN, "habit_loss": mind.HABIT_LOSS}
    for label, on in (("habits_on", True), ("habits_off", False)):
        home = tempfile.mkdtemp(prefix="being_ablation_")
        try:
            Being(home, seed=seed)        # writes limits.json from the template
            set_habits(home, on)
            out[label] = _run_in(home, cycles, seed)
        finally:
            shutil.rmtree(home, ignore_errors=True)
    out["diff"] = _diff(out["habits_on"], out["habits_off"])
    return out
