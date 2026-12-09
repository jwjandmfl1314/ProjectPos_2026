"""A tiny clock abstraction so timestamps are testable and demo-friendly."""

from __future__ import annotations

import os
from datetime import datetime


class Clock:
    def now(self) -> datetime:  # pragma: no cover - overridden
        raise NotImplementedError


class SystemClock(Clock):
    def now(self) -> datetime:
        return datetime.now()


class FrozenClock(Clock):
    """Used for the recorded demo so screenshots carry a stable date."""

    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


def _build_clock() -> Clock:
    frozen = os.environ.get("POS_CLOCK")
    if frozen:
        return FrozenClock(datetime.fromisoformat(frozen))
    return SystemClock()


CLOCK: Clock = _build_clock()


def now() -> datetime:
    return CLOCK.now()
