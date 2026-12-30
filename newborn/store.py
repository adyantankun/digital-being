"""His home: atomic saves, backups, snapshots, restore and the STOP file.

Writes only inside his home folder. Backups keep the last 10 states.
Snapshots keep the state, choices.log and backups. Restore never replaces
newer state with older state.
"""
import json
import os
import shutil
import time

STATE_FILE = "self.json"
CHOICES_LOG = "choices.log"
STOP_FILE = "STOP"
BACKUP_DIR = "backups"
SNAPSHOT_DIR = "snapshots"
LATEST_FILE = "LATEST.txt"
BACKUP_KEEP = 10
SNAPSHOT_KEEP =14
STATE_KEYS = ("moment", "mind", "world")


def _iso(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t))


def _read_state(path):
    """Return the state dict, or None if the file is missing or damaged."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or any(k not in data for k in STATE_KEYS):
        return None
    if not isinstance(data.get("moment"), int):
        return None
    return data


def _atomic_write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _atomic_copy(src, dst):
    tmp = dst + ".tmp"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)


def _line_count(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return sum(1 for line in f if line.strip())
    except OSError:
        return 0


class Store:
    def __init__(self, home):
        self.home = os.path.abspath(home)
        self.state_path = os.path.join(self.home, STATE_FILE)
        self.choices_path = os.path.join(self.home, CHOICES_LOG)
        self.stop_path = os.path.join(self.home, STOP_FILE)
        self.backup_dir = os.path.join(self.home, BACKUP_DIR)
        self.snapshot_dir = os.path.join(self.home, SNAPSHOT_DIR)
        os.makedirs(self.home, exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)

    # ---------- STOP ----------
    def stop_requested(self):
        return os.path.exists(self.stop_path)

    def request_stop(self):
        os.makedirs(self.home, exist_ok=True)
        with open(self.stop_path, "w", encoding="utf-8") as f:
            f.write("stop\n")
        return self.stop_path

    def clear_stop(self):
        if os.path.exists(self.stop_path):
            os.remove(self.stop_path)
            return True
        return False

    # ---------- state ----------
    def load_healthy(self):
        return _read_state(self.state_path)

    def state_healthy(self):
        return self.load_healthy() is not None

    def save(self, state):
        """Back up the previous good state, then write the new one atomically."""
        old = self.load_healthy()
        if old is not None:
            shutil.copyfile(self.state_path,
                            os.path.join(self.backup_dir,
                                         "self.%06d.json" % old["moment"]))
            self._trim_backups()
        _atomic_write_json(self.state_path, state)

    def backups(self):
        """Readable backups, oldest (lowest moment) first: [(moment, path)]."""
        out = []
        if not os.path.isdir(self.backup_dir):
            return out
        for name in os.listdir(self.backup_dir):
            path = os.path.join(self.backup_dir, name)
            if not (name.startswith("self.") and name.endswith(".json")):
                continue
            data = _read_state(path)
            if data is not None:
                out.append((data["moment"], path))
        out.sort(key=lambda mp: (mp[0], mp[1]))
        return out

    def _trim_backups(self):
        good = self.backups()
        for _, path in good[:-BACKUP_KEEP]:
            try:
                os.remove(path)
            except OSError:
                pass

    # ---------- choices.log ----------
    def append_choice(self, entry):
        with open(self.choices_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def read_choices(self, n=None):
        if not os.path.exists(self.choices_path):
            return []
        out = []
        with open(self.choices_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
        if n is not None:
            return out[-max(0, int(n)):]
        return out

    # ---------- snapshots ----------
    def list_snapshots(self):
        if not os.path.isdir(self.snapshot_dir):
            return []
        out = []
        for name in sorted(os.listdir(self.snapshot_dir)):
            path = os.path.join(self.snapshot_dir, name)
            if name in (LATEST_FILE,) or name.endswith(".tmp") or name.endswith(".old"):
                continue
            if os.path.isdir(path) and _read_state(os.path.join(path, STATE_FILE)):
                out.append(path)
        return out

    def latest_snapshot(self):
        marker = os.path.join(self.snapshot_dir, LATEST_FILE)
        if os.path.exists(marker):
            try:
                with open(marker, "r", encoding="utf-8") as f:
                    name = f.read().strip()
                path = os.path.join(self.snapshot_dir, name)
                if os.path.isdir(path) and _read_state(os.path.join(path, STATE_FILE)):
                    return path
            except OSError:
                pass
        snaps = self.list_snapshots()
        return snaps[-1] if snaps else None

    def snapshot(self, label=None, keep=SNAPSHOT_KEEP, latest=True):
        """Copy state, choices.log and backups into snapshots/<label>."""
        if not self.state_healthy():
            return None
        label = label or time.strftime("%Y%m%d-%H%M%S")
        os.makedirs(self.snapshot_dir, exist_ok=True)
        dst = os.path.join(self.snapshot_dir, label)
        n = 1
        while os.path.exists(dst):
            n += 1
            dst = os.path.join(self.snapshot_dir, "%s-%d" % (label, n))
        label = os.path.basename(dst)
        tmp = dst + ".tmp"
        if os.path.isdir(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        _atomic_copy(self.state_path, os.path.join(tmp, STATE_FILE))
        if os.path.exists(self.choices_path):
            _atomic_copy(self.choices_path, os.path.join(tmp, CHOICES_LOG))
        if os.path.isdir(self.backup_dir):
            shutil.copytree(self.backup_dir, os.path.join(tmp, BACKUP_DIR))
        os.replace(tmp, dst)
        if latest:
            with open(os.path.join(self.snapshot_dir, LATEST_FILE), "w",
                      encoding="utf-8") as f:
                f.write(label + "\n")
        snaps = self.list_snapshots()
        for path in snaps[:-max(1, keep)]:
            shutil.rmtree(path, ignore_errors=True)
        return dst

    # ---------- restore ----------
    def restore_if_needed(self):
        """Restore only when self.json is missing or damaged.

        Picks the newer of the best backup and the latest snapshot.
        A healthy self.json is never touched. Returns the source path or None.
        """
        if self.state_healthy():
            return None
        best_moment, best_path = -1, None
        for moment, path in self.backups():
            if moment > best_moment:
                best_moment, best_path = moment, path
        snap = self.latest_snapshot()
        if snap:
            data = _read_state(os.path.join(snap, STATE_FILE))
            if data is not None and data["moment"] > best_moment:
                best_moment, best_path = data["moment"], snap
        if best_path is None:
            return None
        if os.path.exists(self.state_path):
            os.replace(self.state_path, self.state_path + ".damaged")
        src_state = os.path.join(best_path, STATE_FILE) \
            if os.path.isdir(best_path) else best_path
        _atomic_copy(src_state, self.state_path)
        if os.path.isdir(best_path):
            src_choices = os.path.join(best_path, CHOICES_LOG)
            if os.path.exists(src_choices) and \
                    _line_count(src_choices) > _line_count(self.choices_path):
                _atomic_copy(src_choices, self.choices_path)
        return best_path

    def restore(self, snapshot=None):
        """Restore a snapshot (default: latest). Never replaces newer state."""
        live = self.load_healthy()
        if snapshot is None:
            src = self.latest_snapshot()
        else:
            src = snapshot if os.path.isabs(snapshot) else \
                os.path.join(self.snapshot_dir, snapshot)
        if not src or not os.path.isdir(src):
            return None
        data = _read_state(os.path.join(src, STATE_FILE))
        if data is None:
            return None
        if live is not None and live["moment"] >= data["moment"]:
            return None                      # live state is the same or newer
        if os.path.exists(self.state_path):
            # keep a copy of the old home, but do not make it the newest snapshot
            if live is not None:
                self.snapshot(label="before-restore-" +
                              time.strftime("%Y%m%d-%H%M%S"), latest=False)
            else:
                os.replace(self.state_path, self.state_path + ".damaged")
        _atomic_copy(os.path.join(src, STATE_FILE), self.state_path)
        src_choices = os.path.join(src, CHOICES_LOG)
        live_choices = self.choices_path
        if os.path.exists(src_choices) and \
                _line_count(src_choices) > _line_count(live_choices):
            _atomic_copy(src_choices, live_choices)
        return src
