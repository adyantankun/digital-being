"""Health check for the being. Run from the repo root: python3 checkup.py

Uses temporary folders only; being_run/ is not touched.
This adds Phase 0 checks (backup/restore, pace) and the Phase 1 health runs
(10,000 solo cycles on seeds 1, 2, 3, 7, 99).
"""
import collections
import json
import os
import random
import sys
import tempfile
import time

sys.path.insert(0, os.getcwd())
from being import drives, goals, runner  # noqa: E402
from being.loop import Being  # noqa: E402

SEEDS = (1, 2, 3, 7, 99)
HEALTH_CYCLES = 10000
GOOD = ("curiosity", "social", "order", "competence")
PRESSURE = ("stress", "tiredness")


def new(seed=7, llm=None):
    b = Being(tempfile.mkdtemp(), seed=seed, llm=llm)
    log = []
    b.store.save = lambda s: None          # skip disk writes: faster
    b.store.append_log = log.append
    b.store.stop_requested = lambda: False
    return b, log


def say(b, text):
    b.state["inbox"].append({"text": text, "aim": text, "confidence": 0.5})


def bad(metric, k):
    """A stretch of unhealthy drive levels: good drive below 0.1, pressure above 0.9."""
    if k in GOOD:
        return metric[k] < 0.1
    if k == "stress":
        return metric[k] > 0.9
    return metric["tiredness"] > 0.9


# 0. Phase 0: default pace and a backup that can be restored
h = tempfile.mkdtemp()
b = Being(h, seed=7)
for _ in range(3):
    b.tick()
snap = runner.backup_home(h)
os.remove(os.path.join(h, "self.json"))
restored = runner.restore_home(h)
print("default pace seconds:", runner.DEFAULT_PACE_SECONDS)
print("backup and restore works:", bool(snap and restored and Being(h).state["cycle"] == 3))

# 1. a long life alone
b, log = new()
for _ in range(5000):
    b.tick()
for k in ("stress", "order", "social"):
    print("mean %-6s %.2f" % (k, sum(e["drives"][k] for e in log[1000:]) / 4000))
print("social at floor: %.1f%%"
      % (100.0 * sum(e["drives"]["social"] <= drives.SOCIAL_FLOOR + 1e-9 for e in log) / len(log)))
print("cycles with negative valence: %d (%.1f%%)"
      % (sum(e["emotion"]["valence"] < 0 for e in log),
         100.0 * sum(e["emotion"]["valence"] < 0 for e in log) / len(log)))
counts = collections.Counter(e["action"] for e in log)
print("actions:", dict(counts))
print("action shares:", {k: round(100.0 * counts[k] / len(log), 1)
                         for k in sorted(counts)})

# 2. does learned value change behaviour?
c, log2 = new()
rng, learn = random.Random(1), c.learn


def scrambled(key, actual, r):
    learn(key, actual, r)
    c.state["q"][key] = rng.uniform(-1, 1)


c.learn = scrambled
for _ in range(5000):
    c.tick()
print("same choices with scrambled values: %d / 5000"
      % sum(x["goal"] == y["goal"] for x, y in zip(log, log2)))

# 3. do your words matter? Kind and cruel words must give different states.
states = []
for msg in ("I love you, my boy.", "I hate you."):
    b, _ = new()
    for i in range(200):
        if i == 50:
            say(b, msg)
        b.tick()
    states.append(json.dumps([b.state[k] for k in ("drives", "affect", "channels", "traits")],
                             sort_keys=True))
print("kind and cruel words give identical state:", states[0] == states[1])

# 4. how long does he keep what you said?
b, _ = new()
for _ in range(100):
    b.tick()
say(b, "remember-me-123")
span = None
for i in range(1, 5001):
    b.tick()
    if not any("remember-me-123" in e["event"] for e in b.state["episodic"]):
        span = i
        break
print("message forgotten after cycles:", span or "more than 5000")

# 5. with a language model on, does he get to answer? Chat must get the call.
b, _ = new(llm=lambda prompt, cfg: "Hello.")
lim = b.store.limits()
lim["llm"]["enabled"] = True
with open(b.store.limits_path, "w") as f:
    json.dump(lim, f)
got = collections.Counter()
for i in range(3000):
    spoke = i > 100 and i % 37 == 0
    if spoke:
        say(b, "hi")
    b.tick()
    if spoke:
        r = [x["status"] for x in b.state["llm_log"]
             if x["cycle"] == b.state["cycle"] and x["place"] == "chat"]
        got[r[0] if r else "no chat call"] += 1
print("chat reply calls:", dict(got))

# 6. Phase 1: 10,000 solo cycles on five seeds; longest unhealthy stretch
print("health (%d cycles, seeds %s):" % (HEALTH_CYCLES, ", ".join(str(s) for s in SEEDS)))
all_worst = {k: 0 for k in GOOD + PRESSURE}
total_cycles = total_floor = total_neg = 0
total_means = {k: 0.0 for k in drives.DRIVES}
for seed in SEEDS:
    b, log = new(seed=seed)
    for _ in range(HEALTH_CYCLES):
        b.tick()
    means = {k: sum(e["drives"][k] for e in log[2000:]) / float(HEALTH_CYCLES - 2000)
             for k in drives.DRIVES}
    for k in total_means:
        total_means[k] += means[k] / float(len(SEEDS))
    worst = {}
    for k in means:
        run_len = best = 0
        for e in log:
            run_len = run_len + 1 if bad(e["drives"], k) else 0
            best = max(best, run_len)
        worst[k] = best
        all_worst[k] = max(all_worst[k], best)
    floor = sum(1 for e in log if e["drives"]["social"] <= drives.SOCIAL_FLOOR + 1e-9)
    neg = sum(1 for e in log if e["emotion"]["valence"] < 0)
    total_cycles += len(log)
    total_floor += floor
    total_neg += neg
    print("  seed %-2d curiosity %.2f competence %.2f order %.2f tiredness %.2f "
          "stress %.2f social %.2f; social at floor %.1f%%; "
          "valence below zero %d (%.1f%%)"
          % (seed, means["curiosity"], means["competence"], means["order"],
             means["tiredness"], means["stress"], means["social"],
             100.0 * floor / len(log), neg, 100.0 * neg / len(log)))
print("health totals: social at floor %.1f%%, valence below zero %.1f%%"
      % (100.0 * total_floor / total_cycles, 100.0 * total_neg / total_cycles))
print("health mean drives:", {k: round(v, 2) for k, v in total_means.items()})
print("longest unhealthy stretch (cycles):", all_worst)
print("all stretches under 20 cycles:", all(v < 20 for v in all_worst.values()))
