from __future__ import annotations

import time
import cv2
import numpy as np

from .features import HandFeatures
from .mappings import CharacterMovementProfile


class GestureOverlay:
    """Resizable dashboard overlay.

    v5 fixes the v4 UI problem:
    - camera preview is the main area, not hidden behind giant cards,
    - no-stretch letterbox is applied inside the camera panel,
    - window is resizable; the render canvas follows the current window size,
    - guide panels move to a compact sidebar and auto-hide on small windows.
    """

    def __init__(self) -> None:
        self.last_event_label = "No attack/combo"
        self.last_keys = "-"
        self._last_event_time = time.monotonic()

    def update_event(self, label: str, keys: list[str]) -> None:
        self.last_event_label = label
        self.last_keys = "+".join(keys) if keys else "-"
        self._last_event_time = time.monotonic()

    def render(
        self,
        camera_frame: np.ndarray,
        canvas_width: int,
        canvas_height: int,
        movement_keys: list[str],
        character: CharacterMovementProfile | None,
        input_enabled: bool,
        left_features: HandFeatures | None = None,
        right_features: HandFeatures | None = None,
        fps: float | None = None,
        inference_fps: float | None = None,
        inference_ms: float | None = None,
        show_guide: bool = True,
        ui_mode: str = "compact",
    ) -> np.ndarray:
        cw = max(360, int(canvas_width))
        ch = max(240, int(canvas_height))
        canvas = np.zeros((ch, cw, 3), dtype=np.uint8)
        canvas[:] = (13, 13, 13)

        top_h = 34
        pad = 8
        ui_mode = (ui_mode or "compact").lower()
        allow_sidebar = show_guide and ui_mode != "minimal" and cw >= 840 and ch >= 420
        sidebar_w = 270 if allow_sidebar else 0

        camera_rect = (pad, top_h + pad, cw - sidebar_w - pad * 2, ch - top_h - pad * 2)
        if camera_rect[2] < 220:
            camera_rect = (pad, top_h + pad, cw - pad * 2, ch - top_h - pad * 2)
            sidebar_w = 0
            allow_sidebar = False

        self._draw_top_bar(canvas, movement_keys, character, input_enabled, fps, inference_fps, inference_ms, ui_mode)
        view_rect = self._draw_camera_panel(canvas, camera_frame, camera_rect)
        self._draw_mini_hud_on_camera(canvas, view_rect, movement_keys, left_features, right_features)

        if allow_sidebar:
            sx = cw - sidebar_w + 2
            sy = top_h + pad
            self._draw_sidebar(canvas, sx, sy, sidebar_w - pad - 2, ch - sy - pad, movement_keys, left_features, right_features)
        else:
            self._draw_bottom_hint(canvas, ch, show_guide)

        return canvas

    # Backward-compatible method kept so old imports do not break.
    def draw(self, *args, **kwargs) -> None:  # pragma: no cover - legacy API
        return None

    def _letterbox(self, img: np.ndarray, dst_w: int, dst_h: int) -> tuple[np.ndarray, tuple[int, int, int, int]]:
        h, w = img.shape[:2]
        if w <= 0 or h <= 0:
            out = np.zeros((dst_h, dst_w, 3), dtype=np.uint8)
            return out, (0, 0, dst_w, dst_h)
        scale = min(dst_w / w, dst_h / h)
        new_w = max(1, int(w * scale))
        new_h = max(1, int(h * scale))
        interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR
        resized = cv2.resize(img, (new_w, new_h), interpolation=interp)
        out = np.zeros((dst_h, dst_w, 3), dtype=np.uint8)
        x0 = (dst_w - new_w) // 2
        y0 = (dst_h - new_h) // 2
        out[y0:y0 + new_h, x0:x0 + new_w] = resized
        return out, (x0, y0, new_w, new_h)

    def _draw_camera_panel(self, canvas: np.ndarray, frame: np.ndarray, rect: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        x, y, w, h = rect
        cv2.rectangle(canvas, (x - 1, y - 1), (x + w + 1, y + h + 1), (65, 65, 65), 1)
        cv2.rectangle(canvas, (x, y), (x + w, y + h), (0, 0, 0), -1)
        fitted, inner = self._letterbox(frame, w, h)
        canvas[y:y + h, x:x + w] = fitted
        ix, iy, iw, ih = inner
        actual = (x + ix, y + iy, iw, ih)
        # Small label, not covering the user camera.
        self._pill(canvas, x + 8, y + 8, "CAMERA PREVIEW", active=True)
        if ix > 2 or iy > 2:
            self._shadow_text(canvas, "no stretch / letterbox", (x + 10, y + h - 10), 0.36, (210, 210, 210))
        return actual

    def _draw_top_bar(
        self,
        canvas: np.ndarray,
        movement_keys: list[str],
        character: CharacterMovementProfile | None,
        input_enabled: bool,
        fps: float | None,
        inference_fps: float | None,
        inference_ms: float | None,
        ui_mode: str,
    ) -> None:
        h, w = canvas.shape[:2]
        cv2.rectangle(canvas, (0, 0), (w, 34), (24, 24, 24), -1)
        char_name = character.name if character else "Unknown"
        move = "+".join(movement_keys).upper() if movement_keys else "NEUTRAL"
        input_state = "INPUT ON" if input_enabled else "DRY-RUN"
        perf = ""
        if fps is not None:
            perf += f" FPS {fps:04.1f}"
        if inference_fps is not None:
            perf += f" | AI {inference_fps:04.1f}"
        if inference_ms is not None:
            perf += f"/{inference_ms:03.0f}ms"
        text = f"Skullgirls Gesture CV v7 | {char_name} | {input_state} | MOVE {move}{perf}"
        self._shadow_text(canvas, text[:120], (10, 23), 0.48, (245, 245, 245))
        self._shadow_text(canvas, "ESC quit  i input  g landmarks  h guide  m UI  p pause-gesture", (max(10, w - 420), 23), 0.34, (190, 190, 190))

    def _draw_mini_hud_on_camera(
        self,
        canvas: np.ndarray,
        view_rect: tuple[int, int, int, int],
        movement_keys: list[str],
        left_features: HandFeatures | None,
        right_features: HandFeatures | None,
    ) -> None:
        x, y, w, h = view_rect
        if w < 180 or h < 120:
            return
        # Small D-pad bottom-left.
        d_w, d_h = 112, 96
        dx = x + 10
        dy = y + h - d_h - 10
        self._blend_rect(canvas, (dx, dy, d_w, d_h), (20, 20, 20), 0.68)
        self._draw_dpad(canvas, dx + 12, dy + 16, movement_keys, scale=0.72)
        label = left_features.movement_label if left_features else "NO LEFT HAND"
        self._shadow_text(canvas, label[:24], (dx + 8, dy + d_h - 8), 0.31, (235, 235, 235))

        # Attack/last event top-right.
        card_w, card_h = min(310, max(210, w // 3)), 78
        cx = x + w - card_w - 10
        cy = y + 10
        self._blend_rect(canvas, (cx, cy, card_w, card_h), (20, 20, 20), 0.68)
        self._draw_pose_icon(canvas, cx + 10, cy + 20, right_features)
        self._shadow_text(canvas, self.last_event_label[:30], (cx + 70, cy + 28), 0.39)
        self._shadow_text(canvas, f"KEY: {self.last_keys[:22]}", (cx + 70, cy + 53), 0.41, (235, 235, 235))

    def _draw_sidebar(
        self,
        canvas: np.ndarray,
        x: int,
        y: int,
        w: int,
        h: int,
        movement_keys: list[str],
        left_features: HandFeatures | None,
        right_features: HandFeatures | None,
    ) -> None:
        self._panel(canvas, x, y, w, h, "CONTROL DEBUG")
        cy = y + 34
        self._section_title(canvas, x + 10, cy, "LEFT HAND = MOVEMENT")
        self._draw_dpad(canvas, x + 24, cy + 18, movement_keys, scale=1.0)
        label = left_features.movement_label if left_features else "NO LEFT HAND"
        self._shadow_text(canvas, label[:30], (x + 122, cy + 48), 0.38)
        dirs = left_features.finger_directions if left_features else {}
        pose = left_features.gesture_pose if left_features else "none"
        self._shadow_text(canvas, f"Pose  : {pose}", (x + 10, cy + 112), 0.36, (220, 220, 220))
        self._shadow_text(canvas, f"Pinky : {dirs.get('pinky', 'none')}", (x + 10, cy + 132), 0.34, (215, 215, 215))
        self._shadow_text(canvas, f"Thumb : {dirs.get('thumb', 'none')}", (x + 10, cy + 150), 0.34, (215, 215, 215))
        self._shadow_text(canvas, f"Index : {dirs.get('index', 'none')}", (x + 10, cy + 168), 0.34, (215, 215, 215))

        cy += 202
        self._section_title(canvas, x + 10, cy, "RIGHT HAND = ATTACK")
        self._draw_pose_icon(canvas, x + 12, cy + 18, right_features)
        rpose = right_features.gesture_pose if right_features else "none"
        self._shadow_text(canvas, f"Pose now : {rpose}", (x + 82, cy + 36), 0.38)
        self._shadow_text(canvas, f"Last key : {self.last_keys[:18]}", (x + 82, cy + 60), 0.38)
        self._shadow_text(canvas, self.last_event_label[:32], (x + 10, cy + 90), 0.34, (220, 220, 220))

        cy += 124
        self._section_title(canvas, x + 10, cy, "TWO-HAND COMBO")
        lp = left_features.gesture_pose if left_features else "none"
        rp = right_features.gesture_pose if right_features else "none"
        self._shadow_text(canvas, f"L: {lp}   R: {rp}", (x + 10, cy + 28), 0.36)
        combos = [
            "fist+fist = Macro1",
            "gun+gun = Macro2",
            "peace+fist = Tag2",
            "3finger+fist = Tag3",
            "rock/shaka+fist = Assist",
            "open+open = disabled",
        ]
        for i, text in enumerate(combos):
            self._shadow_text(canvas, text, (x + 10, cy + 52 + i * 18), 0.32, (215, 215, 215))

    def _draw_bottom_hint(self, canvas: np.ndarray, ch: int, show_guide: bool) -> None:
        hint = "Window kecil: guide sidebar disembunyikan. Tekan h untuk guide, m untuk compact/minimal. Resize window bebas."
        if not show_guide:
            hint = "Guide OFF. Tekan h untuk munculkan debug panel."
        self._shadow_text(canvas, hint, (10, ch - 10), 0.33, (210, 210, 210))

    def _draw_dpad(self, canvas: np.ndarray, x: int, y: int, movement_keys: list[str], scale: float = 1.0) -> None:
        active = set(movement_keys)
        s = scale
        bw, bh, gap = int(42 * s), int(30 * s), int(5 * s)
        cx = x + bw + gap
        cy = y + bh + gap
        boxes = {
            "up": (cx, y, "UP"),
            "down": (cx, y + (bh + gap) * 2, "DN"),
            "left": (x, cy, "LT"),
            "right": (x + (bw + gap) * 2, cy, "RT"),
        }
        for key_name, (bx, by, label) in boxes.items():
            is_active = key_name in active
            fill = (235, 235, 235) if is_active else (58, 58, 58)
            edge = (245, 245, 245) if is_active else (120, 120, 120)
            text = (25, 25, 25) if is_active else (220, 220, 220)
            cv2.rectangle(canvas, (bx, by), (bx + bw, by + bh), fill, -1)
            cv2.rectangle(canvas, (bx, by), (bx + bw, by + bh), edge, 1)
            cv2.putText(canvas, label, (bx + int(8*s), by + int(20*s)), cv2.FONT_HERSHEY_SIMPLEX, 0.34 * s, text, max(1, int(1*s)), cv2.LINE_AA)
        cv2.circle(canvas, (cx + bw // 2, cy + bh // 2), max(5, int(8*s)), (85, 85, 85), -1)

    def _draw_pose_icon(self, canvas: np.ndarray, x: int, y: int, features: HandFeatures | None) -> None:
        pose = features.gesture_pose if features else "none"
        color = (235, 235, 235)
        cv2.circle(canvas, (x + 20, y + 28), 13, color, 2)
        if pose == "fist":
            cv2.circle(canvas, (x + 20, y + 28), 20, color, 3)
        elif pose == "peace":
            cv2.line(canvas, (x + 25, y + 20), (x + 55, y - 6), color, 3)
            cv2.line(canvas, (x + 27, y + 30), (x + 58, y + 30), color, 3)
        elif pose == "rock":
            cv2.line(canvas, (x + 25, y + 20), (x + 50, y - 8), color, 3)
            cv2.line(canvas, (x + 24, y + 38), (x + 52, y + 58), color, 3)
        elif pose == "shaka":
            cv2.line(canvas, (x + 14, y + 24), (x - 5, y + 8), color, 3)
            cv2.line(canvas, (x + 27, y + 38), (x + 58, y + 54), color, 3)
        elif pose == "finger_gun":
            cv2.line(canvas, (x + 27, y + 25), (x + 62, y + 20), color, 3)
            cv2.line(canvas, (x + 14, y + 23), (x + 26, y - 2), color, 3)
            cv2.circle(canvas, (x + 68, y + 20), 3, color, -1)
        elif pose == "open_hand":
            for i in range(5):
                cv2.line(canvas, (x + 17, y + 24), (x + 4 + i * 13, y - 4), color, 2)
        else:
            cv2.line(canvas, (x + 27, y + 22), (x + 60, y + 14), color, 3)

    def _panel(self, img: np.ndarray, x: int, y: int, w: int, h: int, title: str) -> None:
        cv2.rectangle(img, (x, y), (x + w, y + h), (24, 24, 24), -1)
        cv2.rectangle(img, (x, y), (x + w, y + h), (80, 80, 80), 1)
        cv2.rectangle(img, (x, y), (x + w, y + 26), (36, 36, 36), -1)
        self._shadow_text(img, title, (x + 10, y + 19), 0.40, (245, 245, 245))

    def _section_title(self, img: np.ndarray, x: int, y: int, title: str) -> None:
        self._shadow_text(img, title, (x, y), 0.38, (245, 245, 245))
        cv2.line(img, (x, y + 8), (x + 220, y + 8), (70, 70, 70), 1)

    def _blend_rect(self, img: np.ndarray, rect: tuple[int, int, int, int], color: tuple[int, int, int], alpha: float) -> None:
        x, y, w, h = rect
        x = max(0, x); y = max(0, y)
        w = min(w, img.shape[1] - x); h = min(h, img.shape[0] - y)
        if w <= 0 or h <= 0:
            return
        roi = img[y:y+h, x:x+w]
        overlay = np.full_like(roi, color)
        cv2.addWeighted(overlay, alpha, roi, 1 - alpha, 0, roi)
        cv2.rectangle(img, (x, y), (x + w, y + h), (110, 110, 110), 1)

    def _pill(self, img: np.ndarray, x: int, y: int, text: str, active: bool = False) -> None:
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.34, 1)
        color = (40, 40, 40) if active else (30, 30, 30)
        cv2.rectangle(img, (x, y), (x + tw + 14, y + th + 12), color, -1)
        cv2.rectangle(img, (x, y), (x + tw + 14, y + th + 12), (120, 120, 120), 1)
        self._shadow_text(img, text, (x + 7, y + th + 7), 0.34, (235, 235, 235))

    def _shadow_text(
        self,
        img: np.ndarray,
        text: str,
        org: tuple[int, int],
        scale: float = 0.48,
        color: tuple[int, int, int] = (245, 245, 245),
        thickness: int = 1,
    ) -> None:
        cv2.putText(img, text, (org[0] + 1, org[1] + 1), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), thickness + 2, cv2.LINE_AA)
        cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)
