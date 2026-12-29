"""Body: six homeostatic drives (element 7). Numbers from Parameters.md v0.1.

Phase 1 health fix:
- stress moves toward a target set by current unmet needs (it can fall again);
- order/energy is restored in sleep (loop.sleep_once);
- social need levels off at a floor, so a solo life does not press forever.
"""
import random  # noqa: F401  (rng is passed in)

DRIVES = {
    "curiosity":  {"x": 0.40, "set": 0.90, "decay": 0.01,  "kind": "good"},
    "social":     {"x": 0.35, "set": 0.85, "decay": 0.008, "kind": "good"},
    "order":      {"x": 0.60, "set": 0.90, "decay": 0.006, "kind": "good"},
    "competence": {"x": 0.45, "set": 0.85, "decay": 0.007, "kind": "good"},
    "stress":     {"x": 0.10, "set": 0.10, "decay": 0.004, "kind": "pressure"},
    "tiredness":  {"x": 0.20, "set": 0.10, "decay": 0.005, "kind": "pressure"},
}
GOOD = [k for k, v in DRIVES.items() if v["kind"] == "good"]
PRESSURE = [k for k, v in DRIVES.items() if v["kind"] == "pressure"]
PUSH = 0.5
PUSH_CYCLES = 5
SLEEP_AT = 0.80
NOISE = 0.01
UNMET_FOR_STRESS = 0.7
# Phase 1: social need stops decaying at this floor (need = 0.50, no endless push).
SOCIAL_FLOOR = 0.35
# Stress target = gain * mean unmet good need. Stress moves toward it quickly
# enough to recover, but not in one step.
STRESS_TARGET_GAIN = 0.8
STRESS_RATE = 0.08
# Sleep gives back order/energy and cuts stress to this fraction.
SLEEP_ORDER = 0.70
SLEEP_STRESS_FACTOR = 0.30


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def new_drives():
    return {k: {"x": v["x"], "set": v["set"], "decay": v["decay"], "kind": v["kind"]}
            for k, v in DRIVES.items()}


def need(d, name):
    """Unmet need. > 0 means the drive wants to be satisfied."""
    x = d[name]["x"]
    s = d[name]["set"]
    return (s - x) if d[name]["kind"] == "good" else (x - s)


def change(d, name, delta):
    d[name]["x"] = clamp(d[name]["x"] + delta)


def scaled_delta(d, name, delta):
    """Shrink a positive good-drive gain as the drive nears its set point."""
    if delta <= 0 or d[name]["kind"] != "good":
        return delta
    set_point = max(float(d[name]["set"]), 1e-9)
    room = max(0.0, (set_point - d[name]["x"]) / set_point)
    return delta * room


def apply_effects(d, effects):
    """Apply one action's drive changes. The effect table lives in goals.py."""
    for name, delta in effects.items():
        change(d, name, scaled_delta(d, name, delta))


def total_need(d):
    return sum(need(d, k) for k in DRIVES)


def unmet_need(d):
    """Mean positive unmet need of the four good drives (0..1)."""
    return sum(max(0.0, need(d, k)) for k in GOOD) / float(len(GOOD))


def stress_target(d):
    """The stress level that current unmet good needs call for."""
    return clamp(unmet_need(d) * STRESS_TARGET_GAIN)


def tick(state, rng):
    d = state["drives"]
    for k in GOOD:
        change(d, k, -d[k]["decay"])
    change(d, "tiredness", d["tiredness"]["decay"])
    for k in d:
        change(d, k, rng.uniform(-NOISE, NOISE))
    d["social"]["x"] = max(SOCIAL_FLOOR, d["social"]["x"])
    target = stress_target(d)
    change(d, "stress", STRESS_RATE * (target - d["stress"]["x"]))
    streaks = state.setdefault("streaks", {})
    for k in d:
        streaks[k] = streaks.get(k, 0) + 1 if need(d, k) > PUSH else 0
    state["sleep_pressure"] = (state.get("sleep_pressure", 0.0)
                               + 0.02 * (0.5 + d["stress"]["x"])
                               + state.get("sleep_bump", 0.0))
    state["sleep_bump"] = 0.0


def push(state, name):
    return state.get("streaks", {}).get(name, 0) >= PUSH_CYCLES and need(state["drives"], name) > PUSH


def sleep_due(state):
    """Sleep follows tiredness only, not a cycle timer or idle count."""
    return state["drives"]["tiredness"]["x"] >= SLEEP_AT
