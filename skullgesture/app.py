from __future__ import annotations

import time
import cv2
import numpy as np

from .async_tracker import AsyncHandTracker
from .camera import CameraStream
from .config import AppConfig
from .event_smoother import TemporalSmoother
from .features import extract_features
from .gesture_rules import GestureInterpreter
from .hand_tracker import HandObservation, MediaPipeHandTracker
from .input_sender import GameInputSender
from .mappings import CHARACTER_MOVEMENT_PROFILES
from .overlay import GestureOverlay


def _normalize_handedness(label: str, swap: bool) -> str:
    if not swap:
        return label
    if label == "Left":
        return "Right"
    if label == "Right":
        return "Left"
    return label


def _pick_hand(observations: list[HandObservation], target: str, swap: bool) -> HandObservation | None:
    candidates = [obs for obs in observations if _normalize_handedness(obs.handedness, swap) == target]
    if not candidates:
        return None
    return max(candidates, key=lambda x: x.score)


def _safe_window_size(window_name: str, fallback_w: int, fallback_h: int) -> tuple[int, int]:
    """Read current OpenCV window content size.

    This lets the user resize the window manually while we redraw a canvas that
    matches that size. If OpenCV returns a bogus value, keep the configured size.
    """
    try:
        _x, _y, w, h = cv2.getWindowImageRect(window_name)
        if w >= 320 and h >= 220:
            return int(w), int(h)
    except Exception:
        pass
    return fallback_w, fallback_h


def run_app(config: AppConfig) -> None:
    rt = config.data["runtime"]
    camera = CameraStream(
        camera_index=int(rt["camera_index"]),
        mirror=bool(rt["mirror_camera"]),
        width=int(rt.get("camera_width", 640)),
        height=int(rt.get("camera_height", 360)),
        fps=int(rt.get("camera_fps", 30)),
        threaded=bool(rt.get("threaded_camera", True)),
    )
    base_tracker = MediaPipeHandTracker(
        max_num_hands=int(rt.get("max_num_hands", 2)),
        model_complexity=int(rt.get("model_complexity", 0)),
        min_detection_confidence=float(rt.get("min_detection_confidence", 0.60)),
        min_tracking_confidence=float(rt.get("min_tracking_confidence", 0.60)),
    )
    async_enabled = bool(rt.get("async_inference", True))
    async_tracker: AsyncHandTracker | None = None
    if async_enabled:
        async_tracker = AsyncHandTracker(
            base_tracker,
            inference_width=int(rt.get("inference_width", 320)),
            inference_height=int(rt.get("inference_height", 180)),
        )
        tracker = async_tracker
    else:
        tracker = base_tracker

    interpreter = GestureInterpreter(
        deadzone=float(rt["deadzone"]),
        two_hand_hold_threshold=float(rt.get("two_hand_hold_seconds", 0.35)),
        pause_hold_threshold=float(rt.get("pause_hold_seconds", 1.20)),
        enable_pause_gesture=bool(rt.get("enable_pause_gesture", False)),
    )
    smoother = TemporalSmoother(cooldown_seconds=float(rt["gesture_cooldown_seconds"]))
    sender = GameInputSender(config.keys, enabled=bool(rt["input_enabled"]))
    overlay = GestureOverlay()

    character_name = str(rt.get("character", "Filia"))
    character_profile = CHARACTER_MOVEMENT_PROFILES.get(character_name, CHARACTER_MOVEMENT_PROFILES.get("Filia"))
    swap = bool(rt.get("swap_handedness_when_mirrored", True)) and bool(rt.get("mirror_camera", True))
    show_landmarks = bool(rt.get("show_landmarks", False))
    show_guide = bool(rt.get("show_movement_guide", True))
    process_every = max(1, int(rt.get("process_every_n_frames", 2)))
    target_window_w = int(rt.get("window_width", 960))
    target_window_h = int(rt.get("window_height", 540))
    ui_mode = str(rt.get("ui_mode", "compact"))
    window_name = "Skullgirls Gesture CV - v7 no pause spam"

    prev_centers: dict[str, tuple[float, float] | None] = {"Left": None, "Right": None}
    input_enabled = bool(rt["input_enabled"])
    frame_i = 0
    observations: list[HandObservation] = []
    results = None
    fps = 0.0
    inference_fps = 0.0
    inference_ms = 0.0
    last_time = time.monotonic()

    print("\n[app] Running Skullgirls Gesture CV v7 no-pause-spam UI")
    print("[app] Press ESC to quit. Press 'i' to toggle keyboard injection.")
    print("[app] Press 'g' to toggle landmarks. Press 'h' to toggle guide sidebar. Press 'm' for minimal/compact UI.")
    print("[app] Press 'p' to toggle BOTH OPEN HANDS pause gesture. Default OFF to avoid pause spam.")
    print("[app] Window is resizable. Drag the window corner; the camera preview will stay no-stretch/letterboxed.")
    print("[app] Left-hand movement: pinky=Left, thumb=Right, index up/down=Up/Down.")
    print("[app] Two-hand chords are enabled for macro/tag/assist. Both-open pause is optional and OFF by default.")
    print(f"[app] Character profile: {character_profile.name if character_profile else character_name}")
    print(f"[app] Camera request: {int(rt.get('camera_width', 640))}x{int(rt.get('camera_height', 360))} @ {int(rt.get('camera_fps', 30))}fps")
    print(f"[app] Inference: {'async' if async_enabled else 'sync'} | {int(rt.get('inference_width', 320))}x{int(rt.get('inference_height', 180))} | submit every {process_every} frame(s)")
    print(f"[app] Start window: {target_window_w}x{target_window_h} | UI: {ui_mode}")
    print(f"[app] Input enabled: {input_enabled}")
    print(f"[app] Both-open pause gesture: {interpreter.enable_pause_gesture}")

    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, target_window_w, target_window_h)

    try:
        while True:
            ok, frame = camera.read()
            if not ok or frame is None:
                # Show a visible window instead of silently sleeping forever.
                placeholder_w, placeholder_h = target_window_w, target_window_h
                blank = np.zeros((placeholder_h, placeholder_w, 3), dtype=np.uint8)
                cv2.putText(blank, "No camera frame. Try --camera 1 or close other camera apps.", (24, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (240, 240, 240), 2, cv2.LINE_AA)
                cv2.imshow(window_name, blank)
                if (cv2.waitKey(30) & 0xFF) == 27:
                    break
                continue

            # Submit latest frame to async inference without blocking the preview.
            if async_tracker is not None:
                if frame_i % process_every == 0:
                    async_tracker.submit(frame)
                observations, results, inference_fps, inference_ms = async_tracker.get_latest()
            else:
                if frame_i % process_every == 0:
                    infer_start = time.monotonic()
                    observations, results = base_tracker.process(frame)
                    infer_dt = max(1e-6, time.monotonic() - infer_start)
                    inference_fps = 0.90 * inference_fps + 0.10 * (1.0 / infer_dt) if inference_fps else (1.0 / infer_dt)
                    inference_ms = 0.90 * inference_ms + 0.10 * (infer_dt * 1000.0) if inference_ms else (infer_dt * 1000.0)
            frame_i += 1

            if show_landmarks and results is not None:
                if async_tracker is not None:
                    async_tracker.draw(frame, results)
                else:
                    base_tracker.draw(frame, results)

            left_obs = _pick_hand(observations, "Left", swap)
            right_obs = _pick_hand(observations, "Right", swap)

            left_features = None
            right_features = None
            if left_obs is not None:
                left_features = extract_features(left_obs.landmarks, prev_centers["Left"], float(rt["deadzone"]))
                prev_centers["Left"] = left_features.center
            else:
                prev_centers["Left"] = None

            if right_obs is not None:
                right_features = extract_features(right_obs.landmarks, prev_centers["Right"], float(rt["deadzone"]))
                prev_centers["Right"] = right_features.center
            else:
                prev_centers["Right"] = None

            movement_keys = interpreter.movement_keys_from_left(left_features)
            sender.enabled = input_enabled
            sender.update_holds(movement_keys)

            event = interpreter.event_from_two_hands(left_features, right_features)
            if event is None:
                event = interpreter.event_from_right(right_features)

            if event and smoother.can_emit(event.action_id):
                resolved_keys = sender.resolve(event.keys)
                overlay.update_event(event.gesture_name, resolved_keys)
                if event.mode == "tap":
                    sender.tap(event.keys)

            now = time.monotonic()
            dt = max(1e-6, now - last_time)
            fps = 0.90 * fps + 0.10 * (1.0 / dt) if fps else (1.0 / dt)
            last_time = now

            current_w, current_h = _safe_window_size(window_name, target_window_w, target_window_h)
            target_window_w, target_window_h = current_w, current_h
            display = overlay.render(
                frame,
                current_w,
                current_h,
                sender.resolve(movement_keys),
                character_profile,
                input_enabled,
                left_features=left_features,
                right_features=right_features,
                fps=fps,
                inference_fps=inference_fps,
                inference_ms=inference_ms,
                show_guide=show_guide,
                ui_mode=ui_mode,
            )
            cv2.imshow(window_name, display)
            key = cv2.waitKey(1) & 0xFF
            if key == 27:  # ESC
                break
            if key == ord("i"):
                input_enabled = not input_enabled
                print(f"[app] Input enabled: {input_enabled}")
            if key == ord("g"):
                show_landmarks = not show_landmarks
                print(f"[app] Landmarks visible: {show_landmarks}")
            if key == ord("h"):
                show_guide = not show_guide
                print(f"[app] Movement guide visible: {show_guide}")
            if key == ord("m"):
                ui_mode = "minimal" if ui_mode != "minimal" else "compact"
                print(f"[app] UI mode: {ui_mode}")
            if key == ord("p"):
                interpreter.enable_pause_gesture = not interpreter.enable_pause_gesture
                print(f"[app] Both-open pause gesture: {interpreter.enable_pause_gesture}")
    finally:
        sender.release_all()
        if async_tracker is not None:
            async_tracker.close()
        else:
            base_tracker.close()
        camera.release()
        cv2.destroyAllWindows()
