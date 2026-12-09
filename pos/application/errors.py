"""Application-layer errors."""

from __future__ import annotations


class POSError(Exception):
    """Base class for errors that are safe to show to the cashier."""


class UnknownItemError(POSError):
    pass


class OutOfStockError(POSError):
    pass


class InvalidPaymentError(POSError):
    pass


class ReturnNotAllowedError(POSError):
    pass
