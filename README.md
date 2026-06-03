# Skullgirls Gesture CV v7 — No Pause Spam

Control **Skullgirls 2nd Encore PC** using **computer vision hand gesture**. Python + MediaPipe + OpenCV.

---

## Changelog

| Version | Date | Changes |
|---------|------|---------|
| **v7** | May 2026 | Both open hands no longer auto-pause. Two-hand combos get hold debounce (stable hold → fire once → must release before refire). Pause gesture OFF by default. |
| **v6** | May 2026 | Fixed false DOWN trigger when index finger is folded during thumb-right / pinky-left. Added reach-ratio + joint-angle checks for non-thumb fingers. |
| **v5** | May 2026 | Camera-first resizable UI. Async worker thread for MediaPipe (no UI freeze). Draggable window corners. Sidebar auto-hide. Minimal mode. |
| **v4** | May 2026 | Custom left-hand finger movement (pinky=Left, thumb=Right, index=Up/Down). Two-hand combo detector for macros/tags/assists/pause. Letterbox canvas. Threaded camera. |
| **v3** | May 2026 | Compact rewrite. Smaller window 720x405. Camera 640x360 @ 30 FPS. Mini D-pad visualization. --tiny and --skip performance modes. |
| **v2** | May 2026 | Fixed MediaPipe mp.solutions API break. Auto-fallback to MediaPipe Tasks .task backend. Added model downloader tool. |
| **v1** | May 2026 | Initial prototype. Hand tracking, keyboard injection, movement + 6 attack gestures, character profiles, overlay, dry-run mode. |

> Note: v1-v6 were developed locally without Git. This repo starts fresh from v7.

---

## Features

- Real-time hand tracking with **MediaPipe Tasks** + OpenCV
- **Keyboard injection** via pydirectinput into Skullgirls PC
- **Custom left-hand movement**: pinky=Left, thumb=Right, index=Up/Down
- **Right-hand attacks**: 6 punch/kick gestures + macros
- **Two-hand combo chords**: macro, tag, assist shortcuts
- **Camera-first UI**: camera is the main area, not hidden behind panels
- **Async worker thread**: MediaPipe inference doesn't freeze the UI
- **Resizable window** with letterbox no-stretch preview
- Dry-run mode for testing without the game
- Character movement profiles for all 18 characters

---

## Requirements

- Python **3.11 or 3.12** (3.13 works with Tasks API but less tested)
- Webcam (720p recommended, 30+ FPS)

### Install

```bash
pip install -r requirements.txt
python tools/download_models.py
```

Core dependencies: mediapipe==0.10.35, opencv-python, numpy, pydirectinput-rgx, pynput

---

## Setup

```bash
python main.py --setup
```

You will be asked for:
1. Path to Skullgirls.exe
2. Character profile
3. Keyboard input ON/OFF

Example EXE path:

    D:\SteamLibrary\steamapps\common\Skullgirls\Skullgirls.exe

---

## Usage

### Dry-run (test without game)
```bash
python main.py --no-launch --dry-run
```

### Run with game
```bash
python main.py
```

### Minimal mode
```bash
python main.py --no-launch --dry-run --ui minimal
```

### Performance modes (for slower laptops)
```bash
python main.py --no-launch --dry-run --fast
python main.py --no-launch --dry-run --skip 3 --infer-size 256x144
```

### Custom window size
```bash
python main.py --no-launch --dry-run --window 800x450
```

---

## Hotkeys

| Key | Function |
|-----|----------|
| ESC | Exit |
| i | Toggle keyboard injection ON/OFF |
| g | Toggle hand landmark display |
| h | Toggle guide sidebar |
| m | Toggle minimal/compact UI |
| p | Toggle pause gesture (both open hands) |

---

## Gesture Mappings

### Left Hand — Movement (custom fingers)

| Direction | Gesture | Output |
|-----------|---------|--------|
| Neutral | Relaxed / fist | None |
| Left / Back | Pinky pointing left | Left |
| Right / Forward | Thumb pointing right | Right |
| Up / Jump | Index pointing up | Up |
| Down / Crouch | Index pointing down | Down |
| Down-Left | Pinky left + index down | Down + Left |
| Down-Right | Thumb right + index down | Down + Right |
| Up-Left | Pinky left + index up | Up + Left |
| Up-Right | Thumb right + index up | Up + Right |

### Right Hand — Attacks

| Attack | Key | Gesture |
|--------|-----|---------|
| Light Punch | A | Index jab |
| Medium Punch | S | Peace-sign jab |
| Heavy Punch | D | Fist punch forward |
| Light Kick | Z | Thumb flick upward |
| Medium Kick | X | Shaka flick |
| Heavy Kick | C | Rock-sign thrust |
| Macro 1 | V | Finger gun |
| Macro 2 | G | Double finger gun |
| Throw | A + Z | Claw grab |

### Two-Hand Combo Chords

| Combo | Output | Keys |
|-------|--------|------|
| Left fist + Right fist | Macro 1 | V |
| Left finger gun + Right finger gun | Macro 2 | G |
| Left peace + Right fist | Tag Character 2 | S + X |
| Left three-finger + Right fist | Tag Character 3 | D + C |
| Left rock + Right fist | Assist 2 | A + X |
| Left shaka + Right fist | Assist 3 | S + C |

---

## Project Structure

```
skullgirls_gesture_cv/
├── main.py
├── requirements.txt
├── requirements_legacy_mediapipe.txt
├── pyproject.toml
├── config/
│   ├── default_mapping.json
│   └── runtime_config.json       # created after --setup
├── models/
│   ├── README.md
│   └── hand_landmarker.task
├── skullgesture/
│   ├── app.py                    # main loop + camera-first dashboard
│   ├── async_tracker.py          # MediaPipe inference worker thread
│   ├── camera.py                 # threaded low-latency camera
│   ├── config.py                 # load/save config + setup prompt
│   ├── event_smoother.py         # cooldown anti-spam
│   ├── features.py               # landmark extraction + custom movement
│   ├── gesture_rules.py          # movement, attack, two-hand combo rules
│   ├── hand_tracker.py           # MediaPipe Tasks backend
│   ├── input_sender.py           # keyboard injection
│   ├── launcher.py               # launch Skullgirls.exe
│   ├── mappings.py               # tables + character profiles
│   └── overlay.py                # camera-first no-stretch UI
└── tools/
    ├── download_models.py
    ├── collect_static_gestures.py
    └── train_static_classifier.py
```

---

## Character Movement Profiles

Supported characters in skullgesture/mappings.py:

| Character | Archetype | Gesture Identity |
|-----------|-----------|-----------------|
| Filia | Rushdown | Finger-gun dash + air swipe |
| Cerebella | Grappler | Claw grab + fist punch |
| Peacock | Zoner | Finger-gun + circle summon |
| Parasoul | Charge/Midrange | Slingshot charge + salute |
| Ms. Fortune | Agile Mixup | Mode toggle + cat-claw |
| Painwheel | Flight | Two-finger glide + wing swipe |
| Valentine | Ninja | Quick slash + salute |
| Double | Morph | Morph swirl + heavy gesture |
| Squigly | Stance | Hold-pose charge |
| Big Band | Big Body/Parry | Big fist + X-sign |
| Eliza | Stance/Resource | Two-hand mode switch |
| Beowulf | Wrestler | Grab + chair-pose toggle |
| Robo-Fortune | Robot Zoner | Laser finger-gun + drone circle |
| Annie | Balanced/Sword | Sword slash + up-forward flick |
| Umbrella | Variable Pressure | Bite/claw + hunger indicator |
| Black Dahlia | Gun/Trap | Finger-gun + reload |
| Marie | Summon/Zoner | Summon circle + finger direction |

---

## Known Limitations

- Rule-based finger detection — lighting and hand angle affect accuracy
- thumb right can be ambiguous with extreme hand rotation
- index down is harder than index up (folded finger can confuse detection)
- Diagonals require two clear fingers simultaneously
- Game window must be focused for input injection
- For competitive play, train a classifier on your own gesture dataset

---

## Next Steps

- [ ] Calibration screen per user
- [ ] Manual facing toggle or screen CV for relative forward/back
- [ ] Sequence skills: QCF, QCB, DP motions
- [ ] scikit-learn classifier from CSV landmarks
- [ ] Character-specific runtime states (Parasoul charge, Ms. Fortune head mode, etc.)
