"""Technical services: adapter to an external acquiring-bank SDK."""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..domain.money import Money


@dataclass
class AuthResult:
    approved: bool
    auth_code: str = ""
    message: str = ""


class CardTerminalPort(ABC):
    """Interface the domain/application layer expects from a card terminal."""

    @abstractmethod
    def authorize(self, amount: Money) -> AuthResult:
        raise NotImplementedError


class AcquiringBankSdk:
    """Third-party SDK with an incompatible interface (simulated).

    A real one would be delivered by the bank; we only mimic its shape:
    integer minor units, snake_case result dict, and its own error codes.
    """

    def charge(self, amount_minor: int, currency: str = "CNY") -> dict:
        approved = amount_minor > 0
        return {
            "status": "APPROVED" if approved else "DECLINED",
            "approval_code": f"AC{random.randint(100000, 999999)}" if approved else "",
            "resp_msg": "00-Approved" if approved else "51-Insufficient funds",
        }


class CardTerminalAdapter(CardTerminalPort):
    """Adapter: converts Money -> minor units and the SDK dict -> AuthResult."""

    def __init__(self, sdk: AcquiringBankSdk | None = None) -> None:
        self._sdk = sdk or AcquiringBankSdk()

    def authorize(self, amount: Money) -> AuthResult:
        response = self._sdk.charge(amount.cents, "CNY")
        approved = response.get("status") == "APPROVED"
        return AuthResult(
            approved=approved,
            auth_code=response.get("approval_code", ""),
            message=response.get("resp_msg", ""),
        )


class AlwaysApprovedTerminal(CardTerminalPort):
    """Test double used by the unit tests."""

    def authorize(self, amount: Money) -> AuthResult:
        return AuthResult(approved=True, auth_code="TEST-OK", message="00-Approved")
