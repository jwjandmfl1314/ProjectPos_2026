"""Product description and item identity (domain layer)."""

from __future__ import annotations

from dataclasses import dataclass, field

from .money import Money


@dataclass(frozen=True)
class ItemId:
    """Barcode / SKU of an item.  Value object."""

    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            raise ValueError("ItemId must not be empty")

    def __str__(self) -> str:
        return self.value


@dataclass
class ProductDescription:
    """What a barcode refers to: name, price, stock level, category.

    A ProductDescription describes an item; it is not the physical item
    itself.  Stock is kept here because the store sells a single unit of
    measure per description and it keeps the model small, while the
    Inventory class remains the single writer of that number.
    """

    item_id: ItemId
    name: str
    unit_price: Money
    category: str = "General"
    stock: int = 0

    def is_available(self, quantity: int = 1) -> bool:
        return self.stock >= quantity

    def __str__(self) -> str:
        return f"{self.name} ({self.item_id})"
