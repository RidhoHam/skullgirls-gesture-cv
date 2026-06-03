from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path


def launch_game(exe_path: str, focus_delay_seconds: float = 3.0) -> None:
    if not exe_path:
        print("[launcher] EXE path kosong, game tidak diluncurkan otomatis.")
        return
    path = Path(exe_path)
    if not path.exists():
        print(f"[launcher] EXE tidak ditemukan: {path}")
        return
    print(f"[launcher] Launching: {path}")
    subprocess.Popen([str(path)], cwd=str(path.parent), shell=False)
    time.sleep(max(0.0, focus_delay_seconds))


def is_windows() -> bool:
    return os.name == "nt"
