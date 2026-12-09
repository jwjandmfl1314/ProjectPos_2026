"""Sales return aggregate (Handle Returns use case)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from .clock import now
from .money import Money, ZERO
from .product import ProductDescription


@dataclass
class ReturnedLineItem:
    product: ProductDescription
    quantity: int
    unit_price: Money  # price actually paid on the original receipt

    def subtotal(self) -> Money:
        return self.unit_price.multiply(self.quantity)

    @property
    def item_id(self) -> str:
        return str(self.product.item_id)


@dataclass
class SalesReturn:
    id: Optional[int] = None
    original_sale_id: Optional[int] = None
    created_at: datetime = field(default_factory=now)
    cashier: str = "cashier01"
    reason: str = "Customer changed mind"
    line_items: List[ReturnedLineItem] = field(default_factory=list)

    def add_line_item(self, product: ProductDescription, quantity: int, unit_price: Money) -> None:
        for line in self.line_items:
            if line.item_id == str(product.item_id):
                line.quantity += quantity
                return
        self.line_items.append(
            ReturnedLineItem(product=product, quantity=quantity, unit_price=unit_price)
        )

    def refund_total(self) -> Money:
        """Information Expert: the return owns its lines and their prices."""
        total = ZERO
        for line in self.line_items:
            total = total.add(line.subtotal())
        return total

    def item_count(self) -> int:
        return sum(line.quantity for line in self.line_items)

    def quantity_returned(self, item_id: str) -> int:
        return sum(l.quantity for l in self.line_items if l.item_id == item_id)
