"""Sale aggregate: the core of the Process Sale use case."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from .clock import now
from .money import Money, ZERO
from .payment import Payment
from .pricing import PricingStrategy, StandardPricing
from .product import ProductDescription


@dataclass
class SalesLineItem:
    """One line of a sale: a product plus a quantity.

    Created only by Sale (Creator pattern: Sale has the initialising data
    and is the aggregate that records line items).
    """

    product: ProductDescription
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")

    def subtotal(self) -> Money:
        """Information Expert: the line item owns the data needed."""
        return self.product.unit_price.multiply(self.quantity)

    @property
    def item_id(self) -> str:
        return str(self.product.item_id)

    @property
    def unit_price(self) -> Money:
        return self.product.unit_price


@dataclass
class Sale:
    """A completed (or in-progress) sales transaction."""

    id: Optional[int] = None
    created_at: datetime = field(default_factory=now)
    cashier: str = "cashier01"
    is_complete: bool = False
    line_items: List[SalesLineItem] = field(default_factory=list)
    payment: Optional[Payment] = None
    pricing_strategy: PricingStrategy = field(default_factory=StandardPricing)

    # ---------- behaviour ----------
    def add_line_item(self, product: ProductDescription, quantity: int = 1) -> SalesLineItem:
        """Add a product; merge with an existing line of the same product."""
        for line in self.line_items:
            if line.item_id == str(product.item_id):
                line.quantity += quantity
                return line
        line = SalesLineItem(product=product, quantity=quantity)
        self.line_items.append(line)
        return line

    def remove_line_item(self, item_id: str) -> None:
        self.line_items = [l for l in self.line_items if l.item_id != item_id]

    def subtotal(self) -> Money:
        total = ZERO
        for line in self.line_items:
            total = total.add(line.subtotal())
        return total

    def discount(self) -> Money:
        return self.pricing_strategy.discount_for(self)

    def total(self) -> Money:
        """Information Expert: Sale knows its line items and its strategy."""
        return self.subtotal().subtract(self.discount())

    def item_count(self) -> int:
        return sum(line.quantity for line in self.line_items)

    def complete(self, payment: Payment) -> None:
        if not self.line_items:
            raise ValueError("cannot complete an empty sale")
        if payment.amount().cents < self.total().cents:
            raise ValueError("insufficient payment")
        self.payment = payment
        self.is_complete = True

    def change_due(self) -> Money:
        if self.payment is None:
            return ZERO
        return self.payment.amount().subtract(self.total())

    def quantity_sold(self, item_id: str) -> int:
        return sum(l.quantity for l in self.line_items if l.item_id == item_id)
