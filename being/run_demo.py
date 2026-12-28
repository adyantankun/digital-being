"""Run the Step 1 thin slice for 50 cycles and print a short summary.

Usage (from the files/ folder):  python -m being.run_demo [cycles]
State goes to files/being_run/ (self.json, consciousness.log, backups, sandbox).
"""
import os
import sys

from .loop import Being


def main(cycles=50, home=None):
    home = home or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "being_run")
    b = Being(home, seed=7)
    for _ in range(cycles):
        if b.tick() == "stopped":
            print("STOP flag found. Loop stopped.")
            break
    print(b.print_summary())
    st = b.state
    print("Memories: %d  Rules: %d  Sleeps: %d  Self-changes: %d"
          % (len(st["episodic"]), len(st["semantic"]), st["sleeps"], len(st.get("self_mod_log", []))))
    print("Channels: " + "  ".join("%s=%.2f" % (k, v) for k, v in st["channels"].items()))
    print("Params: " + "  ".join("%s=%.2f" % (k, v) for k, v in st.get("affect_params", {}).items()))
    habits = st.get("procedural", {})
    print("Habits: %d stored  fired: %d  overridden: %d"
          % (len(habits), sum(h.get("fired", 0) for h in habits.values()),
             sum(h.get("overridden", 0) for h in habits.values())))
    top = sorted(habits.values(), key=lambda h: (-h["strength"], h["action"]))[:3]
    for h in top:
        print("  habit: %s in %s  strength %.2f  fired %d  overridden %d"
              % (h["action"], ", ".join(h["tags"]), h["strength"],
                 h.get("fired", 0), h.get("overridden", 0)))
    for tid, row in sorted(st.get("strategies", {}).items()):
        print("  strategies %s: %s" % (tid, "  ".join("%s=%.1f" % (k, v) for k, v in row.items())))
    unlocked = [k for k, v in st.get("unlocks", {}).items() if v]
    print("Unlocked: %s" % (", ".join(unlocked) if unlocked else "none"))
    regs = {}
    for ln in b.store.log_lines():
        if ln["action"] in ("label", "reappraise", "rest"):
            regs[ln["action"]] = regs.get(ln["action"], 0) + 1
    print("Regulation actions: " + ("  ".join("%s=%d" % (k, v) for k, v in sorted(regs.items())) or "none"))
    print("Emotion burst now: valence %.2f  arousal %.2f  mood %.2f"
          % (st["affect"]["valence"], st["affect"]["arousal"], st["affect"]["mood"]))
    for r in st["semantic"]:
        print("  rule: %s (confidence %.2f, seen %d)" % (r["rule"], r["confidence"], r["times_seen"]))
    for m in st.get("self_mod_log", []):
        print("  self-change: %s %s %+.2f -> %s (evidence %s)"
              % (m["target"], m["name"], m["delta"], m["status"], m["evidence"]))
    for line in st.get("self_summary", []):
        print("  self-summary: %s [source %s, confidence %.2f, evidence %s]"
              % (line["text"], line["source"], line["confidence"], line["evidence"]))
    for ub in st.get("user_model", []):
        print("  user belief: %s [confidence %.2f, source %s, task %s, tested %s]"
              % (ub["claim"], ub["confidence"], ub["source"], ub["task"], ub.get("tested", [])))
    for tid, h in sorted(st.get("help", {}).items()):
        print("  help %s: level %d  offered %s  solo %d  fails %d  helped %d"
              % (tid, h["level"], h.get("offered"), h.get("solo", 0),
                 h.get("fails", 0), h.get("helped", 0)))
    lines = b.store.log_lines()
    asks = sum(1 for ln in lines if ln["action"] == "ask")
    convs = sum(1 for e in st["episodic"]
                if e.get("tags") and e["tags"][0] == "conversation")
    print("Social: asks %d  conversations %d  user beliefs %d"
          % (asks, convs, len(st.get("user_model", []))))
    llm_log = st.get("llm_log", [])
    print("LLM: entries %d  used %d  ignored %d  fallback %d  skipped %d"
          % (len(llm_log), sum(1 for e in llm_log if e["status"] == "used"),
             sum(1 for e in llm_log if e["status"] == "ignored"),
             sum(1 for e in llm_log if e["status"] == "fallback"),
             sum(1 for e in llm_log if e["status"] == "skipped")))
    dlog = st.get("drive_log", [])
    print("Drive saves: %d  last: %s"
          % (len(dlog), "%s at cycle %s" % (dlog[-1]["status"], dlog[-1]["cycle"])
             if dlog else "none"))
    print("Last words: " + lines[-1]["text"])
    return b


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    main(n)
