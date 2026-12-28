"""Self: reflection makes one sleep-gated proposal (element 22, delta v0.2, Steps 3-4).

Reflection never changes a number at once. It queues one small request with an
evidence pointer. Sleep applies it, inside hard limits; the fence can block it.

Step 3 adds two more targets: a drive set-point (drive_set) and a drive decay
rate (drive_decay). Numbers are in Parameters.md section 11.
Step 4 makes reflection richer (Parameters.md section 12): the mean valence is
weighted by each record's source confidence, and the entry keeps the pattern it
read (good/bad/mixed counts, the action done most often, rules, evidence ids).
"""
from . import drives as drv
from .drives import clamp
from .memory import MAX_DELTA as CAP, TARGETS

MIN_EVENTS = 3
DELTA = 0.01
STRESS_STEP = 0.02
SET_STEP = 0.02
DECAY_STEP = 0.002
SET_NEED = 0.5
DECAY_NEED = 0.6
MIN_MEAN = 0.05
RANGE = (0.1, 0.9)
EVIDENCE_N = 5             # event ids kept as evidence in one reflection line
ACTIONS = ("explore", "solve", "rest", "ask", "label", "reappraise")
TRAITS = TARGETS["trait"]
PARAMS = TARGETS["param"]
MAX_DELTA = 0.02


def apply_change(state, trait, delta, target="trait"):
    """Change one trait or affect parameter, clamped to +-0.02 and to 0.1..0.9."""
    d = max(-MAX_DELTA, min(MAX_DELTA, delta))
    store = state["traits"] if target == "trait" else state["affect_params"]
    old = store[trait]
    new = round(clamp(old + d, RANGE[0], RANGE[1]), 4)
    store[trait] = new
    return round(new - old, 4)


def _entry(state, target=None, name=None, delta=0.0, evidence=None, status="none",
           text="", cycle=None, pattern=None, evidence_ids=None):
    return {"cycle": state["cycle"] if cycle is None else cycle,
            "kind": "proposal" if target and status != "none" else "none",
            "target": target, "name": name,
            "trait": name if target == "trait" else None,
            "delta": round(float(delta), 4), "evidence": evidence,
            "evidence_ids": list(evidence_ids or []), "pattern": pattern,
            "status": status, "text": text}


def request(state, target, name, delta, evidence, cycle=None):
    """Queue one proposal. A too-big change or an unknown target is rejected."""
    entry = _entry(state, target, name, delta, evidence,
                   cycle=state["cycle"] if cycle is None else cycle)
    entry["kind"] = "proposal"
    names = TARGETS.get(target)
    if names is None or name not in names:
        entry.update({"status": "rejected", "delta": 0.0,
                      "text": "I ask for a change I cannot make. Rejected."})
        return entry
    cap = CAP[target]
    if abs(delta) > cap + 1e-9:
        entry.update({"status": "rejected", "delta": 0.0,
                      "text": "I ask to change %s by %+.3f. That is more than +-%.3f. Rejected."
                              % (name, delta, cap)})
        return entry
    entry["status"] = "pending"
    entry["text"] = ("I ask to change %s %s by %+.3f at the next sleep. Evidence: event %s."
                     % (target, name, entry["delta"], evidence))
    state.setdefault("proposals", []).append(entry)
    return entry


def most_unmet_good(state):
    """Name and size of the most unmet good drive (0 if all are near their set point)."""
    best, best_need = None, 0.0
    for k in drv.GOOD:
        n = drv.need(state["drives"], k)
        if n > best_need:
            best, best_need = k, n
    return best, best_need


def mean_valence(recent):
    """Mean valence weighted by each record's source confidence.

    Own actions count 1.0, user messages 0.7, a summary 0.5. A weak source
    moves the mean less (Step 4: source accuracy).
    """
    total_w = sum(max(0.0, m.get("confidence", 1.0)) for m in recent)
    if total_w <= 0:
        return 0.0
    return (sum(m["valence"] * max(0.0, m.get("confidence", 1.0)) for m in recent)
            / float(total_w))


def pattern(state, recent):
    """What reflection read: counts, mean, top action, sources and rules."""
    good = sum(1 for m in recent if m["valence"] >= MIN_MEAN)
    bad = sum(1 for m in recent if m["valence"] <= -MIN_MEAN)
    counts, sources = {}, {}
    for m in recent:
        s = m.get("source", "own_action")
        sources[s] = sources.get(s, 0) + 1
        tags = m.get("tags", [])
        if tags and tags[0] in ACTIONS:
            counts[tags[0]] = counts.get(tags[0], 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if counts else None
    return {"n": len(recent), "good": good, "bad": bad,
            "mixed": len(recent) - good - bad,
            "mean": round(mean_valence(recent), 4),
            "top_action": top, "sources": sources,
            "rules": len(state.get("semantic", []))}


def _read_text(pat):
    text = ("%d good, %d bad, %d mixed; source-weighted mean %.2f"
            % (pat["good"], pat["bad"], pat["mixed"], pat["mean"]))
    if pat["top_action"]:
        text += "; I chose %s most often" % pat["top_action"]
    text += "; %d notebook rules" % pat["rules"]
    return text


def run(state):
    """Return (text, entry). Status 'none' means: no request this time."""
    recent = state["episodic"][-20:]
    if len(recent) < MIN_EVENTS:
        entry = _entry(state, text="I notice nothing clear yet. No change.")
        return entry["text"], entry
    pat = pattern(state, recent)
    mean = pat["mean"]
    ev = recent[-1]["id"]
    ids = [m["id"] for m in recent[-EVIDENCE_N:]]
    read = _read_text(pat)
    if abs(mean) < MIN_MEAN:
        # a mixed day: no clear mood, but one need may ask for too much
        d, n = most_unmet_good(state)
        if d is not None and n > SET_NEED:
            entry = request(state, "drive_set", d, -SET_STEP, ev)
            entry["evidence_ids"] = ids
            entry["pattern"] = pat
            entry["text"] = ("I notice my last %d events have mean valence %.2f (%s). "
                             "%s asks for too much. %s"
                             % (len(recent), mean, read, d, entry["text"]))
            return entry["text"], entry
        entry = _entry(state, text="I notice the days are mixed (%s). No change." % read,
                       evidence=ev, pattern=pat, evidence_ids=ids)
        return entry["text"], entry
    if mean < 0:
        d, n = most_unmet_good(state)
        if d is not None and n > DECAY_NEED:
            entry = request(state, "drive_decay", d, -DECAY_STEP, ev)
        else:
            entry = request(state, "param", "stress_sensitivity", -STRESS_STEP, ev)
    else:
        entry = request(state, "trait", "creativity", DELTA, ev)
    entry["evidence_ids"] = ids
    entry["pattern"] = pat
    entry["text"] = ("I notice my last %d events have mean valence %.2f (%s). %s"
                     % (len(recent), mean, read, entry["text"]))
    return entry["text"], entry
