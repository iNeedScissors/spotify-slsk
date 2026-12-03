"""Per-OS locations for state files (no third-party deps)."""
import os
import sys
from pathlib import Path

APP = "spotify-slsk"


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    path = base / APP
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_library() -> Path:
    return Path.home() / "Music"
