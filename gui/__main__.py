"""`python3 -m gui` veya PyInstaller giriş noktası."""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ is None and not getattr(sys, "frozen", False):
    repo_root = str(Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)

from gui.app import main

if __name__ == "__main__":
    main()
