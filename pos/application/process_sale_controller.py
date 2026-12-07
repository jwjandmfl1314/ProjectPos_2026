"""ProcessSaleController - use-case controller for Process Sale."""

from __future__ import annotations

from ..domain.inventory import Inventory
from ..domain.money import Money
from ..domain.pricing import BundlePricing, MemberPricing, PricingStrategy, StandardPricing
from ..domain.sale import Sale, SalesLineItem
from ..persistence.product_catalog import ProductCatalog
from ..persistence.repositories import SaleRepository
from .errors import InvalidPaymentError, OutOfStockError, UnknownItemError
from .payment_factory import PaymentFactory

STRATEGIES = {
    "standard": StandardPricing,
    "member": MemberPricing,
    "bundle": BundlePricing,
}


class ProcessSaleController:
    """Receives system events from the UI for the Process Sale use case.

    It is deliberately thin: it coordinates domain objects and repositories
    and never contains pricing or stock rules itself (Controller pattern:
    "delegate the work, do not do the work").
    """

    def __init__(
        self,
        catalog: ProductCatalog,
        inventory: Inventory,
        sale_repository: SaleRepository,
        payment_factory: PaymentFactory,
    ) -> None:
        self._catalog = catalog
        self._inventory = inventory
        self._sale_repository = sale_repository
        self._payment_factory = payment_factory

    # ---------- system operations ----------
    def start_sale(self, cashier: str = "cashier01") -> Sale:
        return Sale(cashier=cashier)

    def enter_item(self, sale: Sale, barcode: str, quantity: int = 1) -> SalesLineItem:
        if quantity <= 0:
            raise UnknownItemError("Quantity must be at least 1")
        product = self._catalog.get(barcode)
        if product is None:
            raise UnknownItemError(f"No product with barcode {barcode}")
        already = sale.quantity_sold(str(product.item_id))
        if product.stock < already + quantity:
            raise OutOfStockError(
                f"Only {product.stock} unit(s) of {product.name} in stock"
            )
        return sale.add_line_item(product, quantity)

    def remove_item(self, sale: Sale, item_id: str) -> None:
        sale.remove_line_item(item_id)

    def select_pricing(self, sale: Sale, key: str) -> PricingStrategy:
        strategy_cls = STRATEGIES.get(key.lower(), StandardPricing)
        sale.pricing_strategy = strategy_cls()
        return sale.pricing_strategy

    def make_payment(self, sale: Sale, method: str, tendered: Money) -> Sale:
        if not sale.line_items:
            raise InvalidPaymentError("The basket is empty")
        if method.upper() == PaymentFactory.CASH and tendered.cents < sale.total().cents:
            raise InvalidPaymentError("Cash tendered is less than the total due")
        payment = self._payment_factory.create(method, tendered)
        sale.complete(payment)          # domain decides what "complete" means
        self._inventory.apply_sale(sale)  # Domain Service keeps stock consistent
        sale.id = self._sale_repository.save(sale)
        for line in sale.line_items:
            self._catalog.save_stock(line.product)
        return sale

    # ---------- queries ----------
    def find_products(self, keyword: str):
        return self._catalog.search(keyword) if keyword else self._catalog.all()

    def total(self, sale: Sale) -> Money:
        return sale.total()
