"""Collect hand landmark samples for custom static gesture training.

Usage:
    python tools/collect_static_gestures.py --label finger_gun --samples 300
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
import numpy as np

from skullgesture.camera import CameraStream
from skullgesture.hand_tracker import MediaPipeHandTracker

DATASET_PATH = Path("data/static_gestures.csv")


def normalize_landmarks(points: np.ndarray) -> np.ndarray:
    wrist = points[0].copy()
    normalized = points - wrist
    scale = np.linalg.norm(normalized[9, :2]) + 1e-6
    normalized = normalized / scale
    return normalized.reshape(-1)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    parser.add_argument("--samples", type=int, default=300)
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()

    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    camera = CameraStream(args.camera, mirror=True)
    tracker = MediaPipeHandTracker(max_num_hands=1)
    collected = 0

    with DATASET_PATH.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        while collected < args.samples:
            ok, frame = camera.read()
            if not ok:
                break
            obs, results = tracker.process(frame)
            tracker.draw(frame, results)
            cv2.putText(frame, f"Label: {args.label} | {collected}/{args.samples}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255,255,255), 2)
            cv2.imshow("Collect Static Gestures", frame)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:
                break
            if obs:
                row = [args.label] + normalize_landmarks(obs[0].landmarks).tolist()
                writer.writerow(row)
                collected += 1

    tracker.close()
    camera.release()
    cv2.destroyAllWindows()
    print(f"Saved {collected} samples to {DATASET_PATH}")


if __name__ == "__main__":
    main()
