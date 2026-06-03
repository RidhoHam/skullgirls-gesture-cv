from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import time
import urllib.request

import cv2
import mediapipe as mp
import numpy as np


HAND_LANDMARKER_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/latest/hand_landmarker.task"
)

# Same topology used by MediaPipe Hands. Kept here so the new Tasks API can draw
# landmarks even when mp.solutions.drawing_utils is not available anymore.
HAND_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
)


@dataclass
class HandObservation:
    handedness: str
    score: float
    landmarks: np.ndarray  # shape: (21, 3), normalized x/y/z


def _default_model_path() -> Path:
    return Path(__file__).resolve().parents[1] / "models" / "hand_landmarker.task"


def ensure_hand_landmarker_model(model_path: str | Path | None = None) -> Path:
    """Ensure the MediaPipe Tasks hand model exists locally.

    MediaPipe 0.10.31+ removed the old `mp.solutions` API. The replacement
    HandLandmarker Tasks API requires a `.task` model bundle. We auto-download it
    on first run when possible, and show a clear manual-download message when the
    machine is offline.
    """
    path = Path(model_path) if model_path else _default_model_path()
    if path.exists() and path.stat().st_size > 0:
        return path

    path.parent.mkdir(parents=True, exist_ok=True)
    print("[mediapipe] hand_landmarker.task not found.")
    print(f"[mediapipe] Downloading model to: {path}")
    try:
        urllib.request.urlretrieve(HAND_LANDMARKER_MODEL_URL, path)
    except Exception as exc:  # pragma: no cover - depends on user internet
        raise RuntimeError(
            "MediaPipe Tasks needs the hand_landmarker.task model file.\n"
            f"Auto-download failed: {exc}\n\n"
            "Manual fix:\n"
            f"1) Download: {HAND_LANDMARKER_MODEL_URL}\n"
            f"2) Save it as: {path}\n"
            "3) Run the program again.\n\n"
            "Alternative legacy fix if you use Python 3.11/3.12:\n"
            "pip uninstall mediapipe -y\n"
            "pip install mediapipe==0.10.21\n"
        ) from exc
    return path


class MediaPipeHandTracker:
    """Hand tracker compatible with both old and new MediaPipe APIs.

    - MediaPipe <= 0.10.30: uses legacy `mp.solutions.hands`.
    - MediaPipe >= 0.10.31: uses Tasks `HandLandmarker` + `.task` model.
    """

    def __init__(
        self,
        max_num_hands: int = 2,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.65,
        min_tracking_confidence: float = 0.65,
        model_path: str | Path | None = None,
    ) -> None:
        self.mode = "tasks"
        self.hands: Any | None = None
        self.landmarker: Any | None = None
        self.mp_hands: Any | None = None
        self.mp_drawing: Any | None = None
        self.mp_styles: Any | None = None
        self._frame_index = 0
        self._last_tasks_result: Any | None = None

        # Legacy API path. Some older MediaPipe builds still expose this.
        if hasattr(mp, "solutions") and hasattr(mp.solutions, "hands"):
            self.mode = "legacy"
            self.mp_hands = mp.solutions.hands
            self.mp_drawing = mp.solutions.drawing_utils
            self.mp_styles = mp.solutions.drawing_styles
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=max_num_hands,
                model_complexity=model_complexity,
                min_detection_confidence=min_detection_confidence,
                min_tracking_confidence=min_tracking_confidence,
            )
            print("[mediapipe] Using legacy mp.solutions.hands backend.")
            return

        # Modern Tasks API path.
        model_file = ensure_hand_landmarker_model(model_path)
        BaseOptions = mp.tasks.BaseOptions
        HandLandmarker = mp.tasks.vision.HandLandmarker
        HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
        VisionRunningMode = mp.tasks.vision.RunningMode

        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(model_file)),
            running_mode=VisionRunningMode.VIDEO,
            num_hands=max_num_hands,
            min_hand_detection_confidence=min_detection_confidence,
            min_hand_presence_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self.landmarker = HandLandmarker.create_from_options(options)
        print("[mediapipe] Using modern Tasks HandLandmarker backend.")

    def process(self, frame_bgr: np.ndarray) -> tuple[list[HandObservation], Any]:
        if self.mode == "legacy":
            return self._process_legacy(frame_bgr)
        return self._process_tasks(frame_bgr)

    def _process_legacy(self, frame_bgr: np.ndarray) -> tuple[list[HandObservation], Any]:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        results = self.hands.process(frame_rgb)
        observations: list[HandObservation] = []
        if not results.multi_hand_landmarks:
            return observations, results

        for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
            label = "Unknown"
            score = 0.0
            if results.multi_handedness and i < len(results.multi_handedness):
                cls = results.multi_handedness[i].classification[0]
                label = cls.label
                score = float(cls.score)

            points = np.array([[lm.x, lm.y, lm.z] for lm in hand_landmarks.landmark], dtype=np.float32)
            observations.append(HandObservation(handedness=label, score=score, landmarks=points))
        return observations, results

    def _process_tasks(self, frame_bgr: np.ndarray) -> tuple[list[HandObservation], Any]:
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(frame_rgb))

        # VIDEO mode requires monotonically increasing timestamps in ms.
        timestamp_ms = int(time.monotonic() * 1000)
        timestamp_ms += self._frame_index
        self._frame_index += 1

        results = self.landmarker.detect_for_video(mp_image, timestamp_ms)
        self._last_tasks_result = results

        observations: list[HandObservation] = []
        hand_landmarks = getattr(results, "hand_landmarks", None) or []
        handedness = getattr(results, "handedness", None) or []

        for i, landmarks in enumerate(hand_landmarks):
            label = "Unknown"
            score = 0.0
            if i < len(handedness) and handedness[i]:
                category = handedness[i][0]
                label = getattr(category, "category_name", None) or getattr(category, "display_name", None) or "Unknown"
                score = float(getattr(category, "score", 0.0))

            points = np.array([[lm.x, lm.y, lm.z] for lm in landmarks], dtype=np.float32)
            observations.append(HandObservation(handedness=label, score=score, landmarks=points))
        return observations, results

    def draw(self, frame_bgr: np.ndarray, results: Any) -> None:
        if self.mode == "legacy":
            self._draw_legacy(frame_bgr, results)
        else:
            self._draw_tasks(frame_bgr, results)

    def _draw_legacy(self, frame_bgr: np.ndarray, results: Any) -> None:
        if not results or not results.multi_hand_landmarks:
            return
        for hand_landmarks in results.multi_hand_landmarks:
            self.mp_drawing.draw_landmarks(
                frame_bgr,
                hand_landmarks,
                self.mp_hands.HAND_CONNECTIONS,
                self.mp_styles.get_default_hand_landmarks_style(),
                self.mp_styles.get_default_hand_connections_style(),
            )

    def _draw_tasks(self, frame_bgr: np.ndarray, results: Any) -> None:
        hand_landmarks = getattr(results, "hand_landmarks", None) or []
        if not hand_landmarks:
            return
        h, w = frame_bgr.shape[:2]
        for landmarks in hand_landmarks:
            pts = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
            for a, b in HAND_CONNECTIONS:
                if a < len(pts) and b < len(pts):
                    cv2.line(frame_bgr, pts[a], pts[b], (80, 220, 80), 2, cv2.LINE_AA)
            for x, y in pts:
                cv2.circle(frame_bgr, (x, y), 3, (40, 40, 255), -1, cv2.LINE_AA)

    def close(self) -> None:
        if self.mode == "legacy" and self.hands is not None:
            self.hands.close()
        if self.mode == "tasks" and self.landmarker is not None:
            self.landmarker.close()
