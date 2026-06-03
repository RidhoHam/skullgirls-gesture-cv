from __future__ import annotations

import time
from dataclasses import dataclass, field

try:
    import pydirectinput  # type: ignore
except Exception:  # pragma: no cover
    pydirectinput = None


@dataclass
class GameInputSender:
    key_map: dict[str, str]
    enabled: bool = False
    tap_duration: float = 0.035
    held_keys: set[str] = field(default_factory=set)

    def resolve(self, logical_keys: list[str]) -> list[str]:
        return [self.key_map.get(k, k) for k in logical_keys]

    def _key_down(self, key: str) -> None:
        if not self.enabled or pydirectinput is None:
            return
        pydirectinput.keyDown(key)

    def _key_up(self, key: str) -> None:
        if not self.enabled or pydirectinput is None:
            return
        pydirectinput.keyUp(key)

    def tap(self, logical_keys: list[str]) -> None:
        keys = self.resolve(logical_keys)
        if not keys:
            return
        print(f"[input] TAP {keys}")
        if not self.enabled or pydirectinput is None:
            return
        for key in keys:
            pydirectinput.keyDown(key)
        time.sleep(self.tap_duration)
        for key in reversed(keys):
            pydirectinput.keyUp(key)

    def sequence(self, logical_key_steps: list[list[str]], step_delay: float = 0.025) -> None:
        for step in logical_key_steps:
            self.tap(step)
            time.sleep(step_delay)

    def update_holds(self, logical_keys: list[str]) -> None:
        keys = set(self.resolve(logical_keys))
        to_release = self.held_keys - keys
        to_press = keys - self.held_keys
        for key in to_release:
            print(f"[input] UP {key}")
            self._key_up(key)
        for key in to_press:
            print(f"[input] DOWN {key}")
            self._key_down(key)
        self.held_keys = keys

    def release_all(self) -> None:
        for key in list(self.held_keys):
            self._key_up(key)
        self.held_keys.clear()
