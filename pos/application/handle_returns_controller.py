"""HandleReturnsController - use-case controller for Handle Returns."""

from __future__ import annotations

from typing import Dict

from ..domain.inventory import Inventory
from ..domain.product import ItemId, ProductDescription
from ..domain.returns import SalesReturn
from ..persistence.product_catalog import ProductCatalog
from ..persistence.repositories import ReturnRepository, SaleRepository
from .errors import ReturnNotAllowedError, UnknownItemError


class HandleReturnsController:
    """Validates a return against the original receipt before it is recorded.

    Rules (from the use case text):
      R1  the receipt must exist;
      R2  the item must appear on that receipt;
      R3  the returned quantity may not exceed purchased minus already
          refunded quantity;
      R4  the refund is calculated with the price paid on the receipt.
    """

    def __init__(
        self,
        catalog: ProductCatalog,
        inventory: Inventory,
        sale_repository: SaleRepository,
        return_repository: ReturnRepository,
    ) -> None:
        self._catalog = catalog
        self._inventory = inventory
        self._sale_repository = sale_repository
        self._return_repository = return_repository

    def start_return(self, receipt_id: int, cashier: str = "cashier01") -> tuple[SalesReturn, dict]:
        sale = self._sale_repository.get(int(receipt_id))
        if sale is None:
            raise ReturnNotAllowedError(f"Receipt {receipt_id} not found")
        already = self._return_repository.returned_quantities(sale.id)
        available: Dict[str, dict] = {}
        for line in sale.line_items:
            refunded = already.get(line.item_id, 0)
            available[line.item_id] = {
                "name": line.product.name,
                "purchased": line.quantity,
                "returned": refunded,
                "left": line.quantity - refunded,
                "unit_price": line.unit_price,
            }
        if not any(item["left"] > 0 for item in available.values()):
            raise ReturnNotAllowedError("Every item on this receipt has already been returned")
        sales_return = SalesReturn(original_sale_id=sale.id, cashier=cashier)
        return sales_return, available

    def add_return_item(
        self,
        sales_return: SalesReturn,
        receipt_items: Dict[str, dict],
        item_id: str,
        quantity: int = 1,
    ) -> None:
        if quantity <= 0:
            raise ReturnNotAllowedError("Quantity must be at least 1")
        if item_id not in receipt_items:
            raise ReturnNotAllowedError("That item is not on the loaded receipt")
        remaining = receipt_items[item_id]["left"] - sales_return.quantity_returned(item_id)
        if remaining <= 0:
            raise ReturnNotAllowedError("This item can no longer be returned")
        if quantity > remaining:
            raise ReturnNotAllowedError(
                f"Only {remaining} unit(s) of this item can still be returned"
            )
        product = self._catalog.get(item_id)
        sale = self._sale_repository.get(sales_return.original_sale_id)
        if sale is None:
            raise ReturnNotAllowedError("Original sale has disappeared")
        paid_line = next((l for l in sale.line_items if l.item_id == item_id), None)
        if paid_line is None:
            raise UnknownItemError(f"Item {item_id} is not on this receipt")
        # the refund uses the price actually paid, not today's shelf price
        sales_return.add_line_item(paid_line.product, quantity, paid_line.unit_price)
        sales_return.reason = sales_return.reason  # unchanged

    def finish_return(self, sales_return: SalesReturn) -> SalesReturn:
        if not sales_return.line_items:
            raise ReturnNotAllowedError("Select at least one item to return")
        self._inventory.apply_return(sales_return)
        sales_return.id = self._return_repository.save(sales_return)
        for line in sales_return.line_items:
            self._catalog.save_stock(line.product)
        return sales_return
