"""Register: session-scoped Facade the UI talks to (one per till)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Optional

from ..domain.money import Money
from ..domain.returns import SalesReturn
from ..domain.sale import Sale
from .handle_returns_controller import HandleReturnsController
from .process_sale_controller import ProcessSaleController


@dataclass
class TillSession:
    sale: Sale
    pending_return: Optional[SalesReturn] = None
    receipt_items: Dict[str, dict] = field(default_factory=dict)
    original_receipt: Optional[int] = None
    last_receipt: Optional[str] = None
    last_refund: Optional[str] = None


class Register:
    """Keeps the in-progress state of each till and exposes one method per
    cashier gesture, so the web layer contains no business logic at all."""

    def __init__(
        self,
        sale_controller: ProcessSaleController,
        return_controller: HandleReturnsController,
    ) -> None:
        self.sale_controller = sale_controller
        self.return_controller = return_controller
        self._sessions: Dict[str, TillSession] = {}

    # ---------- session ----------
    def session(self, sid: str, cashier: str = "cashier01") -> TillSession:
        if sid not in self._sessions:
            self._sessions[sid] = TillSession(sale=self.sale_controller.start_sale(cashier))
        return self._sessions[sid]

    def reset_sale(self, sid: str, cashier: str = "cashier01") -> Sale:
        till = self.session(sid, cashier)
        till.sale = self.sale_controller.start_sale(cashier)
        return till.sale

    # ---------- Process Sale ----------
    def scan(self, sid: str, barcode: str, quantity: int) -> Sale:
        till = self.session(sid)
        self.sale_controller.enter_item(till.sale, barcode, quantity)
        return till.sale

    def remove(self, sid: str, item_id: str) -> Sale:
        till = self.session(sid)
        self.sale_controller.remove_item(till.sale, item_id)
        return till.sale

    def set_pricing(self, sid: str, key: str) -> None:
        till = self.session(sid)
        self.sale_controller.select_pricing(till.sale, key)

    def checkout(self, sid: str, method: str, tendered: Money):
        till = self.session(sid)
        sale = self.sale_controller.make_payment(till.sale, method, tendered)
        till.sale = self.sale_controller.start_sale(sale.cashier)
        return sale

    # ---------- Handle Returns ----------
    def begin_return(self, sid: str, receipt_id: int) -> TillSession:
        till = self.session(sid)
        sales_return, items = self.return_controller.start_return(receipt_id)
        till.pending_return = sales_return
        till.receipt_items = items
        till.original_receipt = receipt_id
        return till

    def add_return_item(self, sid: str, item_id: str, quantity: int) -> TillSession:
        till = self.session(sid)
        assert till.pending_return is not None
        self.return_controller.add_return_item(
            till.pending_return, till.receipt_items, item_id, quantity
        )
        return till

    def commit_return(self, sid: str) -> SalesReturn:
        till = self.session(sid)
        assert till.pending_return is not None
        done = self.return_controller.finish_return(till.pending_return)
        till.last_refund = None
        till.pending_return = None
        till.receipt_items = {}
        return done
