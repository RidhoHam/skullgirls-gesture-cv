from __future__ import annotations

import threading
import time
from typing import Any

import cv2
import numpy as np

from .hand_tracker import HandObservation, MediaPipeHandTracker


class AsyncHandTracker:
    """Run MediaPipe inference on a worker thread so the camera preview stays smooth.

    The old v4 loop blocked the UI while MediaPipe was processing. On slower laptops
    that makes the camera preview look broken/patah-patah. This class keeps only the
    newest frame and drops stale frames, which is usually what we want for real-time
    gesture control.
    """

    def __init__(
        self,
        tracker: MediaPipeHandTracker,
        inference_width: int = 320,
        inference_height: int = 180,
    ) -> None:
        self.tracker = tracker
        self.inference_width = max(160, int(inference_width))
        self.inference_height = max(90, int(inference_height))
        self._lock = threading.Lock()
        self._pending_frame: np.ndarray | None = None
        self._has_pending = threading.Event()
        self._stopped = threading.Event()
        self._latest_observations: list[HandObservation] = []
        self._latest_results: Any | None = None
        self._latest_inference_fps = 0.0
        self._latest_latency_ms = 0.0
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def submit(self, frame_bgr: np.ndarray) -> None:
        # Keep only newest frame. Copying here is intentional because OpenCV frames
        # are reused/modified by the main UI loop.
        with self._lock:
            self._pending_frame = frame_bgr.copy()
            self._has_pending.set()

    def get_latest(self) -> tuple[list[HandObservation], Any | None, float, float]:
        with self._lock:
            return (
                list(self._latest_observations),
                self._latest_results,
                float(self._latest_inference_fps),
                float(self._latest_latency_ms),
            )

    def draw(self, frame_bgr: np.ndarray, results: Any | None) -> None:
        if results is not None:
            self.tracker.draw(frame_bgr, results)

    def _loop(self) -> None:
        while not self._stopped.is_set():
            self._has_pending.wait(timeout=0.05)
            if self._stopped.is_set():
                break

            with self._lock:
                frame = self._pending_frame
                self._pending_frame = None
                self._has_pending.clear()

            if frame is None:
                continue

            # Downscale only for inference. MediaPipe landmarks are normalized, so
            # the coordinates still map to the original camera frame if aspect ratio
            # is preserved. The resize uses same aspect defaults in config.
            infer_frame = cv2.resize(
                frame,
                (self.inference_width, self.inference_height),
                interpolation=cv2.INTER_AREA,
            )
            started = time.monotonic()
            try:
                observations, results = self.tracker.process(infer_frame)
            except Exception as exc:  # keep UI alive and show error in terminal
                print(f"[async-tracker] inference error: {exc}")
                observations, results = [], None
            dt = max(1e-6, time.monotonic() - started)
            fps = 1.0 / dt
            latency_ms = dt * 1000.0
            with self._lock:
                self._latest_observations = observations
                self._latest_results = results
                self._latest_inference_fps = 0.85 * self._latest_inference_fps + 0.15 * fps if self._latest_inference_fps else fps
                self._latest_latency_ms = 0.85 * self._latest_latency_ms + 0.15 * latency_ms if self._latest_latency_ms else latency_ms

    def close(self) -> None:
        self._stopped.set()
        self._has_pending.set()
        self._thread.join(timeout=1.0)
        self.tracker.close()
