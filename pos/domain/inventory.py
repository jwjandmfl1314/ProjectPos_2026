"""Inventory: the only object allowed to change stock levels."""

from __future__ import annotations

from typing import Dict

from .product import ItemId, ProductDescription
from .returns import SalesReturn
from .sale import Sale


class Inventory:
    """Pure Domain Service that keeps stock consistent.

    Both use cases funnel through here, which is why neither Sale nor
    SalesReturn writes to ProductDescription.stock directly (High Cohesion /
    Protected Variations).
    """

    def __init__(self, products: Dict[str, ProductDescription]) -> None:
        self._products = products

    def product(self, item_id: str) -> ProductDescription:
        product = self._products.get(item_id)
        if product is None:
            raise KeyError(f"unknown item id: {item_id}")
        return product

    def available(self, item_id: str) -> int:
        return self.product(item_id).stock

    def apply_sale(self, sale: Sale) -> None:
        for line in sale.line_items:
            product = self.product(line.item_id)
            if product.stock < line.quantity:
                raise ValueError(f"not enough stock for {product.name}")
            product.stock -= line.quantity

    def apply_return(self, sales_return: SalesReturn) -> None:
        for line in sales_return.line_items:
            self.product(line.item_id).stock += line.quantity

    def all_products(self):
        return sorted(self._products.values(), key=lambda p: p.name)

    def low_stock(self, threshold: int = 10):
        return [p for p in self.all_products() if p.stock <= threshold]
