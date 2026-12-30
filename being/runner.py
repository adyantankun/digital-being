"""Step 9 always-on runner: run the being for hours, save along the way, stop on the flag.

Usage (from the folder that holds the ``being`` package):
    python -m being.runner --hours 12      run for 12 hours (or until the flag)
    python -m being.runner                 run until the stop flag is on
    python -m being.runner --status        print the state on disk and exit
    python -m being.runner --stop          turn the stop flag on and exit
    python -m being.runner --clear-stop    turn the stop flag off and exit

The stop flag is the file STOP in the home folder, or "stop": true in
limits.json. The being saves its state every cycle (self.json; the last 10
states stay in backups/). The runner adds one line every ``checkpoint_every``
cycles to <home>/checkpoints.jsonl and one line per run to
<home>/runner_sessions.jsonl. A later run in the same home continues from the
saved state.

In a notebook (Google Colab): start(home, hours=12) runs in a background
thread and returns at once, so the next cell can show status(home) and
request_stop(home). Pass the same home to every call.
The runner never clears the stop flag by itself.
"""
import argparse
import json
import os
import threading
import time

from .loop import Being
from .store import Store

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_HOME = os.path.join(os.path.dirname(PACKAGE_DIR), "being_run")
DEFAULT_SEED = 7
DEFAULT_CHECKPOINT_EVERY = 500
DEFAULT_PACE_SECONDS = 2.0
STOP_FILE = "STOP"
CHECKPOINT_LOG = "checkpoints.jsonl"
SESSION_LOG = "runner_sessions.jsonl"

_THREADS = {}
_LOCK = threading.Lock()


def _iso(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))


def _append(path, entry):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def _read_lines(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue         # a cut line at the end of a broken run
    return out


# ---------- The stop flag ----------
def stop_flag(home=None):
    """True when the stop flag is on: the file STOP or limits.json stop = true."""
    home = os.path.abspath(home or DEFAULT_HOME)
    if os.path.exists(os.path.join(home, STOP_FILE)):
        return True
    path = os.path.join(home, "limits.json")
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return bool(json.load(f).get("stop", False))
        except (OSError, ValueError):
            return False
    return False


def request_stop(home=None):
    """Turn the stop flag on: write the STOP file in the home folder."""
    home = os.path.abspath(home or DEFAULT_HOME)
    os.makedirs(home, exist_ok=True)
    path = os.path.join(home, STOP_FILE)
    with open(path, "w", encoding="utf-8") as f:
        f.write("stop\n")
    return path


def backup_home(home=None, label=None):
    """Snapshot the whole home (state, log, limits, sandbox, backups).

    Returns the snapshot folder, or None when the home has no saved state yet.
    """
    home = os.path.abspath(home or DEFAULT_HOME)
    return Store(home).snapshot(label=label)


def restore_if_needed(home=None):
    """Restore the latest snapshot only when self.json is missing or damaged."""
    home = os.path.abspath(home or DEFAULT_HOME)
    return Store(home).restore_if_needed()


def restore_home(home=None, snapshot=None, force=False):
    """Restore the latest (or a named) snapshot into the home.

    A healthy self.json is kept unless force is True. Before a restore replaces
    an existing state file, the home is snapshotted as before-restore-*.
    Returns the snapshot folder used, or None when no restore happened.
    """
    home = os.path.abspath(home or DEFAULT_HOME)
    return Store(home).restore(snapshot=snapshot, force=force)


def daily_backup(home=None):
    """Keep one snapshot for today (updated on start and during a long run)."""
    home = os.path.abspath(home or DEFAULT_HOME)
    return Store(home).snapshot(label="daily-" + time.strftime("%Y-%m-%d"))


def pace_seconds(home=None, pace=None):
    """Seconds between cycle starts: explicit value, limits.json, or default 2 s."""
    if pace is not None:
        return max(0.0, float(pace))
    home = os.path.abspath(home or DEFAULT_HOME)
    path = os.path.join(home, "limits.json")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return max(0.0, float(json.load(f).get("pace_seconds", DEFAULT_PACE_SECONDS)))
    except (OSError, ValueError, TypeError):
        return DEFAULT_PACE_SECONDS


def clear_stop(home=None):
    """Turn the stop flag off: remove STOP and set limits.json stop to false.

    Returns True if something was turned off. Other limits stay as they are.
    """
    home = os.path.abspath(home or DEFAULT_HOME)
    changed = False
    path = os.path.join(home, STOP_FILE)
    if os.path.exists(path):
        os.remove(path)
        changed = True
    lpath = os.path.join(home, "limits.json")
    if os.path.exists(lpath):
        with open(lpath, "r", encoding="utf-8") as f:
            limits = json.load(f)
        if limits.get("stop"):
            limits["stop"] = False
            with open(lpath, "w", encoding="utf-8") as f:
                json.dump(limits, f, indent=1)
            changed = True
    return changed


# ---------- The run ----------
def run(home=None, cycles=None, hours=None, seed=DEFAULT_SEED,
        checkpoint_every=DEFAULT_CHECKPOINT_EVERY, progress=None, pace=None):
    """Run the being in ``home`` and return the session summary.

    cycles: stop after this many cycles in this session (None = no limit).
    hours:  stop after this many hours (None = no limit).
    With neither limit the run goes on until the stop flag is on.
    pace:   seconds between cycle starts (None = limits pace_seconds, default 2).
    progress: optional callable(entry); called with each checkpoint and once
    with the final summary. A run that finds the stop flag on does nothing.
    """
    home = os.path.abspath(home or DEFAULT_HOME)
    os.makedirs(home, exist_ok=True)
    checkpoint_every = max(1, int(checkpoint_every))
    started = time.time()
    started_iso = _iso(started)
    max_seconds = None if hours is None else max(0.0, float(hours) * 3600.0)
    b = Being(home, seed=seed)
    st = b.state
    start_cycle = st["cycle"]
    pace = pace_seconds(home, pace)
    if os.path.exists(b.store.state_path):
        daily_backup(home)
    done = 0
    checkpoints = 0
    reason = "stop flag" if stop_flag(home) else None
    cp_path = os.path.join(home, CHECKPOINT_LOG)
    while reason is None:
        if cycles is not None and done >= cycles:
            reason = "cycles done"
            break
        if max_seconds is not None and time.time() - started >= max_seconds:
            reason = "time up"
            break
        tick_started = time.time()
        if b.tick() == "stopped":
            reason = "stop flag"
            break
        done += 1
        if pace > 0:
            wait = pace - (time.time() - tick_started)
            if max_seconds is not None:
                left = max_seconds - (time.time() - started)
                wait = min(wait, left)
            if wait > 0:
                time.sleep(wait)
        if done % checkpoint_every == 0:
            now = time.time()
            elapsed = now - started
            cp = {
                "time": _iso(now), "cycle": st["cycle"], "session_cycles": done,
                "seconds": round(elapsed, 2),
                "cycles_per_second": round(done / elapsed, 1) if elapsed > 0 else 0.0,
                "sleeps": st["sleeps"], "memories": len(st["episodic"]),
                "rules": len(st["semantic"]),
                "state_bytes": os.path.getsize(b.store.state_path),
            }
            _append(cp_path, cp)
            checkpoints += 1
            daily_backup(home)
            if progress is not None:
                progress(cp)
    if done > 0:
        daily_backup(home)
    elapsed = time.time() - started
    state_path = b.store.state_path
    summary = {
        "started": started_iso, "ended": _iso(), "seconds": round(elapsed, 2),
        "seed": seed, "cycles": done, "start_cycle": start_cycle,
        "cycle": st["cycle"], "stop_reason": reason,
        "cycles_per_second": round(done / elapsed, 1) if elapsed > 0 else 0.0,
        "sleeps": st["sleeps"], "memories": len(st["episodic"]),
        "rules": len(st["semantic"]),
        "habits_stored": len(st.get("procedural", {})),
        "pace_seconds": pace,
        "checkpoints": checkpoints,
        "state_bytes": os.path.getsize(state_path) if os.path.exists(state_path) else 0,
        "home": home,
    }
    _append(os.path.join(home, SESSION_LOG), summary)
    if progress is not None:
        progress(summary)
    return summary


def status(home=None):
    """Read the home folder and return what the run looks like now."""
    home = os.path.abspath(home or DEFAULT_HOME)
    out = {"home": home, "stop_flag": stop_flag(home), "cycle": None,
           "sleeps": None, "memories": None, "rules": None, "habits_stored": None,
           "state_bytes": None, "updated": None, "sessions": 0,
           "last_session": None, "checkpoints": 0, "last_checkpoint": None,
           "llm": {"enabled": False, "model": None, "calls": {}}}
    lpath = os.path.join(home, "limits.json")
    if os.path.exists(lpath):
        try:
            with open(lpath, "r", encoding="utf-8") as f:
                llm = json.load(f).get("llm", {})
            out["llm"]["enabled"] = bool(llm.get("enabled"))
            out["llm"]["model"] = llm.get("model")
        except (OSError, ValueError):
            pass
    spath = os.path.join(home, "self.json")
    if os.path.exists(spath):
        with open(spath, "r", encoding="utf-8") as f:
            st = json.load(f)
        calls = {}
        for e in st.get("llm_log", []):
            status = e.get("status")
            calls[status] = calls.get(status, 0) + 1
        out["llm"]["calls"] = calls
        out.update({
            "cycle": st.get("cycle"), "sleeps": st.get("sleeps"),
            "memories": len(st.get("episodic", [])),
            "rules": len(st.get("semantic", [])),
            "habits_stored": len(st.get("procedural", {})),
            "state_bytes": os.path.getsize(spath),
            "updated": _iso(os.path.getmtime(spath)),
        })
    sessions = _read_lines(os.path.join(home, SESSION_LOG))
    out["sessions"] = len(sessions)
    out["last_session"] = sessions[-1] if sessions else None
    cps = _read_lines(os.path.join(home, CHECKPOINT_LOG))
    out["checkpoints"] = len(cps)
    out["last_checkpoint"] = cps[-1] if cps else None
    return out


def format_status(st):
    lines = [
        "Home: %s" % st["home"],
        "  stop flag: %s" % ("on" if st["stop_flag"] else "off"),
    ]
    if st["cycle"] is None:
        lines.append("  no saved state yet")
    else:
        lines.append("  cycle %d  sleeps %d  memories %d  rules %d  habits stored %d"
                     % (st["cycle"], st["sleeps"], st["memories"], st["rules"],
                        st["habits_stored"]))
        lines.append("  state %d bytes, saved %s" % (st["state_bytes"], st["updated"]))
    llm = st.get("llm") or {}
    if llm.get("enabled"):
        calls = llm.get("calls") or {}
        order = ("used", "skipped", "ignored", "fallback")
        parts = ["%s %d" % (k, calls[k]) for k in order if calls.get(k)]
        lines.append("  language model: on (%s); last log: %s"
                     % (llm.get("model"), ", ".join(parts) or "no calls yet"))
    else:
        lines.append("  language model: off (template words)")
    lines.append("  sessions %d, checkpoints %d" % (st["sessions"], st["checkpoints"]))
    last = st["last_session"]
    if last:
        lines.append("  last session: %d cycles in %.1f s (%.1f cycles per second), stop: %s, ended %s"
                     % (last["cycles"], last["seconds"], last["cycles_per_second"],
                        last["stop_reason"], last["ended"]))
    return "\n".join(lines)


def show_status(home=None):
    """Print format_status(status(home)) and return the status dict."""
    st = status(home)
    print(format_status(st))
    return st


def _print_progress(entry):
    if "stop_reason" in entry:      # the final summary of one session
        print("Session: %d cycles (cycle %d -> %d) in %.1f s (%.1f cycles per second); stop: %s"
              % (entry["cycles"], entry["start_cycle"], entry["cycle"], entry["seconds"],
                 entry["cycles_per_second"], entry["stop_reason"]), flush=True)
        print("  sleeps %d  memories %d  rules %d  habits stored %d  checkpoints %d  state %d bytes"
              % (entry["sleeps"], entry["memories"], entry["rules"], entry["habits_stored"],
                 entry["checkpoints"], entry["state_bytes"]), flush=True)
    else:
        print("checkpoint: cycle %d  %.1f cycles per second  sleeps %d  memories %d  state %d bytes  %s"
              % (entry["cycle"], entry["cycles_per_second"], entry["sleeps"],
                 entry["memories"], entry["state_bytes"], entry["time"]), flush=True)


# ---------- Background run for a notebook (Colab) ----------
def start(home=None, cycles=None, hours=None, seed=DEFAULT_SEED,
          checkpoint_every=DEFAULT_CHECKPOINT_EVERY, progress=_print_progress, pace=None):
    """Start a run in a background thread and return the thread at once.

    The thread keeps running while the notebook does other cells. Call
    request_stop(home) to stop it. The result is in thread.result["summary"]
    (or thread.result["error"]). If a run is already alive for this home, the
    same thread is returned.
    """
    home = os.path.abspath(home or DEFAULT_HOME)
    with _LOCK:
        t = _THREADS.get(home)
        if t is not None and t.is_alive():
            return t
        holder = {}

        def work():
            try:
                holder["summary"] = run(home, cycles=cycles, hours=hours, seed=seed,
                                        checkpoint_every=checkpoint_every, progress=progress,
                                        pace=pace)
            except Exception as exc:      # a run must not die silently in a thread
                holder["error"] = "%s: %s" % (type(exc).__name__, exc)

        t = threading.Thread(target=work, name="being-runner", daemon=True)
        t.result = holder
        _THREADS[home] = t
        t.start()
        return t


def is_running(home=None):
    """True if a background run started by start() is alive in this process."""
    home = os.path.abspath(home or DEFAULT_HOME)
    t = _THREADS.get(home)
    return bool(t is not None and t.is_alive())


# ---------- Talking to a running being ----------
def send_message(home=None, text=""):
    """Leave a message for the running being.

    The message is written to inbox.txt in the home folder. The being reads it
    at the start of its next cycle. Send one message at a time and wait a few
    seconds for the reply. Returns the inbox file path.
    """
    home = os.path.abspath(home or DEFAULT_HOME)
    os.makedirs(home, exist_ok=True)
    path = os.path.join(home, "inbox.txt")
    with open(path, "a", encoding="utf-8") as f:
        f.write(str(text).strip() + "\n")
    return path


def recent_entries(home=None, n=8):
    """Return the last n diary entries (dicts, including the reply field)."""
    home = os.path.abspath(home or DEFAULT_HOME)
    path = os.path.join(home, "consciousness.log")
    if not os.path.exists(path):
        return []
    entries = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    return entries[-max(1, int(n)):]


def recent_log(home=None, n=8):
    """Return the last n diary lines as (cycle, text) pairs."""
    return [(e.get("cycle"), e.get("text"))
            for e in recent_entries(home, n)]


# ---------- Command line ----------
def main(argv=None):
    p = argparse.ArgumentParser(
        prog="python -m being.runner",
        description="Run the Digital Being for hours, save along the way, stop on the stop flag.")
    p.add_argument("--home", default=None,
                   help="home folder (default: being_run next to the being package)")
    p.add_argument("--hours", type=float, default=None, help="stop after this many hours")
    p.add_argument("--cycles", type=int, default=None, help="stop after this many cycles")
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--checkpoint-every", type=int, default=DEFAULT_CHECKPOINT_EVERY)
    p.add_argument("--pace", type=float, default=None,
                   help="seconds between cycles (default: limits pace_seconds, 2)")
    p.add_argument("--backup", action="store_true",
                   help="snapshot the home now and exit")
    p.add_argument("--restore", nargs="?", const="", default=None, metavar="SNAPSHOT",
                   help="restore the latest or named snapshot when self.json is missing or damaged")
    p.add_argument("--force", action="store_true",
                   help="with --restore: overwrite a healthy self.json")
    p.add_argument("--status", action="store_true", help="print the state on disk and exit")
    p.add_argument("--stop", action="store_true", help="turn the stop flag on and exit")
    p.add_argument("--clear-stop", action="store_true", help="turn the stop flag off and exit")
    p.add_argument("--quiet", action="store_true", help="no progress lines")
    p.add_argument("--send", metavar="TEXT", default=None,
                   help="leave a message for the running being and exit")
    p.add_argument("--replies", nargs="?", const=8, type=int, default=None,
                   help="print the last N diary lines (default 8) and exit")
    a = p.parse_args(argv)
    if a.stop:
        print("Stop flag on: " + request_stop(a.home))
        return 0
    if a.backup:
        path = backup_home(a.home)
        print("Snapshot: " + path if path else "No saved state yet. Nothing to back up.")
        return 0
    if a.restore is not None:
        path = restore_home(a.home, a.restore or None, force=a.force)
        if path:
            print("Restored from: " + path)
        elif Store(os.path.abspath(a.home or DEFAULT_HOME)).state_healthy():
            print("self.json is healthy. Nothing was restored. Use --force to overwrite it.")
        else:
            print("No snapshot found. Nothing was restored.")
        return 0
    if a.clear_stop:
        print("Stop flag cleared." if clear_stop(a.home) else "No stop flag was on.")
        return 0
    if a.send is not None:
        print("Message left in: " + send_message(a.home, a.send))
        return 0
    if a.replies is not None:
        for e in recent_entries(a.home, a.replies):
            print("[%d] %s" % (e.get("cycle"), e.get("text")))
            if e.get("reply"):
                print("    Reply: %s" % e["reply"])
        return 0
    if a.status:
        print(format_status(status(a.home)))
        return 0
    res = run(home=a.home, cycles=a.cycles, hours=a.hours, seed=a.seed,
              checkpoint_every=a.checkpoint_every, pace=a.pace,
              progress=None if a.quiet else _print_progress)
    if res["cycles"] == 0 and res["stop_reason"] == "stop flag":
        print("The stop flag is on. Nothing ran. (Turn it off with: python -m being.runner --clear-stop)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
