"""Fence and bookkeeping: state file, backups, log, STOP, limits.

Elements 2 (state store), 5 (log), 23 (limits), 24 (backups), 25 (kill switch).
Phase 0 adds full-home snapshots (daily and on demand) and a restore step.
"""
import json
import os
import shutil
import time

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
LIMITS_TEMPLATE = os.path.join(PACKAGE_DIR, "limits.json")
BACKUP_KEEP = 10
SNAPSHOT_DIR = "snapshots"
SNAPSHOT_KEEP = 14
SNAPSHOT_ITEMS = (
    "self.json", "consciousness.log", "limits.json", "inbox.txt", "STOP",
    "checkpoints.jsonl", "runner_sessions.jsonl", "backups", "sandbox", "drive",
)
LATEST_FILE = "LATEST.txt"


class Store:
    def __init__(self, home):
        self.home = os.path.abspath(home)
        self.state_path = os.path.join(self.home, "self.json")
        self.log_path = os.path.join(self.home, "consciousness.log")
        self.backup_dir = os.path.join(self.home, "backups")
        self.snapshot_dir = os.path.join(self.home, SNAPSHOT_DIR)
        self.sandbox = os.path.join(self.home, "sandbox")
        self.limits_path = os.path.join(self.home, "limits.json")
        self.stop_path = os.path.join(self.home, "STOP")
        self.inbox_path = os.path.join(self.home, "inbox.txt")
        for p in (self.home, self.backup_dir, self.sandbox,
                  os.path.join(self.sandbox, "tasks"),
                  os.path.join(self.sandbox, "answers")):
            os.makedirs(p, exist_ok=True)
        if not os.path.exists(self.limits_path):
            shutil.copyfile(LIMITS_TEMPLATE, self.limits_path)

    def limits(self):
        with open(self.limits_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def stop_requested(self):
        return os.path.exists(self.stop_path) or bool(self.limits().get("stop", False))

    def load(self):
        if not os.path.exists(self.state_path):
            return None
        with open(self.state_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save(self, state):
        # backup the previous good state, then write atomically
        if os.path.exists(self.state_path):
            old = self.load() or {}
            cycle = old.get("cycle", 0) if isinstance(old, dict) else 0
            shutil.copyfile(self.state_path,
                            os.path.join(self.backup_dir, "self.%06d.json" % cycle))
            self._trim_backups()
        tmp = self.state_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=1, ensure_ascii=False)
        os.replace(tmp, self.state_path)

    def _trim_backups(self):
        names = os.listdir(self.backup_dir)
        def cycle_of_name(name):
            if name.startswith("self.") and name.endswith(".json"):
                try:
                    return int(name[len("self."):-len(".json")])
                except ValueError:
                    pass
            return -1
        names.sort(key=lambda n: (cycle_of_name(n), n))
        for n in names[:-BACKUP_KEEP]:
            os.remove(os.path.join(self.backup_dir, n))

    def append_log(self, entry):
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def log_lines(self):
        if not os.path.exists(self.log_path):
            return []
        with open(self.log_path, "r", encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]

    # ---------- Phase 0: snapshots and restore ----------
    def list_snapshots(self):
        """Full-home snapshots, oldest first."""
        if not os.path.isdir(self.snapshot_dir):
            return []
        out = []
        for name in os.listdir(self.snapshot_dir):
            path = os.path.join(self.snapshot_dir, name)
            if os.path.isdir(path) and not name.endswith(".tmp"):
                out.append(path)
        out.sort(key=lambda p: (os.path.getmtime(p), os.path.basename(p)))
        return out

    def snapshot(self, label=None, keep=SNAPSHOT_KEEP, latest=True):
        """Copy the whole home (state, log, limits, sandbox, backups) to snapshots/.

        Returns the snapshot path, or None when there is no saved state yet.
        Survival of a cut: build the copy in a .tmp folder, then swap it in.
        """
        if not os.path.exists(self.state_path):
            return None
        label = label or time.strftime("%Y%m%d-%H%M%S")
        os.makedirs(self.snapshot_dir, exist_ok=True)
        dst = os.path.join(self.snapshot_dir, label)
        tmp = dst + ".tmp"
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        for item in SNAPSHOT_ITEMS:
            src = os.path.join(self.home, item)
            target = os.path.join(tmp, item)
            if os.path.isfile(src):
                shutil.copyfile(src, target)
            elif os.path.isdir(src) and item != "snapshots":
                shutil.copytree(src, target)
        old = dst + ".old"
        if os.path.isdir(old):
            shutil.rmtree(old)
        if os.path.isdir(dst):
            os.replace(dst, old)
        os.replace(tmp, dst)
        if os.path.isdir(old):
            shutil.rmtree(old)
        if latest:
            with open(os.path.join(self.snapshot_dir, LATEST_FILE), "w", encoding="utf-8") as f:
                f.write(label + "\n")
        snaps = self.list_snapshots()
        for path in snaps[:-max(1, keep)]:
            shutil.rmtree(path, ignore_errors=True)
        return dst

    def latest_snapshot(self):
        """Path of the last snapshot, or None."""
        marker = os.path.join(self.snapshot_dir, LATEST_FILE)
        if os.path.exists(marker):
            try:
                with open(marker, "r", encoding="utf-8") as f:
                    name = f.read().strip()
                path = os.path.join(self.snapshot_dir, name)
                if os.path.isdir(path):
                    return path
            except OSError:
                pass
        snaps = self.list_snapshots()
        return snaps[-1] if snaps else None

    def state_healthy(self):
        """True when self.json exists and holds a JSON object."""
        if not os.path.exists(self.state_path):
            return False
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return False
        return isinstance(data, dict) and "cycle" in data and "drives" in data

    def restore_if_needed(self):
        """Restore the newest readable state when self.json is missing or damaged.

        A healthy live state is never overwritten. If the newest readable
        per-cycle backup is newer than the latest snapshot, copy only that
        state back and keep the newer diary and backups. Otherwise restore the
        latest snapshot. Returns the backup or snapshot path used, or None.
        """
        if self.state_healthy():
            return None

        def cycle_of(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict) or "drives" not in data:
                    return -1
                return int(data.get("cycle", -1))
            except (OSError, ValueError, TypeError, KeyError):
                return -1

        backups = [os.path.join(self.backup_dir, n)
                   for n in os.listdir(self.backup_dir)]
        backups = [p for p in backups if os.path.isfile(p)]
        best = max(backups, key=cycle_of, default=None)
        snap = self.latest_snapshot()
        snap_cycle = cycle_of(os.path.join(snap, "self.json")) if snap else -1
        if best and cycle_of(best) > snap_cycle:
            # newer than any snapshot: replace only self.json, keep the diary
            if os.path.exists(self.state_path):
                os.replace(self.state_path, self.state_path + ".damaged")
            tmp = self.state_path + ".restore.tmp"
            shutil.copyfile(best, tmp)
            os.replace(tmp, self.state_path)
            return best
        return self.restore() if snap and snap_cycle >= 0 else None

    def restore(self, snapshot=None, force=False):
        """Restore a snapshot into this home. Default: the latest one.

        A healthy live state is kept unless force is True. Before a restore
        replaces any existing state file, snapshot it as before-restore-*.
        Returns the snapshot path used, or None if no restore happened.
        """
        if self.state_healthy() and not force:
            return None
        src = snapshot or self.latest_snapshot()
        if not src:
            return None
        if not os.path.isabs(src):
            src = os.path.join(self.snapshot_dir, src)
        if not os.path.isdir(src) or not os.path.exists(os.path.join(src, "self.json")):
            return None
        if os.path.exists(self.state_path):
            # keep a copy of the old home, but do not make it the newest snapshot
            self.snapshot(label="before-restore-" + time.strftime("%Y%m%d-%H%M%S"),
                          latest=False)
        for item in SNAPSHOT_ITEMS:
            s = os.path.join(src, item)
            d = os.path.join(self.home, item)
            if os.path.isfile(s):
                tmp = d + ".restore.tmp"
                shutil.copyfile(s, tmp)
                os.replace(tmp, d)
            elif os.path.isdir(s):
                if os.path.isdir(d):
                    shutil.rmtree(d)
                shutil.copytree(s, d)
        return src
