"""Payment hierarchy: abstract Payment + concrete CashPayment / CardPayment."""

from __future__ import annotations

from dataclasses import dataclass

from .money import Money


@dataclass
class Payment:
    """Abstract payment.  amount() is the money actually taken in."""

    tendered: Money
    auth_code: str = ""

    @property
    def method(self) -> str:  # pragma: no cover - overridden
        raise NotImplementedError

    def amount(self) -> Money:
        return self.tendered


@dataclass
class CashPayment(Payment):
    @property
    def method(self) -> str:
        return "CASH"


@dataclass
class CardPayment(Payment):
    """Card payment: `tendered` equals the sale total, `auth_code` comes
    from the acquiring bank through the PaymentGateway adapter."""

    @property
    def method(self) -> str:
        return "CARD"
