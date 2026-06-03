from __future__ import annotations

from dataclasses import dataclass, field

from .event_smoother import GestureEvent
from .features import HandFeatures
from .mappings import ACTION_TO_KEYS


DIRECTION_TO_HOLD_KEYS = {
    "neutral": [],
    "right": ["right"],
    "left": ["left"],
    "down": ["down"],
    "up": ["up"],
    "down_left": ["down", "left"],
    "down_right": ["down", "right"],
    "up_left": ["up", "left"],
    "up_right": ["up", "right"],
}

GESTURE_TO_ATTACK = {
    "point_jab": GestureEvent("lp", "Index Jab → LP", ACTION_TO_KEYS["lp"], "tap"),
    "peace_jab": GestureEvent("mp", "Peace Jab → MP", ACTION_TO_KEYS["mp"], "tap"),
    "fist_punch": GestureEvent("hp", "Fist Punch → HP", ACTION_TO_KEYS["hp"], "tap"),
    "thumb_flick": GestureEvent("lk", "Thumb Flick → LK", ACTION_TO_KEYS["lk"], "tap"),
    "shaka_flick": GestureEvent("mk", "Shaka Flick → MK", ACTION_TO_KEYS["mk"], "tap"),
    "rock_thrust": GestureEvent("hk", "Rock Thrust → HK", ACTION_TO_KEYS["hk"], "tap"),
    "claw_grab": GestureEvent("throw", "Claw Grab → Throw", ACTION_TO_KEYS["throw"], "tap"),
    "finger_gun": GestureEvent("macro1", "Finger Gun → Macro 1", ACTION_TO_KEYS["macro1"], "tap"),
    "two_finger_salute": GestureEvent("tag_2", "Two-Finger Salute → Tag 2", ACTION_TO_KEYS["tag_2"], "tap"),
    "three_finger_salute": GestureEvent("tag_3", "Three-Finger Salute → Tag 3", ACTION_TO_KEYS["tag_3"], "tap"),
}

TWO_HAND_EVENTS = {
    "both_fists": GestureEvent("both_fists_macro1", "Two Hands Fist → Macro 1", ACTION_TO_KEYS["macro1"], "tap"),
    "both_finger_guns": GestureEvent("both_finger_guns_macro2", "Double Finger Gun → Macro 2", ACTION_TO_KEYS["macro2"], "tap"),
    "left_peace_right_fist": GestureEvent("two_hand_tag2", "Left Peace + Right Fist → Tag 2", ACTION_TO_KEYS["tag_2"], "tap"),
    "left_three_right_fist": GestureEvent("two_hand_tag3", "Left Three + Right Fist → Tag 3", ACTION_TO_KEYS["tag_3"], "tap"),
    "left_rock_right_fist": GestureEvent("two_hand_assist2", "Left Rock + Right Fist → Assist 2", ACTION_TO_KEYS["assist_2"], "tap"),
    "left_shaka_right_fist": GestureEvent("two_hand_assist3", "Left Shaka + Right Fist → Assist 3", ACTION_TO_KEYS["assist_3"], "tap"),
    "both_open": GestureEvent("two_hand_start", "Both Open Hands → Start/Pause", ACTION_TO_KEYS["start"], "tap"),
}


@dataclass
class GestureInterpreter:
    deadzone: float = 0.13
    punch_velocity_threshold: float = 0.045
    flick_velocity_threshold: float = 0.038
    two_hand_hold_threshold: float = 0.35
    pause_hold_threshold: float = 1.20
    enable_pause_gesture: bool = False
    previous_centers: dict[str, tuple[float, float]] = field(default_factory=dict)
    _active_two_hand_chord: str | None = None
    _two_hand_chord_since: float = 0.0
    _two_hand_chord_emitted: bool = False

    def movement_keys_from_left(self, left_features: HandFeatures | None) -> list[str]:
        """v4: movement follows the user's custom finger map.

        Left hand:
        - pinky/kelingking points left -> Left
        - thumb/jempol points right -> Right
        - index/telunjuk points up -> Up
        - index/telunjuk points down -> Down
        """
        if left_features is None:
            return []
        return left_features.movement_keys

    def _detect_two_hand_chord(self, left_pose: str, right_pose: str) -> str | None:
        """Return a chord id, but deliberately avoid pause spam.

        v7 change:
        - both open hands no longer pauses by default; it is too easy to hit while
          relaxing/resetting the hands.
        - two-hand chords emit only once per hold, then they must be released or
          changed before firing again.
        """
        if left_pose == "fist" and right_pose == "fist":
            return "both_fists"
        if left_pose == "finger_gun" and right_pose == "finger_gun":
            return "both_finger_guns"
        if left_pose == "peace" and right_pose == "fist":
            return "left_peace_right_fist"
        if left_pose == "three_finger" and right_pose == "fist":
            return "left_three_right_fist"
        if left_pose == "rock" and right_pose == "fist":
            return "left_rock_right_fist"
        if left_pose == "shaka" and right_pose == "fist":
            return "left_shaka_right_fist"
        if self.enable_pause_gesture and left_pose == "open_hand" and right_pose == "open_hand":
            return "both_open"
        return None

    def event_from_two_hands(self, left_features: HandFeatures | None, right_features: HandFeatures | None) -> GestureEvent | None:
        """Detect two-hand chords for combo/skill-like commands.

        Two-hand gestures are now debounced as *one-shot chords*: hold the chord
        briefly, emit once, then require release/change before it can fire again.
        This prevents Enter/Pause or macro spam while both hands remain visible.
        """
        import time

        if left_features is None or right_features is None:
            self._active_two_hand_chord = None
            self._two_hand_chord_since = 0.0
            self._two_hand_chord_emitted = False
            return None

        chord = self._detect_two_hand_chord(left_features.gesture_pose, right_features.gesture_pose)
        if chord is None:
            self._active_two_hand_chord = None
            self._two_hand_chord_since = 0.0
            self._two_hand_chord_emitted = False
            return None

        now = time.monotonic()
        if chord != self._active_two_hand_chord:
            self._active_two_hand_chord = chord
            self._two_hand_chord_since = now
            self._two_hand_chord_emitted = False
            return None

        hold_needed = self.pause_hold_threshold if chord == "both_open" else self.two_hand_hold_threshold
        if self._two_hand_chord_emitted or (now - self._two_hand_chord_since) < hold_needed:
            return None

        self._two_hand_chord_emitted = True
        return TWO_HAND_EVENTS[chord]

    def event_from_right(self, right_features: HandFeatures | None) -> GestureEvent | None:
        if right_features is None:
            return None

        pose = right_features.gesture_pose
        vx, vy = right_features.velocity
        forward_speed = abs(vx) + abs(vy)

        # Dynamic actions first: only emit when the hand moves enough.
        if pose == "point" and forward_speed > self.punch_velocity_threshold:
            return GESTURE_TO_ATTACK["point_jab"]
        if pose == "peace" and forward_speed > self.punch_velocity_threshold:
            return GESTURE_TO_ATTACK["peace_jab"]
        if pose == "fist" and forward_speed > self.punch_velocity_threshold:
            return GESTURE_TO_ATTACK["fist_punch"]
        if pose == "shaka" and forward_speed > self.flick_velocity_threshold:
            return GESTURE_TO_ATTACK["shaka_flick"]
        if pose == "rock" and forward_speed > self.flick_velocity_threshold:
            return GESTURE_TO_ATTACK["rock_thrust"]
        if pose == "finger_gun" and forward_speed > self.flick_velocity_threshold:
            return GESTURE_TO_ATTACK["finger_gun"]

        # Static utility gestures.
        if pose == "open_hand":
            return None
        if pose == "three_finger":
            return GESTURE_TO_ATTACK["three_finger_salute"]
        return None
