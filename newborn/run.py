"""Live runner for a notebook or a terminal.

    python3 -m newborn.run --home newborn_run --live --moments 500 --pace 0
    python3 -m newborn.run --home newborn_run --teach
    python3 -m newborn.run --home newborn_run --status
    python3 -m newborn.run --home newborn_run --choices 5
    python3 -m newborn.run --home newborn_run --stop        (or --clear-stop)

In a notebook: start(home, hours=1) runs live mode in a background thread and
returns at once. Use is_running(home), status(home), stop(home), clear_stop(home).
The live loop never clears the STOP file by itself.
"""
import argparse
import os
import threading

from . import nursery
from .store import Store

DEFAULT_HOME = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "newborn_run")

_THREADS = {}
_LOCK = threading.Lock()


def stop(home=DEFAULT_HOME):
    return Store(home).request_stop()


def clear_stop(home=DEFAULT_HOME):
    return Store(home).clear_stop()


def start(home=DEFAULT_HOME, moments=None, hours=None,
          pace=nursery.DEFAULT_PACE, seed=None):
    """Start live mode in a background thread and return the thread at once."""
    home = os.path.abspath(home)
    with _LOCK:
        t = _THREADS.get(home)
        if t is not None and t.is_alive():
            return t
        holder = {}

        def work():
            try:
                holder["result"] = nursery.live(home, moments=moments, hours=hours,
                                                pace=pace, seed=seed)
            except Exception as exc:        # a thread must not die silently
                holder["error"] = "%s: %s" % (type(exc).__name__, exc)

        t = threading.Thread(target=work, name="newborn-live", daemon=True)
        t.result = holder
        _THREADS[home] = t
        t.start()
        return t


def is_running(home=DEFAULT_HOME):
    home = os.path.abspath(home)
    t = _THREADS.get(home)
    return bool(t is not None and t.is_alive())


def status(home=DEFAULT_HOME):
    return nursery.status(home)


def show_status(home=DEFAULT_HOME):
    return nursery.show_status(home)


def read_choices(home=DEFAULT_HOME, n=None):
    return nursery.read_choices(home, n=n)


def show_choices(home=DEFAULT_HOME, n=5):
    entries = read_choices(home, n=n)
    if not entries:
        print("No choices recorded yet.")
    for e in entries:
        print(nursery.format_choice(e))
        print("")


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python3 -m newborn.run",
        description="The newborn: teach, live, status, choices, stop.")
    p.add_argument("--home", default=DEFAULT_HOME)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--teach", action="store_true")
    p.add_argument("--live", action="store_true")
    p.add_argument("--moments", type=int, default=None)
    p.add_argument("--hours", type=float, default=None)
    p.add_argument("--pace", type=float, default=nursery.DEFAULT_PACE)
    p.add_argument("--status", action="store_true")
    p.add_argument("--choices", nargs="?", const=5, type=int, default=None)
    p.add_argument("--stop", action="store_true")
    p.add_argument("--clear-stop", action="store_true")
    p.add_argument("--backup", action="store_true")
    p.add_argument("--restore", nargs="?", const="", default=None)
    a = p.parse_args(argv)
    if a.stop:
        print("STOP on:", stop(a.home))
        return 0
    if a.clear_stop:
        print("STOP cleared." if clear_stop(a.home) else "No STOP file was on.")
        return 0
    if a.backup:
        path = Store(a.home).snapshot()
        print("Snapshot:", path) if path else print("No saved state yet.")
        return 0
    if a.restore is not None:
        path = Store(a.home).restore(a.restore or None)
        print("Restored from: " + path) if path else print("No restore happened.")
        return 0
    if a.status:
        show_status(a.home)
        return 0
    if a.choices is not None:
        show_choices(a.home, a.choices)
        return 0
    if a.teach:
        nursery.teach(a.home, seed=a.seed)
        return 0
    if a.live:
        res = nursery.live(a.home, moments=a.moments, hours=a.hours,
                           pace=a.pace, seed=a.seed)
        print("Live: %d moments (now at moment %d), reason: %s, %.1f s"
              % (res["done"], res["moment"], res["reason"], res["seconds"]))
        return 0
    p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
