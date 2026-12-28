"""Drive sync: save the state to Google Drive every 10 cycles (Step 6).

In Google Colab, mount Drive first and set the folder in limits.json:

    from google.colab import drive
    drive.mount('/content/drive')
    "drive": {"enabled": true, "folder": "/content/drive/MyDrive/DigitalBeing", "every": 10}

With no folder and no Colab Drive mount, the copy goes to <home>/drive/.
A failed save never stops the being; the result goes to state["drive_log"].
"""
import os
import shutil

DEFAULT_EVERY = 10
DRIVE_LOG_MAX = 50
COLAB_DRIVE = "/content/drive/MyDrive"


def folder_for(store, cfg=None):
    """Where the state copy goes: the set folder, Colab Drive, or <home>/drive."""
    cfg = cfg or {}
    folder = cfg.get("folder") or ""
    if folder:
        return folder
    if os.path.isdir(COLAB_DRIVE):
        return os.path.join(COLAB_DRIVE, "DigitalBeing")
    return os.path.join(store.home, "drive")


def save_state(store, state, cfg=None):
    """Copy self.json to the Drive folder once. Never raises; returns a log entry."""
    cfg = cfg or {}
    cycle = state.get("cycle", 0)
    if not cfg.get("enabled", True):
        return {"cycle": cycle, "status": "off", "path": None}
    path = folder_for(store, cfg)
    try:
        os.makedirs(path, exist_ok=True)
        dst = os.path.join(path, "self.json")
        tmp = dst + ".tmp"
        shutil.copyfile(store.state_path, tmp)
        os.replace(tmp, dst)
        return {"cycle": cycle, "status": "saved", "path": dst}
    except Exception as exc:
        return {"cycle": cycle, "status": "failed", "path": path,
                "error": type(exc).__name__}
