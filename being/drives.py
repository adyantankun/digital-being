"""Body: six homeostatic drives (element 7). Numbers from Parameters.md v0.1."""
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
SLEEP_PRESSURE_AT = 1.0
SLEEP_IDLE_AT = 20
NOISE = 0.01
UNMET_FOR_STRESS = 0.7
STRESS_PER_UNMET = 0.02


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


def total_need(d):
    return sum(need(d, k) for k in DRIVES)


def tick(state, rng):
    d = state["drives"]
    for k in GOOD:
        change(d, k, -d[k]["decay"])
    change(d, "tiredness", d["tiredness"]["decay"])
    unmet = sum(1 for k in GOOD if need(d, k) > UNMET_FOR_STRESS)
    change(d, "stress", -d["stress"]["decay"] + STRESS_PER_UNMET * unmet)
    for k in d:
        change(d, k, rng.uniform(-NOISE, NOISE))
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
    return (state["drives"]["tiredness"]["x"] >= SLEEP_AT
            or state.get("sleep_pressure", 0.0) >= SLEEP_PRESSURE_AT
            or state.get("idle", 0) >= SLEEP_IDLE_AT)
