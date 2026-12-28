"""Step 9 demo: one long run, then a side-by-side run with habits on and off.

Usage (from the files/ folder):
    python -m being.long_demo [cycles] [ablation_cycles]

The summary goes to <home>/step9.json (default files/being_run). The runs use
temporary folders, so the being's own state in being_run/ is not touched.
"""
import json
import os
import sys

from . import long_run


def _row(label, on, off):
    return "%-22s %10s %10s %8s" % (label, on, off, off - on)


def run(cycles=None, ablation_cycles=None, home=None, seed=long_run.DEFAULT_SEED):
    cycles = long_run.DEFAULT_CYCLES if cycles is None else cycles
    ablation_cycles = long_run.DEFAULT_ABLATION_CYCLES if ablation_cycles is None else ablation_cycles
    home = home or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "being_run")
    long = long_run.run_long(cycles=cycles, seed=seed)
    abl = long_run.ablation(cycles=ablation_cycles, seed=seed)

    long_lines = [
        "Long run: seed %d, %d cycles in %.1f s (%.1f cycles per second)"
        % (seed, long["cycle"], long["seconds"], long["cycles_per_second"]),
        "  sleeps %d  memories %d  rules %d  self-changes %d  state %d bytes  log lines %d"
        % (long["sleeps"], long["memories"], long["rules"], long["self_changes"],
           long["state_bytes"], long["log_lines"]),
        "  habits stored %d  fired %d  held back %d"
        % (long["habits_stored"], long["habits_fired"], long["habits_overridden"]),
        "  solve attempts %d  successes %d  mood %.2f"
        % (long["solve_attempts"], long["solve_successes"], long["mood"]),
        "  actions: " + "  ".join("%s=%d" % (k, v) for k, v in long["actions"].items()),
        "  unlocked: " + (", ".join(long["unlocked"]) or "none"),
    ]

    on, off = abl["habits_on"], abl["habits_off"]
    abl_lines = [
        "Habits on vs off: seed %d, %d cycles each (switch: %s)"
        % (abl["seed"], abl["cycles"], abl["switch"]),
        "%-22s %10s %10s %8s" % ("measure", "habits on", "habits off", "off-on"),
        _row("habits stored", on["habits_stored"], off["habits_stored"]),
        _row("habit fired (log)", on["habit_log"]["fired"], off["habit_log"]["fired"]),
        _row("habit held back (log)", on["habit_log"]["overridden_goal"],
             off["habit_log"]["overridden_goal"]),
    ]
    for name in long_run.COUNTED_ACTIONS:
        abl_lines.append(_row("action: " + name, on["actions"][name], off["actions"][name]))
    for label, key in (("sleeps", "sleeps"), ("memories", "memories"), ("rules", "rules"),
                       ("self-changes", "self_changes"), ("solve attempts", "solve_attempts"),
                       ("solve successes", "solve_successes")):
        abl_lines.append(_row(label, on[key], off[key]))
    abl_lines.append(_row("state bytes", on["state_bytes"], off["state_bytes"]))
    abl_lines.append("Columns: habits on, habits off, and off minus on.")

    res = {"long_run": dict(long, table="\n".join(long_lines)),
           "ablation": dict(abl, table="\n".join(abl_lines))}
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "step9.json"), "w", encoding="utf-8") as f:
        json.dump({"long_run": long, "ablation": abl}, f, indent=1)
    return res


def main(cycles=None, ablation_cycles=None):
    res = run(cycles=cycles, ablation_cycles=ablation_cycles)
    print(res["long_run"]["table"])
    print("")
    print(res["ablation"]["table"])
    return res


if __name__ == "__main__":
    c = int(sys.argv[1]) if len(sys.argv) > 1 else None
    a = int(sys.argv[2]) if len(sys.argv) > 2 else None
    main(c, a)
