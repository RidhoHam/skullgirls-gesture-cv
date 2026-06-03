from __future__ import annotations

import time
from collections import Counter, deque
from dataclasses import dataclass, field


@dataclass
class GestureEvent:
    action_id: str
    gesture_name: str
    keys: list[str]
    mode: str = "tap"  # tap | hold | sequence
    confidence: float = 1.0


@dataclass
class TemporalSmoother:
    window_size: int = 5
    cooldown_seconds: float = 0.18
    _history: deque[str] = field(default_factory=deque)
    _last_event_at: dict[str, float] = field(default_factory=dict)

    def stable_label(self, label: str) -> str:
        self._history.append(label)
        while len(self._history) > self.window_size:
            self._history.popleft()
        return Counter(self._history).most_common(1)[0][0]

    def can_emit(self, action_id: str) -> bool:
        now = time.monotonic()
        last = self._last_event_at.get(action_id, 0.0)
        if now - last < self.cooldown_seconds:
            return False
        self._last_event_at[action_id] = now
        return True
