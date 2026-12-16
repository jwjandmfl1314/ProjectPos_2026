"""Receipt formatting: a small technical service shared by UI and reports."""

from __future__ import annotations

from typing import List

from ..domain.money import Money
from ..domain.returns import SalesReturn
from ..domain.sale import Sale


class ReceiptFormatter:
    """Turns a Sale / SalesReturn into plain text (used by the receipt view)."""

    WIDTH = 40

    def _line(self, char: str = "-") -> str:
        return char * self.WIDTH

    def _row(self, left: str, right: str) -> str:
        space = max(1, self.WIDTH - len(left) - len(right))
        return f"{left}{' ' * space}{right}"

    def format_sale(self, sale: Sale) -> str:
        out: List[str] = [
            "SUPERMARKET POS - RECEIPT".center(self.WIDTH),
            self._line("="),
            self._row(f"Receipt No.: {sale.id or '-'}", sale.created_at.strftime("%Y-%m-%d %H:%M")),
            self._row(f"Cashier: {sale.cashier}", f"Items: {sale.item_count()}"),
            self._line(),
        ]
        for line in sale.line_items:
            out.append(line.product.name[:26])
            out.append(self._row(f"  {line.quantity} x {line.unit_price}", str(line.subtotal())))
        out.append(self._line())
        out.append(self._row("Subtotal", str(sale.subtotal())))
        if sale.discount().cents:
            out.append(self._row(f"Discount ({sale.pricing_strategy.name})", f"-{sale.discount()}"))
        out.append(self._row("TOTAL", str(sale.total())))
        if sale.payment is not None:
            out.append(self._row(f"Paid ({sale.payment.method})", str(sale.payment.amount())))
            out.append(self._row("Change", str(sale.change_due())))
            if sale.payment.auth_code:
                out.append(self._row("Auth code", sale.payment.auth_code))
        out.append(self._line("="))
        out.append("Thank you, come again!".center(self.WIDTH))
        return "\n".join(out)

    def format_return(self, sales_return: SalesReturn) -> str:
        out: List[str] = [
            "REFUND VOUCHER".center(self.WIDTH),
            self._line("="),
            self._row(f"Refund No.: {sales_return.id or '-'}", sales_return.created_at.strftime("%Y-%m-%d %H:%M")),
            self._row(f"Original sale: {sales_return.original_sale_id}", f"Items: {sales_return.item_count()}"),
            self._line(),
        ]
        for line in sales_return.line_items:
            out.append(line.product.name[:26])
            out.append(self._row(f"  {line.quantity} x {line.unit_price}", str(line.subtotal())))
        out.append(self._line())
        out.append(self._row("REFUND TOTAL", str(sales_return.refund_total())))
        out.append(self._row("Method", "CASH"))
        out.append(self._line("="))
        return "\n".join(out)
