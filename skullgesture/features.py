from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

# MediaPipe hand landmark ids
WRIST = 0
THUMB_CMC = 1
THUMB_MCP = 2
THUMB_IP = 3
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_PIP = 6
INDEX_DIP = 7
INDEX_TIP = 8
MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_DIP = 11
MIDDLE_TIP = 12
RING_MCP = 13
RING_PIP = 14
RING_DIP = 15
RING_TIP = 16
PINKY_MCP = 17
PINKY_PIP = 18
PINKY_DIP = 19
PINKY_TIP = 20

FINGER_TIPS = {
    "thumb": THUMB_TIP,
    "index": INDEX_TIP,
    "middle": MIDDLE_TIP,
    "ring": RING_TIP,
    "pinky": PINKY_TIP,
}
FINGER_PIPS = {
    "index": INDEX_PIP,
    "middle": MIDDLE_PIP,
    "ring": RING_PIP,
    "pinky": PINKY_PIP,
}
FINGER_MCPS = {
    "index": INDEX_MCP,
    "middle": MIDDLE_MCP,
    "ring": RING_MCP,
    "pinky": PINKY_MCP,
}
FINGER_DIPS = {
    "index": INDEX_DIP,
    "middle": MIDDLE_DIP,
    "ring": RING_DIP,
    "pinky": PINKY_DIP,
}
FINGER_BASES = {
    "thumb": THUMB_IP,
    "index": INDEX_PIP,
    "middle": MIDDLE_PIP,
    "ring": RING_PIP,
    "pinky": PINKY_PIP,
}


@dataclass
class HandFeatures:
    direction: str
    finger_states: dict[str, bool]
    finger_directions: dict[str, str] = field(default_factory=dict)
    finger_vectors: dict[str, tuple[float, float]] = field(default_factory=dict)
    gesture_pose: str = "unknown"
    center: tuple[float, float] = (0.0, 0.0)
    index_vector: tuple[float, float] = (0.0, 0.0)
    velocity: tuple[float, float] = (0.0, 0.0)
    movement_keys: list[str] = field(default_factory=list)
    movement_label: str = "NEUTRAL"


def _angle_to_direction(dx: float, dy: float, deadzone: float = 0.055) -> str:
    """Convert a 2D vector in image coords to 8-way direction."""
    mag = math.sqrt(dx * dx + dy * dy)
    if mag < deadzone:
        return "neutral"
    # y is inverted in image coordinates; negative dy means up.
    angle = math.degrees(math.atan2(-dy, dx))
    if -22.5 <= angle < 22.5:
        return "right"
    if 22.5 <= angle < 67.5:
        return "up_right"
    if 67.5 <= angle < 112.5:
        return "up"
    if 112.5 <= angle < 157.5:
        return "up_left"
    if angle >= 157.5 or angle < -157.5:
        return "left"
    if -157.5 <= angle < -112.5:
        return "down_left"
    if -112.5 <= angle < -67.5:
        return "down"
    return "down_right"


def _finger_vectors(landmarks: np.ndarray) -> dict[str, tuple[float, float]]:
    vectors: dict[str, tuple[float, float]] = {}
    for name, base_id in FINGER_BASES.items():
        tip_id = FINGER_TIPS[name]
        vec = landmarks[tip_id, :2] - landmarks[base_id, :2]
        vectors[name] = (float(vec[0]), float(vec[1]))
    return vectors


def _finger_directions(vectors: dict[str, tuple[float, float]]) -> dict[str, str]:
    return {name: _angle_to_direction(dx, dy, deadzone=0.030 if name == "thumb" else 0.040) for name, (dx, dy) in vectors.items()}



def _angle_at(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Angle ABC in degrees. Near 180 means the joint is mostly straight."""
    ba = a - b
    bc = c - b
    denom = float(np.linalg.norm(ba) * np.linalg.norm(bc)) + 1e-8
    cos_val = float(np.dot(ba, bc)) / denom
    cos_val = max(-1.0, min(1.0, cos_val))
    return math.degrees(math.acos(cos_val))


def _finger_reach_ratio(landmarks: np.ndarray, finger: str) -> float:
    """How extended a finger is compared with its own bone-chain length.

    Curled fingers often still produce a PIP->TIP vector that points downward in
    the camera image. This ratio prevents a folded index finger from being treated
    as a deliberate DOWN command.
    """
    mcp = landmarks[FINGER_MCPS[finger], :2]
    pip = landmarks[FINGER_PIPS[finger], :2]
    dip = landmarks[FINGER_DIPS[finger], :2]
    tip = landmarks[FINGER_TIPS[finger], :2]
    chain = (
        np.linalg.norm(pip - mcp)
        + np.linalg.norm(dip - pip)
        + np.linalg.norm(tip - dip)
        + 1e-8
    )
    reach = np.linalg.norm(tip - mcp)
    return float(reach / chain)


def _finger_is_straight_enough(
    landmarks: np.ndarray,
    finger: str,
    min_reach: float = 0.66,
    min_pip_angle: float = 128.0,
    min_dip_angle: float = 135.0,
) -> bool:
    """Return True only when a non-thumb finger is intentionally extended.

    The old v5 logic allowed index-down if the PIP->TIP vector pointed down.
    When the user makes a fist while extending thumb/pinky, the folded index also
    points down, so DOWN was falsely triggered. This stricter check requires the
    index finger to be relatively straight and far from its MCP joint.
    """
    mcp = landmarks[FINGER_MCPS[finger], :2]
    pip = landmarks[FINGER_PIPS[finger], :2]
    dip = landmarks[FINGER_DIPS[finger], :2]
    tip = landmarks[FINGER_TIPS[finger], :2]
    reach_ratio = _finger_reach_ratio(landmarks, finger)
    pip_angle = _angle_at(mcp, pip, dip)
    dip_angle = _angle_at(pip, dip, tip)
    return bool(
        reach_ratio >= min_reach
        and pip_angle >= min_pip_angle
        and dip_angle >= min_dip_angle
    )

def finger_states(landmarks: np.ndarray) -> dict[str, bool]:
    """Approximate extended/folded state.

    v6 fix: non-thumb fingers are considered active only when they are reasonably
    straight. This avoids the common false-positive where a clenched/folded index
    finger points downward while the user is trying to use thumb-right or
    pinky-left movement.

    For a polished product, replace this with a tiny sklearn classifier trained
    from your own webcam samples.
    """
    states: dict[str, bool] = {}
    vectors = _finger_vectors(landmarks)
    dirs = _finger_directions(vectors)

    for finger in ["index", "middle", "ring", "pinky"]:
        # Pinky is often shorter/smaller in the camera image, so allow a slightly
        # lower reach threshold. Index stays stricter because it controls UP/DOWN.
        min_reach = 0.62 if finger == "pinky" else 0.66
        straight = _finger_is_straight_enough(landmarks, finger, min_reach=min_reach)
        direction = dirs.get(finger, "neutral")
        states[finger] = bool(straight and direction != "neutral")

    thumb_tip = landmarks[THUMB_TIP, :2]
    thumb_ip = landmarks[THUMB_IP, :2]
    index_mcp = landmarks[INDEX_MCP, :2]
    thumb_vec = thumb_tip - thumb_ip
    # Thumb can point left/right depending on real hand orientation. Require it to
    # be both away from palm and noticeably horizontal.
    states["thumb"] = bool(
        np.linalg.norm(thumb_tip - index_mcp) > 0.105
        and np.linalg.norm(thumb_vec) > 0.035
        and abs(float(thumb_vec[0])) > abs(float(thumb_vec[1])) * 0.80
    )
    return states

def classify_static_pose(states: dict[str, bool]) -> str:
    thumb = states.get("thumb", False)
    index = states.get("index", False)
    middle = states.get("middle", False)
    ring = states.get("ring", False)
    pinky = states.get("pinky", False)

    if not any(states.values()):
        return "fist"
    if index and not middle and not ring and not pinky and not thumb:
        return "point"
    if index and thumb and not middle and not ring and not pinky:
        return "finger_gun"
    if index and middle and not ring and not pinky:
        return "peace"
    if thumb and pinky and not index and not middle and not ring:
        return "shaka"
    if index and pinky and not middle and not ring:
        return "rock"
    if index and middle and ring and not pinky:
        return "three_finger"
    if all(states.values()):
        return "open_hand"
    return "unknown"


def custom_left_finger_movement(landmarks: np.ndarray, deadzone: float) -> tuple[list[str], str, dict[str, str]]:
    """Movement requested by user:

    - pinky/kelingking pointing left  -> Left arrow
    - thumb/jempol pointing right     -> Right arrow
    - index/telunjuk pointing up      -> Up arrow
    - index/telunjuk pointing down    -> Down arrow

    It also naturally supports diagonals:
    - pinky left + index down = Down+Left
    - thumb right + index up = Up+Right
    """
    states = finger_states(landmarks)
    vectors = _finger_vectors(landmarks)
    dirs = _finger_directions(vectors)

    keys: list[str] = []
    reasons: list[str] = []

    pinky_dir = dirs.get("pinky", "neutral")
    thumb_dir = dirs.get("thumb", "neutral")
    index_dir = dirs.get("index", "neutral")

    # Horizontal: dedicated fingers, as requested.
    if states.get("pinky", False) and pinky_dir in {"left", "up_left", "down_left"}:
        keys.append("left")
        reasons.append("Kelingking kiri")
    elif states.get("thumb", False) and thumb_dir in {"right", "up_right", "down_right"}:
        keys.append("right")
        reasons.append("Jempol kanan")

    # Vertical: same index finger, direction decides up/down.
    if states.get("index", False) and index_dir in {"up", "up_left", "up_right"}:
        keys.append("up")
        reasons.append("Telunjuk atas")
    elif states.get("index", False) and index_dir in {"down", "down_left", "down_right"}:
        # v6 fix: DOWN is valid only when the index finger is truly extended.
        # A clenched index usually has a downward PIP->TIP vector, but it should
        # not trigger crouch/down while the user is using thumb or pinky.
        keys.append("down")
        reasons.append("Telunjuk bawah")

    # Keep a stable order for input sender and overlay.
    ordered = [k for k in ["up", "down", "left", "right"] if k in keys]
    label = " + ".join(reasons) if reasons else "NEUTRAL"
    return ordered, label, dirs


def extract_features(landmarks: np.ndarray, prev_center: tuple[float, float] | None, deadzone: float) -> HandFeatures:
    wrist = landmarks[WRIST, :2]
    index_tip = landmarks[INDEX_TIP, :2]
    vec = index_tip - wrist
    direction = _angle_to_direction(float(vec[0]), float(vec[1]), deadzone=deadzone)
    center_arr = np.mean(landmarks[:, :2], axis=0)
    center = (float(center_arr[0]), float(center_arr[1]))
    if prev_center is None:
        velocity = (0.0, 0.0)
    else:
        velocity = (center[0] - prev_center[0], center[1] - prev_center[1])

    vectors = _finger_vectors(landmarks)
    dirs = _finger_directions(vectors)
    states = finger_states(landmarks)
    pose = classify_static_pose(states)
    movement_keys, movement_label, movement_dirs = custom_left_finger_movement(landmarks, deadzone)

    return HandFeatures(
        direction=direction,
        finger_states=states,
        finger_directions=dirs | movement_dirs,
        finger_vectors=vectors,
        gesture_pose=pose,
        center=center,
        index_vector=(float(vec[0]), float(vec[1])),
        velocity=velocity,
        movement_keys=movement_keys,
        movement_label=movement_label,
    )
