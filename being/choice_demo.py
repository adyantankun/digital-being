"""Step 8 demo: the fly choice slot (context -> L or R) vs the v0 chooser.

Usage (from the files/ folder):  python -m being.choice_demo [seed]
Writes <home>/fly_choice.json (default home: files/being_run/).
The being's own loop and state are not touched; both choosers run side by side.
"""
import json
import os
import sys

from . import fly_choice


def _curve_at(res, pairs):
    for point in res["curve"]:
        if point["pairs"] == pairs:
            return point["accuracy"]
    return None


def _fmt_acc(x):
    return "%.4f" % x if x is not None else "n/a"


def format_table(res):
    fly, v0 = res["fly"], res["v0"]
    lin = "-" * 66
    out = [
        "Fly choice slot vs v0 chooser (seed %s)" % res["seed"],
        "Circuit: %d context (PFL-like) + %d choice (FB-column-like) spiking neurons"
        % (fly["neurons"]["context"], fly["neurons"]["choice"]),
        "Task: context A -> L, context B -> R (reward %.1f vs %.1f). Chance = %.2f"
        % (res["reward_prob"]["correct"], res["reward_prob"]["wrong"], res["chance"]),
        "Schedule: %d training trials (%d pairs), then %d probe trials"
        % (res["train_trials"], res["train_trials"] // 2, res["test_trials"]),
        lin,
        "%-36s %14s %14s" % ("", "fly (spikes)", "v0 (numbers)"),
        "%-36s %14s %14s" % ("before training (chance)",
                             _fmt_acc(fly["before"]), _fmt_acc(v0["before"])),
    ]
    for pairs in (10, 20, 40):
        if pairs <= res["train_trials"] // 2:
            out.append("%-36s %14s %14s"
                       % ("after %d training trials" % (2 * pairs),
                          _fmt_acc(_curve_at(fly, pairs)), _fmt_acc(_curve_at(v0, pairs))))
    out += [
        "%-36s %14s %14s" % ("after all training (probe trials)",
                             _fmt_acc(fly["accuracy"]), _fmt_acc(v0["accuracy"])),
        "%-36s %14s %14s" % ("context A: picked L (correct)",
                             _fmt_acc(fly["per_context"]["A"]),
                             _fmt_acc(v0["per_context"]["A"])),
        "%-36s %14s %14s" % ("context B: picked R (correct)",
                             _fmt_acc(fly["per_context"]["B"]),
                             _fmt_acc(v0["per_context"]["B"])),
        lin,
        "fly w (A, B rows; L, R cols): A [L %.4f, R %.4f]  B [L %.4f, R %.4f]"
        % (fly["w"][0][0], fly["w"][0][1], fly["w"][1][0], fly["w"][1][1]),
        "fly v (expected reward):     A [L %.4f, R %.4f]  B [L %.4f, R %.4f]"
        % (fly["v"][0][0], fly["v"][0][1], fly["v"][1][0], fly["v"][1][1]),
        "v0 q (expected reward):      A [L %.4f, R %.4f]  B [L %.4f, R %.4f]"
        % (v0["q"][0][0], v0["q"][0][1], v0["q"][1][0], v0["q"][1][1]),
        "v0 rule: " + v0["rule"],
    ]
    return "\n".join(out)


def run(seed=0, home=None):
    home = home or os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "being_run")
    res = fly_choice.compare_with_v0(seed=seed)
    res["table"] = format_table(res)
    os.makedirs(home, exist_ok=True)
    with open(os.path.join(home, "fly_choice.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    return res


if __name__ == "__main__":
    s = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    r = run(seed=s)
    print(r["table"])
