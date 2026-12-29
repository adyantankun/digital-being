"""Fence and bookkeeping: state file, backups, log, STOP, limits.

Elements 2 (state store), 5 (log), 23 (limits), 24 (backups), 25 (kill switch).
"""
import json
import os
import shutil

PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))
LIMITS_TEMPLATE = os.path.join(PACKAGE_DIR, "limits.json")
BACKUP_KEEP = 10


class Store:
    def __init__(self, home):
        self.home = os.path.abspath(home)
        self.state_path = os.path.join(self.home, "self.json")
        self.log_path = os.path.join(self.home, "consciousness.log")
        self.backup_dir = os.path.join(self.home, "backups")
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
        names = sorted(os.listdir(self.backup_dir))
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
