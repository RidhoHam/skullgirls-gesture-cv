from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from skullgesture.hand_tracker import ensure_hand_landmarker_model  # noqa: E402


if __name__ == "__main__":
    path = ensure_hand_landmarker_model()
    print(f"Model ready: {path}")
