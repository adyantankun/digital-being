"""Memory and Self: diary, notebook, sleep, traits (elements 13, 14, 16, 17).

Numbers from Parameters.md 6-7 and the v0.1 delta (replay only salient items).
Step 3: more sleep unlocks, drive set-point and decay self-change targets,
and reappraisal of a stored negative memory (Parameters.md section 11).
Step 4: self-summary built only from records, richer sleep consolidation with
a sleep log, and a summary refresh in sleep (Parameters.md section 12).
Step 9: the self-change log keeps its last 100 rows (Parameters.md section 18).
"""
import random  # noqa: F401

MAX_EPISODES = 500
TRIM_TO = 300
STRENGTH_START = 1.0
RECALL_BONUS = 0.1
SLEEP_DECAY = 0.98
DROP_BELOW = 0.2
REPLAY_N = 5
SALIENT = 0.3
RULE_MIN_SEEN = 3
RULE_RATE = 0.7
RULE_BASE_CONF = 0.6
RULE_MAX_CONF = 0.95
SUMMARY_CONF_CAP = 0.5
TRAIT_DELTA = 0.02
TRAIT_CAP_PER_SLEEP = 0.03
TRAIT_MIN_APPRAISALS = 3
TRAIT_RANGE = (0.1, 0.9)
SELF_MOD_CAP_PER_SLEEP = 0.03
SELF_MOD_LOG_MAX = 100
TARGETS = {
    "trait": ("curiosity", "caution", "creativity", "sociability"),
    "param": ("stress_sensitivity",),
    "drive_set": ("curiosity", "social", "order", "competence", "stress", "tiredness"),
    "drive_decay": ("curiosity", "social", "order", "competence", "stress", "tiredness"),
}
MAX_DELTA = {"trait": 0.02, "param": 0.02, "drive_set": 0.02, "drive_decay": 0.002}
SELF_MOD_BOUNDS = {"trait": (0.1, 0.9), "param": (0.1, 0.9),
                   "drive_set": (0.1, 0.9), "drive_decay": (0.0, 0.05)}
UNLOCK_ONE_PER_SLEEP = True
UNLOCKS = {
    "social_warmth": {"counter": "social_exchange", "need": 3,
                      "kind": "social", "sign": 1, "bonus": 0.05},
    "explore_joy": {"counter": "explore", "need": 3,
                    "kind": "curiosity", "sign": 1, "bonus": 0.05},
    "failure_tolerance": {"counter": "frustration", "need": 4,
                          "kind": "caution", "sign": -1, "bonus": 0.05},
    "solve_pride": {"counter": "solve_success", "need": 5,
                    "kind": "creativity", "sign": 1, "bonus": 0.05},
}
REAPPRAISE_MIN = -0.1        # only a clearly negative memory is reappraised
REAPPRAISE_STEP = 0.05
# --- Step 4: narrative self and deeper sleep consolidation ---
SUMMARY_SENTENCES = 3
SUMMARY_CONF = 0.5
SUMMARY_EVIDENCE_N = 3
SUMMARY_ACTIONS = ("explore", "solve", "rest", "ask", "label", "reappraise")
SLEEP_LOG_MAX = 100


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def add_episode(state, event, tags, source="own_action", confidence=1.0,
                affect=0.0, time_str=""):
    eid = state.get("next_event_id", 1)
    state["next_event_id"] = eid + 1
    item = {
        "id": eid, "time": time_str, "event": event, "tags": list(tags),
        "source": source, "confidence": confidence,
        "valence": round(float(affect), 3), "strength": STRENGTH_START,
    }
    state["episodic"].append(item)
    if len(state["episodic"]) > MAX_EPISODES:
        del state["episodic"][:-MAX_EPISODES]
    return item


def recall(state, tags, k=3):
    want = set(tags)
    scored = []
    for it in state["episodic"]:
        overlap = len(want & set(it["tags"]))
        if overlap:
            scored.append((overlap + 0.5 * it["strength"], it["id"], it))
    scored.sort(key=lambda p: (-p[0], -p[1]))
    out = []
    for _, _, it in scored[:k]:
        it["strength"] = round(it["strength"] + RECALL_BONUS, 4)
        out.append(it)
    return out


def _find_rule(state, rule):
    for r in state["semantic"]:
        if r["rule"] == rule:
            return r
    return None


def add_rule(state, rule, confidence, times_seen, source_events, source="statistics"):
    cap = SUMMARY_CONF_CAP if source == "summary" else RULE_MAX_CONF
    existing = _find_rule(state, rule)
    if existing:
        # A summary never raises a rule to a fact. Real repeat evidence (a
        # statistics call) can lift a summary rule to statistics, not the reverse.
        if existing.get("source") == "summary" and source != "summary":
            existing["source"] = source
        if existing.get("source") == "summary":
            cap = SUMMARY_CONF_CAP
        existing["times_seen"] = max(existing["times_seen"], times_seen)
        existing["confidence"] = round(max(existing["confidence"], min(confidence, cap)), 3)
        existing["source_events"] = (existing["source_events"] + list(source_events))[-10:]
        return existing
    item = {
        "rule": rule, "confidence": round(min(confidence, cap), 3),
        "times_seen": times_seen, "source_events": list(source_events),
        "source": source,
    }
    state["semantic"].append(item)
    return item


def compress(state):
    """Turn repeated events into 1-3 semantic rules (source = statistics)."""
    counts = {}
    ids = {}
    for it in state["episodic"]:
        t = it["tags"]
        if len(t) >= 3 and t[0] in ("explore", "solve") and t[2] in ("success", "failure", "seen"):
            key = (t[0], t[1], t[2])
            counts[key] = counts.get(key, 0) + 1
            ids.setdefault(key, []).append(it["id"])
    made = []
    for (action, task, outcome), n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if n < RULE_MIN_SEEN or outcome == "failure":
            continue
        fails = counts.get((action, task, "failure"), 0)
        wins = counts.get((action, task, "success"), 0)
        if outcome == "success":
            rate = wins / float(wins + fails) if (wins + fails) else 0.0
            if rate <= RULE_RATE:
                continue
        rule = "%s %s leads to %s" % (action, task, outcome)
        conf = min(RULE_MAX_CONF, RULE_BASE_CONF + 0.1 * (n - RULE_MIN_SEEN))
        r = add_rule(state, rule, conf, n, ids[(action, task, outcome)][:10], source="statistics")
        if r not in made:
            made.append(r)
        if len(made) >= 3:
            break
    return made


def sleep_consolidate(state, rng):
    """Five jobs: compress, replay salient, decay/drop, trim, refresh the summary.

    Step 4 adds the sleep log line and the self-summary refresh. Traits and
    self-changes are separate (they run in Being.sleep_once).
    """
    rules = compress(state)
    eps = state["episodic"]
    pool = [it for it in eps if abs(it["valence"]) >= SALIENT]
    replayed = rng.sample(pool, min(REPLAY_N, len(pool))) if pool else []
    for it in replayed:
        it["strength"] = round(it["strength"] + RECALL_BONUS, 4)
    kept = []
    dropped = 0
    for it in eps:
        it["strength"] = round(it["strength"] * SLEEP_DECAY, 4)
        if it["strength"] < DROP_BELOW:
            dropped += 1
        else:
            kept.append(it)
    if len(kept) > TRIM_TO:
        kept.sort(key=lambda it: -it["strength"])
        kept = kept[:TRIM_TO]
        kept.sort(key=lambda it: it["id"])
    state["episodic"] = kept
    refresh_summary(state)
    log = state.setdefault("sleep_log", [])
    log.append({"sleep": state.get("sleeps", 0) + 1,
                "cycle": state.get("cycle", 0),
                "rules": len(rules), "replayed": len(replayed),
                "dropped": dropped, "kept": len(kept)})
    del log[:-SLEEP_LOG_MAX]
    return {"rules": len(rules), "replayed": len(replayed),
            "dropped": dropped, "kept": len(kept),
            "replayed_ids": [it["id"] for it in replayed],
            "summary_lines": len(state.get("self_summary", []))}


def self_summary(state):
    """Three summary sentences about the self, built only from records.

    Each sentence is tagged source = 'summary' and confidence 0.5, and points
    to the event ids it came from. The summary reads episodic memory, semantic
    memory and the self-change log. It never edits them and never raises a
    detail to a fact.
    """
    eps = state.get("episodic", [])
    out = []
    # 1. what the diary holds and what I did most often
    src = {}
    counts = {}
    ids = {}
    for it in eps:
        s = it.get("source", "own_action")
        src[s] = src.get(s, 0) + 1
        tags = it.get("tags", [])
        act = tags[0] if tags else None
        if act in SUMMARY_ACTIONS:
            counts[act] = counts.get(act, 0) + 1
            ids.setdefault(act, []).append(it["id"])
    if eps:
        src_txt = ", ".join("%s %d" % (k, src[k]) for k in sorted(src))
        if counts:
            act = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
            ev = ids[act][-SUMMARY_EVIDENCE_N:]
            text = ("My diary has %d events (%s). I chose %s %d times."
                    % (len(eps), src_txt, act, counts[act]))
        else:
            ev = [it["id"] for it in eps[-SUMMARY_EVIDENCE_N:]]
            text = "My diary has %d events (%s)." % (len(eps), src_txt)
    else:
        ev = []
        text = "My diary has no events yet."
    out.append({"text": text, "source": "summary",
                "confidence": SUMMARY_CONF, "evidence": ev})
    # 2. what the notebook holds (the most trusted rule)
    rules = state.get("semantic", [])
    if rules:
        r = max(rules, key=lambda x: (x.get("confidence", 0.0), x.get("times_seen", 0)))
        ev = list(r.get("source_events", []))[:SUMMARY_EVIDENCE_N]
        text = ("My notebook has %d rules. The one with most confidence is: %s "
                "(confidence %.2f, seen %d times)."
                % (len(rules), r["rule"], r.get("confidence", 0.0),
                   r.get("times_seen", 0)))
    else:
        ev = []
        text = "My notebook has no rules yet."
    out.append({"text": text, "source": "summary",
                "confidence": SUMMARY_CONF, "evidence": ev})
    # 3. what I changed about myself (applied self-changes only)
    mods = [m for m in state.get("self_mod_log", []) if m.get("status") == "applied"]
    if mods:
        m = mods[-1]
        ev = [m["evidence"]] if m.get("evidence") is not None else []
        text = ("My records hold %d self-changes. The last was %s %s by %+.3f "
                "from event %s." % (len(mods), m["target"], m["name"],
                                     m["delta"], m.get("evidence")))
    else:
        ev = []
        text = "My records hold no self-change yet."
    out.append({"text": text, "source": "summary",
                "confidence": SUMMARY_CONF, "evidence": ev})
    return out[:SUMMARY_SENTENCES]


def refresh_summary(state):
    """Rebuild the self-summary from the current records. Returns the lines."""
    state["self_summary"] = self_summary(state)
    return state["self_summary"]


def _read_target(state, target, name):
    """Return (store, key_before, old_value) for one self-change target."""
    if target == "trait":
        return state["traits"], name, state["traits"][name]
    if target == "param":
        return state["affect_params"], name, state["affect_params"][name]
    if target == "drive_set":
        return state["drives"][name], "set", state["drives"][name]["set"]
    return state["drives"][name], "decay", state["drives"][name]["decay"]


def apply_proposals(state, limits, budget=SELF_MOD_CAP_PER_SLEEP):
    """Sleep-gated self-change. Returns (budget_used, log entries).

    Targets: trait, param, drive_set, drive_decay. A request waits in
    state['proposals'] until sleep. The fence can block a class or a single key
    (for example 'trait:creativity' or 'drive_set:curiosity'). The total change
    in one sleep stays inside +-budget, and every value stays in its bounds.
    A request with no room left waits for the next sleep.
    """
    blocked = set(limits.get("blocked_self_mods", []))
    used = 0.0
    done = []
    waiting = []
    for p in state.get("proposals", []):
        if p.get("status") != "pending":
            continue
        target, name = p["target"], p["name"]
        key = "%s:%s" % (target, name)
        log = {"cycle": state["cycle"], "sleep": state.get("sleeps", 0) + 1,
               "target": target, "name": name, "delta": 0.0,
               "requested": p["delta"], "evidence": p.get("evidence")}
        if key in blocked or target in blocked:
            p["status"] = "blocked"
            log["status"] = "blocked"
            done.append(log)
            continue
        if target not in TARGETS or name not in TARGETS[target]:
            p["status"] = "rejected"
            log["status"] = "rejected"
            done.append(log)
            continue
        store, field, old = _read_target(state, target, name)
        room = max(0.0, budget - abs(used))
        cap = MAX_DELTA[target]
        d = max(-cap, min(cap, p["delta"]))
        d = max(-room, min(room, d))
        lo, hi = SELF_MOD_BOUNDS[target]
        new = round(clamp(old + d, lo, hi), 4)
        real = round(new - old, 4)
        if abs(real) < 1e-9:
            if room > 1e-9:
                p["status"] = "rejected"
                log["status"] = "rejected"
                done.append(log)
            else:
                waiting.append(p)      # no room left: try next sleep
            continue
        store[field] = new
        p["status"] = "applied"
        used += abs(real)
        log.update({"delta": real, "from": old, "to": new, "status": "applied"})
        done.append(log)
    state["self_mod_log"] = (state.get("self_mod_log", []) + done)[-SELF_MOD_LOG_MAX:]
    state["proposals"] = waiting
    return round(used, 4), done


def maybe_unlock(state, limits):
    """Unlock a richer affect rule in sleep when its counter is high enough.

    One unlock at a time: if several qualify in the same sleep, the first one
    (in UNLOCKS order) unlocks and the others wait for the next sleep.
    """
    blocked = set(limits.get("blocked_self_mods", []))
    out = []
    made = False
    for name, rule in UNLOCKS.items():
        if state.setdefault("unlocks", {}).get(name):
            continue
        n = state.setdefault("counters", {}).get(rule["counter"], 0)
        if n < rule["need"]:
            continue
        log = {"cycle": state["cycle"], "sleep": state.get("sleeps", 0) + 1,
               "kind": "unlock", "name": name, "evidence": n}
        key = "unlock:" + name
        if key in blocked or "unlock" in blocked:
            log["status"] = "blocked"
        elif made and UNLOCK_ONE_PER_SLEEP:
            continue                   # wait for the next sleep
        else:
            state["unlocks"][name] = True
            log["status"] = "unlocked"
            made = True
        state.setdefault("unlock_log", []).append(log)
        out.append(log)
    return out


def last_negative(state, threshold=REAPPRAISE_MIN):
    """The most recent episode with a clearly negative valence tag, or None."""
    for it in reversed(state.get("episodic", [])):
        if it.get("valence", 0.0) <= threshold:
            return it
    return None


def reappraise(state, item, step=REAPPRAISE_STEP):
    """Move the valence tag of a memory toward zero by step. The event text stays."""
    old = item["valence"]
    if old < 0:
        new = min(0.0, old + step)
    else:
        new = max(0.0, old - step)
    item["valence"] = round(new, 3)
    item["reappraised"] = item.get("reappraised", 0) + 1
    return round(item["valence"] - old, 3)


def update_traits(state, budget=TRAIT_CAP_PER_SLEEP):
    """Traits change only in sleep, slowly, with enough appraisals."""
    aps = state.get("appraisals", [])
    vals = {
        "curiosity": [a["newness"] for a in aps if a["newness"] > 0],
        "caution": [max(0.0, -a["goal_fit"]) for a in aps if a["goal_fit"] < 0],
        "creativity": [a["goal_fit"] for a in aps if a["goal_fit"] > 0 and a.get("success")],
        "sociability": [1.0 for a in aps if a.get("social")],
    }
    total = 0.0
    changed = {}
    for name, vs in vals.items():
        if len(vs) < TRAIT_MIN_APPRAISALS:
            continue
        room = max(0.0, budget - abs(total))
        if room <= 0:
            continue
        d = TRAIT_DELTA * (sum(vs) / len(vs))
        d = max(-room, min(room, d))
        if d == 0:
            continue
        old = state["traits"][name]
        new = round(clamp(old + d, TRAIT_RANGE[0], TRAIT_RANGE[1]), 4)
        state["traits"][name] = new
        total += new - old
        changed[name] = round(new - old, 4)
    state["appraisals"] = []
    return changed
