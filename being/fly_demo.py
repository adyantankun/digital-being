"""Step 7 demo: the fly memory slot (cue -> food, then reward stops) vs v0.

Usage (from the files/ folder):  python -m being.fly_demo [seed]
Writes <home>/fly_comparison.json (default home: files/being_run/).
The being's own v0 memory is not touched; both run side by side.
"""
import json
import os
import sys

from . import fly_memory


def format_table(res):
    fly, v0 = res["fly"], res["v0"]
    lin = "-" * 62
    out = [
        "Fly memory slot vs v0 memory (seed %s)" % res["seed"],
        "Circuit: %d KC + %d DAN + %d MBON, %d FlyWire edges"
        % (fly["neurons"]["KC"], fly["neurons"]["DAN"], fly["neurons"]["MBON"],
           fly["connections"]),
        "Schedule: %d pair trials (cue + food), then %d cue-only trials"
        % (res["pair_trials"], res["extinction_trials"]),
        lin,
        "%-34s %14s %14s" % ("", "fly (MBON spikes)", "v0 (value 0-1)"),
        "%-34s %14s %14s" % ("before (cue only)", fly["before"], v0["before"]),
        "%-34s %14s %14s" % ("after %d pair trials" % res["pair_trials"],
                             fly["learned"], v0["learned"]),
        "%-34s %14s %14s" % ("after %d trials without food" % res["extinction_trials"],
                             fly["after_extinction"], v0["after_extinction"]),
        "%-34s %14s %14s" % ("trials to fall to half",
                             fly["forget_half_trial"] if fly["forget_half_trial"] is not None
                             else "not in %d" % res["extinction_trials"],
                             v0["forget_half_trial"] if v0["forget_half_trial"] is not None
                             else "not in %d" % res["extinction_trials"]),
        lin,
        "DAN spikes: baseline %d; first pair delta %s; last pair delta %s; first no-food delta %s"
        % (fly["dan_baseline"], fly["delta"][0], fly["delta"][res["pair_trials"] - 1],
           fly["delta"][res["pair_trials"]]),
        "v0 rule: " + v0["rule"],
    ]
    return "\n".join(out)


def run(seed=0, home=None):
    home = home or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "being_run")
    res = fly_memory.compare_with_v0(seed=seed)
    res["table"] = format_table(res)
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "fly_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    s = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    r = run(seed=s)
    print(r["table"])
