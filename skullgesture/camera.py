from __future__ import annotations

import platform
import threading
import time
import cv2


class CameraStream:
    """Low-latency threaded webcam wrapper.

    v4 changes:
    - threaded latest-frame reader to reduce perceived stutter,
    - MJPG request on Windows webcams where supported,
    - smaller defaults should be set from config/main.
    """

    def __init__(
        self,
        camera_index: int = 0,
        mirror: bool = True,
        width: int = 480,
        height: int = 270,
        fps: int = 30,
        threaded: bool = True,
    ):
        self.camera_index = camera_index
        self.mirror = mirror
        self.width = width
        self.height = height
        self.fps = fps
        self.threaded = threaded
        self._lock = threading.Lock()
        self._stopped = False
        self._latest_ok = False
        self._latest_frame = None

        backend = cv2.CAP_DSHOW if platform.system().lower().startswith("win") else 0
        self.cap = cv2.VideoCapture(camera_index, backend)
        # MJPG often prevents stretched/laggy USB camera modes on Windows.
        if platform.system().lower().startswith("win"):
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS, fps)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if threaded:
            self._thread = threading.Thread(target=self._reader_loop, daemon=True)
            self._thread.start()
        else:
            self._thread = None

    def _reader_loop(self) -> None:
        while not self._stopped:
            ok, frame = self.cap.read()
            if ok and self.mirror:
                frame = cv2.flip(frame, 1)
            with self._lock:
                self._latest_ok = ok
                self._latest_frame = frame
            if not ok:
                time.sleep(0.005)

    def read(self):
        if not self.threaded:
            ok, frame = self.cap.read()
            if ok and self.mirror:
                frame = cv2.flip(frame, 1)
            return ok, frame

        with self._lock:
            ok = self._latest_ok
            frame = None if self._latest_frame is None else self._latest_frame.copy()
        return ok, frame

    def release(self) -> None:
        self._stopped = True
        if self._thread is not None:
            self._thread.join(timeout=0.5)
        self.cap.release()
