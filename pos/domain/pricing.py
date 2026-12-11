"""Pricing strategies (Strategy pattern, GRASP Protected Variations)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from .money import Money, ZERO


class PricingStrategy(ABC):
    """Abstract strategy: returns the discount to subtract from the subtotal."""

    name = "Standard"

    @abstractmethod
    def discount_for(self, sale) -> Money:  # noqa: ANN001 - avoids circular import
        raise NotImplementedError


class StandardPricing(PricingStrategy):
    name = "Standard"

    def discount_for(self, sale) -> Money:  # noqa: ANN001
        return ZERO


class MemberPricing(PricingStrategy):
    """5 % member discount, but only on the goods part of the basket."""

    name = "Member -5%"
    RATE = 0.05

    def discount_for(self, sale) -> Money:  # noqa: ANN001
        return sale.subtotal().percentage(self.RATE)


class BundlePricing(PricingStrategy):
    """'Buy 3 of the same item, get 10 % off those 3' - small promotional rule."""

    name = "Bundle 3 -> -10%"
    RATE = 0.10
    THRESHOLD = 3

    def discount_for(self, sale) -> Money:  # noqa: ANN001
        total = ZERO
        for line in sale.line_items:
            if line.quantity >= self.THRESHOLD:
                total = total.add(line.subtotal().percentage(self.RATE))
        return total
