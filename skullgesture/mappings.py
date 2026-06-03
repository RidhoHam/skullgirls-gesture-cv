"""Keyboard, universal movement, mainstream gesture, and character-specific movement maps.

This file is intentionally data-heavy so the project direction is explicit.
The runtime code consumes only the normalized action ids, while README/table generation can reuse
these dictionaries later.
"""

from __future__ import annotations

from dataclasses import dataclass


KEYBOARD_CONTROL_TABLE = [
    {"function": "Movement", "keyboard": "Arrow Keys", "notation": "1-9 direction", "gesture": "Left custom fingers: pinky=Left, thumb=Right, index=Up/Down"},
    {"function": "Light Punch", "keyboard": "A", "notation": "LP", "gesture": "Right index jab"},
    {"function": "Medium Punch", "keyboard": "S", "notation": "MP", "gesture": "Right peace-sign jab"},
    {"function": "Heavy Punch", "keyboard": "D", "notation": "HP", "gesture": "Right fist punch forward"},
    {"function": "Light Kick", "keyboard": "Z", "notation": "LK", "gesture": "Right thumb flick upward"},
    {"function": "Medium Kick", "keyboard": "X", "notation": "MK", "gesture": "Right shaka flick"},
    {"function": "Heavy Kick", "keyboard": "C", "notation": "HK", "gesture": "Right rock-sign thrust"},
    {"function": "Macro 1", "keyboard": "V", "notation": "Macro 1", "gesture": "Right finger-gun shot"},
    {"function": "Macro 2", "keyboard": "G", "notation": "Macro 2", "gesture": "Double finger-gun shot"},
    {"function": "Start/Pause", "keyboard": "Enter", "notation": "Start", "gesture": "Two-hand timeout T-sign"},
    {"function": "Select", "keyboard": "F", "notation": "Select", "gesture": "Two-finger salute"},
]

DIRECTION_TABLE = [
    {"notation": "5", "keyboard": "Neutral", "gesture": "Left relaxed fist at center", "output": []},
    {"notation": "6", "keyboard": "Right", "gesture": "Thumb/jempol points right", "output": ["right"]},
    {"notation": "4", "keyboard": "Left", "gesture": "Pinky/kelingking points left", "output": ["left"]},
    {"notation": "2", "keyboard": "Down", "gesture": "Index/telunjuk points down", "output": ["down"]},
    {"notation": "8", "keyboard": "Up", "gesture": "Index/telunjuk points up", "output": ["up"]},
    {"notation": "1", "keyboard": "Down + Left", "gesture": "Pinky left + index down", "output": ["down", "left"]},
    {"notation": "3", "keyboard": "Down + Right", "gesture": "Thumb right + index down", "output": ["down", "right"]},
    {"notation": "7", "keyboard": "Up + Left", "gesture": "Pinky left + index up", "output": ["up", "left"]},
    {"notation": "9", "keyboard": "Up + Right", "gesture": "Thumb right + index up", "output": ["up", "right"]},
]

BASIC_MOVEMENT_TABLE = [
    {"movement": "Neutral", "input": "5", "gesture": "Left relaxed fist", "action_id": "neutral"},
    {"movement": "Walk Forward", "input": "6", "gesture": "Thumb/jempol right and hold", "action_id": "move_forward"},
    {"movement": "Walk Backward / Standing Block", "input": "4", "gesture": "Pinky/kelingking left and hold", "action_id": "move_back"},
    {"movement": "Crouch", "input": "2", "gesture": "Index/telunjuk down and hold", "action_id": "crouch"},
    {"movement": "Crouch Block", "input": "1", "gesture": "Point down-back and hold", "action_id": "crouch_block"},
    {"movement": "Jump Up", "input": "8", "gesture": "Index/telunjuk up flick", "action_id": "jump_up"},
    {"movement": "Jump Forward", "input": "9", "gesture": "Thumb right + index up flick", "action_id": "jump_forward"},
    {"movement": "Jump Back", "input": "7", "gesture": "Pinky left + index up flick", "action_id": "jump_back"},
    {"movement": "Forward Dash", "input": "66 / PP", "gesture": "Finger-gun double shot forward", "action_id": "dash_forward"},
    {"movement": "Back Dash", "input": "44 / 4+PP", "gesture": "Finger-gun double shot back", "action_id": "dash_back"},
    {"movement": "Super Jump", "input": "28/29/27", "gesture": "Point down then up flick", "action_id": "super_jump"},
    {"movement": "Air Dash", "input": "66 airborne", "gesture": "Two-finger swipe left/right while airborne", "action_id": "air_dash"},
    {"movement": "Instant Air Dash", "input": "956 / 96", "gesture": "Finger-gun up-forward then shot forward", "action_id": "iad"},
    {"movement": "Double Jump", "input": "8 again", "gesture": "Second up flick while airborne", "action_id": "double_jump"},
    {"movement": "Wave Dash", "input": "66~2", "gesture": "Double finger-gun shot then point down", "action_id": "wave_dash"},
]

ATTACK_TABLE = [
    {"attack": "LP", "keyboard": "A", "gesture": "Index jab", "action_id": "lp"},
    {"attack": "MP", "keyboard": "S", "gesture": "Peace-sign jab", "action_id": "mp"},
    {"attack": "HP", "keyboard": "D", "gesture": "Fist punch forward", "action_id": "hp"},
    {"attack": "LK", "keyboard": "Z", "gesture": "Thumb flick upward", "action_id": "lk"},
    {"attack": "MK", "keyboard": "X", "gesture": "Shaka flick", "action_id": "mk"},
    {"attack": "HK", "keyboard": "C", "gesture": "Rock-sign thrust", "action_id": "hk"},
]

UNIVERSAL_INPUT_TABLE = [
    {"action": "Throw / Throw Tech", "input": "LP+LK", "gesture": "Claw grab", "action_id": "throw"},
    {"action": "Pushblock", "input": "Block + 2 Punch", "gesture": "Two-hand X-sign while blocking", "action_id": "pushblock"},
    {"action": "Tag Character 2", "input": "MP+MK", "gesture": "Two-finger salute", "action_id": "tag_2"},
    {"action": "Tag Character 3", "input": "HP+HK", "gesture": "Three-finger salute", "action_id": "tag_3"},
    {"action": "Assist Character 2", "input": "LP+MK / MP+LK", "gesture": "Left hand number 2 + right attack", "action_id": "assist_2"},
    {"action": "Assist Character 3", "input": "MP+HK / HP+MK", "gesture": "Left hand number 3 + right attack", "action_id": "assist_3"},
]

MOTION_INPUT_TABLE = [
    {"motion": "QCF", "notation": "236", "gesture": "Draw checkmark to right", "sequence": ["down", "down+right", "right"]},
    {"motion": "QCB", "notation": "214", "gesture": "Draw checkmark to left", "sequence": ["down", "down+left", "left"]},
    {"motion": "DP", "notation": "623", "gesture": "Draw small Z to right", "sequence": ["right", "down", "down+right"]},
    {"motion": "RDP", "notation": "421", "gesture": "Draw small Z to left", "sequence": ["left", "down", "down+left"]},
    {"motion": "360", "notation": "632147896", "gesture": "Draw full circle", "sequence": ["full_circle"]},
    {"motion": "Charge", "notation": "Hold back/down then release", "gesture": "Slingshot: pull back then release", "sequence": ["charge_hold", "release"]},
]


@dataclass(frozen=True)
class CharacterMovementProfile:
    name: str
    archetype: str
    ground_movement: str
    air_movement: str
    unique_mobility: str
    gesture_priority: str
    notes: str


CHARACTER_MOVEMENT_PROFILES: dict[str, CharacterMovementProfile] = {
    "Filia": CharacterMovementProfile(
        "Filia", "rushdown", "Fast forward pressure, dash-heavy approach", "Air dash pressure and fast jump-ins", "Hairball-style momentum and close-range mobility", "finger-gun dash + two-finger air swipe", "Good default test character for IAD and pressure mapping.",
    ),
    "Cerebella": CharacterMovementProfile(
        "Cerebella", "grappler", "Slower grounded walk, strong close-range threat", "More limited air approach", "Command-grab and armor-like close combat identity", "claw grab + strong fist punch", "Avoid overloading dash; prioritize grab and block confirm gestures.",
    ),
    "Peacock": CharacterMovementProfile(
        "Peacock", "zoner", "Space-control movement, backdash/keepaway emphasis", "Air movement supports zoning setups", "Teleport/projectile/item setup identity", "finger-gun projectile + circle summon", "Finger-gun gestures feel character-accurate here.",
    ),
    "Parasoul": CharacterMovementProfile(
        "Parasoul", "charge / midrange", "Controlled walk, charge-aware spacing", "Controlled air approach", "Tear setup and charge input planning", "slingshot charge + salute command", "Use hold-back/down gestures for charge states.",
    ),
    "Ms. Fortune": CharacterMovementProfile(
        "Ms. Fortune", "agile mixup", "Fast agile movement", "Strong air/ground scramble", "Head-on/headless mode changes movement logic", "mode toggle + cat-claw gesture", "Needs profile flag for head mode in future versions.",
    ),
    "Painwheel": CharacterMovementProfile(
        "Painwheel", "flight / pressure", "Grounded movement supports flight entry", "Flight/hover-style routing is central", "Fly cancels and aerial control", "two-finger glide + wing-like swipe", "Airborne state machine matters more than normal dash.",
    ),
    "Valentine": CharacterMovementProfile(
        "Valentine", "ninja mobility", "Fast ground movement", "Strong air approach and evasive options", "Vial/load utility and fast confirms", "quick slash + salute utility", "Use quick flick thresholds for her fast movement feel.",
    ),
    "Double": CharacterMovementProfile(
        "Double", "morph / utility", "Solid grounded movement", "Flexible but less flashy air options", "Transformation-style specials and utility", "morph swirl + heavy gesture", "Gesture identity can be shape/morph-based rather than speed-based.",
    ),
    "Squigly": CharacterMovementProfile(
        "Squigly", "stance / charge", "Controlled movement with stance planning", "Controlled air movement", "Stance charge and stance cancel identity", "hold-pose charge + finger direction", "Use deliberate hold gestures to avoid accidental stance inputs.",
    ),
    "Big Band": CharacterMovementProfile(
        "Big Band", "big body / parry", "Heavy grounded movement", "Limited but threatening air approach", "Parry/brass-style armored feel", "big fist + X-sign parry/block", "Add parry layer later using timed X-sign taps.",
    ),
    "Eliza": CharacterMovementProfile(
        "Eliza", "stance/resource", "Elegant midrange movement", "Good approach when resource/mode supports it", "Sekhmet mode changes control priority", "two-hand mode switch + elegant slash", "Needs mode-state overlay in future versions.",
    ),
    "Beowulf": CharacterMovementProfile(
        "Beowulf", "wrestler", "Grappler-style ground control", "Chair/hype routes affect mobility", "Chair state and hype management", "wrestling grab + chair-pose toggle", "Separate chair-on/chairless mapping later.",
    ),
    "Robo-Fortune": CharacterMovementProfile(
        "Robo-Fortune", "zoner / robot", "Spacing-focused movement", "Air control supports beam/head drone spacing", "Beam/projectile/head drone identity", "robot laser finger-gun + drone circle", "Finger-gun is natural but should not conflict with Peacock.",
    ),
    "Annie": CharacterMovementProfile(
        "Annie", "balanced / sword", "Balanced ground movement", "Strong aerial routing", "Star/sword pressure identity", "sword-slash gesture + up-forward flick", "Good for testing slash-style attack gestures.",
    ),
    "Umbrella": CharacterMovementProfile(
        "Umbrella", "variable pressure", "Hunger state affects pressure style", "Air options support approach", "Hunger mechanic changes priority", "bite/claw gesture + hunger indicator", "Add hunger state tracking manually later.",
    ),
    "Black Dahlia": CharacterMovementProfile(
        "Black Dahlia", "gun / trap", "Spacing and setup movement", "Aerial control supports gun/trap routes", "Ammo/reload/trap identity", "finger-gun + reload gesture", "Add ammo/reload HUD state later.",
    ),
    "Marie": CharacterMovementProfile(
        "Marie", "summon / zoner", "Space-control movement", "Air movement supports summon spacing", "Summons/skull control identity", "summon circle + finger direction", "Circle gestures fit summon-style commands.",
    ),
}


# Runtime maps from normalized action ids to key chords/sequences.
# These use logical key names and are resolved through config/default_mapping.json.
ACTION_TO_KEYS = {
    "lp": ["lp"],
    "mp": ["mp"],
    "hp": ["hp"],
    "lk": ["lk"],
    "mk": ["mk"],
    "hk": ["hk"],
    "throw": ["lp", "lk"],
    "pushblock": ["lp", "mp"],
    "tag_2": ["mp", "mk"],
    "tag_3": ["hp", "hk"],
    "assist_2": ["lp", "mk"],
    "assist_3": ["mp", "hk"],
    "macro1": ["macro1"],
    "macro2": ["macro2"],
    "start": ["start"],
    "select": ["select"],
}
