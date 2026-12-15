"""Delegate project contributions to the installed local blueprint template."""
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
CENTER_FILE = Path.home() / ".config" / "ue-blueprint-template" / "center"
DEFAULT = "D:/Codex/UE_Blueprint_Template"


def center():
    """Environment variable first, then the machine-local file, then the default."""
    if os.environ.get("UE_BLUEPRINT_TEMPLATE"):
        return Path(os.environ["UE_BLUEPRINT_TEMPLATE"])
    try:
        lines = CENTER_FILE.read_text("utf-8-sig").splitlines()
    except OSError:
        return Path(DEFAULT)
    first = lines[0].strip() if lines else ""
    return Path(first) if first else Path(DEFAULT)


TARGET = center()


def main():
    if sys.version_info < (3, 11):
        sys.exit("Python 3.11+ required")
    modes = ("--pull-dry-run", "--pull", "--dry-run", "--prepare", "--publish", "--help")
    if len(sys.argv) > 2 or sys.argv[1:] and sys.argv[1] not in modes:
        sys.exit("Usage: sync.py [" + " | ".join(modes) + "]")
    engine = TARGET / "publisher.py"
    if not TARGET.is_absolute() or not engine.is_file():
        sys.exit("Central publisher unavailable. Check UE_BLUEPRINT_TEMPLATE and the local template installation.")
    return subprocess.call([sys.executable, "-I", "-B", "-X", "utf8", str(engine),
                            "--project", str(PROJECT), *sys.argv[1:]])


if __name__ == "__main__":
    sys.exit(main())
