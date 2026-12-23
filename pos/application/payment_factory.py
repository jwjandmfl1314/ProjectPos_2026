"""Simple Factory for Payment objects (GRASP Creator / Factory)."""

from __future__ import annotations

from ..domain.money import Money
from ..domain.payment import CardPayment, CashPayment, Payment
from ..technical_services.payment_gateway import CardTerminalPort
from .errors import InvalidPaymentError


class PaymentFactory:
    """Centralises the knowledge of which Payment subclass to instantiate and
    how a card authorisation is performed."""

    CASH = "CASH"
    CARD = "CARD"

    def __init__(self, terminal: CardTerminalPort) -> None:
        self._terminal = terminal

    def create(self, method: str, tendered: Money) -> Payment:
        method = (method or self.CASH).upper()
        if method == self.CASH:
            return CashPayment(tendered=tendered)
        if method == self.CARD:
            result = self._terminal.authorize(tendered)
            if not result.approved:
                raise InvalidPaymentError(f"card declined: {result.message}")
            return CardPayment(tendered=tendered, auth_code=result.auth_code)
        raise InvalidPaymentError(f"unsupported payment method: {method}")
