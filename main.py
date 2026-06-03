from __future__ import annotations

import argparse

from skullgesture.app import run_app
from skullgesture.config import ask_and_save_runtime_config, load_config
from skullgesture.launcher import launch_game


def _parse_size(value: str) -> tuple[int, int]:
    try:
        raw = value.lower().replace("x", ",").split(",")
        w, h = int(raw[0].strip()), int(raw[1].strip())
        return max(320, w), max(220, h)
    except Exception as exc:
        raise argparse.ArgumentTypeError("Use format WIDTHxHEIGHT, example: --window 960x540") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description="Skullgirls 2nd Encore gesture controller.")
    parser.add_argument("--setup", action="store_true", help="Ask for EXE path, character, and input mode, then save config.")
    parser.add_argument("--no-launch", action="store_true", help="Do not launch the game executable.")
    parser.add_argument("--dry-run", action="store_true", help="Disable keyboard injection even if config enables it.")
    parser.add_argument("--camera", type=int, default=None, help="Override camera index, e.g. --camera 1")
    parser.add_argument("--window", type=_parse_size, default=None, help="Start window size, e.g. --window 960x540. You can still resize manually.")
    parser.add_argument("--ui", choices=["minimal", "compact"], default=None, help="minimal = camera-first, compact = camera + sidebar when window is large enough.")
    parser.add_argument("--landmarks", action="store_true", help="Show hand landmarks on camera preview.")
    parser.add_argument("--no-guide", action="store_true", help="Hide guide/sidebar by default.")
    parser.add_argument("--sync", action="store_true", help="Disable async inference. Only for debugging; it can make preview choppy.")
    parser.add_argument("--small", action="store_true", help="640x360 camera and 800x450 window.")
    parser.add_argument("--tiny", action="store_true", help="480x270 camera and 720x405 window.")
    parser.add_argument("--fast", action="store_true", help="Fastest mode: 424x240 camera, 640x360 window, 256x144 inference, process every 3 frames.")
    parser.add_argument("--skip", type=int, default=None, help="Submit hand tracking every N frames. Try --skip 3 if laptop is still heavy.")
    parser.add_argument("--infer-size", type=_parse_size, default=None, help="Inference size, e.g. --infer-size 320x180 or 256x144.")
    parser.add_argument("--enable-pause-gesture", action="store_true", help="Enable both-open-hands pause. Default is OFF to prevent pause spam.")
    args = parser.parse_args()

    config = load_config()
    if args.setup:
        config = ask_and_save_runtime_config(config)

    if args.dry_run:
        config.data["runtime"]["input_enabled"] = False
    if args.camera is not None:
        config.data["runtime"]["camera_index"] = args.camera
    if args.window is not None:
        config.data["runtime"].update({"window_width": args.window[0], "window_height": args.window[1]})
    if args.ui is not None:
        config.data["runtime"]["ui_mode"] = args.ui
    if args.landmarks:
        config.data["runtime"]["show_landmarks"] = True
    if args.no_guide:
        config.data["runtime"]["show_movement_guide"] = False
    if args.sync:
        config.data["runtime"]["async_inference"] = False
    if args.infer_size is not None:
        config.data["runtime"].update({"inference_width": args.infer_size[0], "inference_height": args.infer_size[1]})
    if args.small:
        config.data["runtime"].update({
            "camera_width": 640,
            "camera_height": 360,
            "window_width": 800,
            "window_height": 450,
            "inference_width": 320,
            "inference_height": 180,
            "process_every_n_frames": 2,
        })
    if args.tiny:
        config.data["runtime"].update({
            "camera_width": 480,
            "camera_height": 270,
            "window_width": 720,
            "window_height": 405,
            "inference_width": 256,
            "inference_height": 144,
            "process_every_n_frames": 2,
        })
    if args.fast:
        config.data["runtime"].update({
            "camera_width": 424,
            "camera_height": 240,
            "window_width": 640,
            "window_height": 360,
            "inference_width": 256,
            "inference_height": 144,
            "process_every_n_frames": 3,
            "ui_mode": "minimal",
        })
    if args.skip is not None:
        config.data["runtime"]["process_every_n_frames"] = max(1, args.skip)
    if args.enable_pause_gesture:
        config.data["runtime"]["enable_pause_gesture"] = True

    game_cfg = config.data["game"]
    if game_cfg.get("auto_launch", True) and not args.no_launch:
        launch_game(config.game_exe_path, float(game_cfg.get("focus_delay_seconds", 3.0)))

    run_app(config)


if __name__ == "__main__":
    main()
