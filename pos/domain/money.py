"""Money value object.

Money is immutable and stores an integer number of cents, which avoids the
rounding errors of binary floating point.  All arithmetic returns a new
instance (Value Object pattern), so Money can be shared freely.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    cents: int

    def __post_init__(self) -> None:
        if not isinstance(self.cents, int):
            raise TypeError("Money.cents must be an int (cents)")

    @staticmethod
    def of(amount: float | int | str) -> "Money":
        """Build Money from a decimal amount, e.g. Money.of('12.50')."""
        return Money(int(round(float(amount) * 100)))

    def add(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def subtract(self, other: "Money") -> "Money":
        return Money(self.cents - other.cents)

    def multiply(self, factor: int) -> "Money":
        if factor < 0:
            raise ValueError("factor must be >= 0")
        return Money(self.cents * factor)

    def percentage(self, rate: float) -> "Money":
        """Return rate (0.05 = 5%) of this amount, rounded to the cent."""
        return Money(int(round(self.cents * rate)))

    def is_negative(self) -> bool:
        return self.cents < 0

    def __str__(self) -> str:
        sign = "-" if self.cents < 0 else ""
        return f"¥{sign}{abs(self.cents) / 100:,.2f}"

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"Money({self.cents})"


ZERO = Money(0)
