"""Repositories for sales and returns."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from ..domain.money import Money
from ..domain.payment import CardPayment, CashPayment
from ..domain.product import ItemId, ProductDescription
from ..domain.returns import SalesReturn
from ..domain.sale import Sale, SalesLineItem
from .db import connect
from .product_catalog import ProductCatalog


class SaleRepository:
    """Stores completed Sales and rebuilds them (Data Mapper)."""

    def __init__(self, db_path: str, catalog: ProductCatalog) -> None:
        self._db_path = db_path
        self._catalog = catalog

    def save(self, sale: Sale) -> int:
        with connect(self._db_path) as conn:
            cur = conn.execute(
                "INSERT INTO sale (created_at, cashier, pricing, subtotal_cents,"
                " discount_cents, total_cents, payment_method, tendered_cents, auth_code)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    sale.created_at.isoformat(sep=" ", timespec="seconds"),
                    sale.cashier,
                    sale.pricing_strategy.name,
                    sale.subtotal().cents,
                    sale.discount().cents,
                    sale.total().cents,
                    sale.payment.method if sale.payment else "UNPAID",
                    sale.payment.amount().cents if sale.payment else 0,
                    sale.payment.auth_code if sale.payment else "",
                ),
            )
            sale_id = int(cur.lastrowid)
            conn.executemany(
                "INSERT INTO sale_line (sale_id, item_id, name, unit_price_cents, quantity)"
                " VALUES (?,?,?,?,?)",
                [
                    (sale_id, l.item_id, l.product.name, l.unit_price.cents, l.quantity)
                    for l in sale.line_items
                ],
            )
            conn.commit()
        return sale_id

    def get(self, sale_id: int) -> Optional[Sale]:
        with connect(self._db_path) as conn:
            row = conn.execute("SELECT * FROM sale WHERE id = ?", (sale_id,)).fetchone()
            if row is None:
                return None
            lines = conn.execute(
                "SELECT * FROM sale_line WHERE sale_id = ? ORDER BY name", (sale_id,)
            ).fetchall()
        sale = Sale(
            id=row["id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            cashier=row["cashier"],
            is_complete=True,
        )
        for l in lines:
            product = self._catalog.get(l["item_id"]) or ProductDescription(
                item_id=ItemId(l["item_id"]), name=l["name"], unit_price=Money(l["unit_price_cents"])
            )
            sale.line_items.append(
                SalesLineItem(product=product, quantity=l["quantity"])
            )
        return sale

    def recent(self, limit: int = 20) -> List[dict]:
        with connect(self._db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM sale ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(r) for r in rows]

    def count(self) -> int:
        with connect(self._db_path) as conn:
            return int(conn.execute("SELECT COUNT(*) AS n FROM sale").fetchone()["n"])


class ReturnRepository:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path

    def save(self, sales_return: SalesReturn) -> int:
        with connect(self._db_path) as conn:
            cur = conn.execute(
                "INSERT INTO sales_return (original_sale_id, created_at, cashier, reason,"
                " refund_cents) VALUES (?,?,?,?,?)",
                (
                    sales_return.original_sale_id,
                    sales_return.created_at.isoformat(sep=" ", timespec="seconds"),
                    sales_return.cashier,
                    sales_return.reason,
                    sales_return.refund_total().cents,
                ),
            )
            return_id = int(cur.lastrowid)
            conn.executemany(
                "INSERT INTO return_line (return_id, item_id, name, unit_price_cents, quantity)"
                " VALUES (?,?,?,?,?)",
                [
                    (return_id, l.item_id, l.product.name, l.unit_price.cents, l.quantity)
                    for l in sales_return.line_items
                ],
            )
            conn.commit()
        return return_id

    def returned_quantities(self, sale_id: int) -> Dict[str, int]:
        """Already refunded quantity per item for a given receipt."""
        with connect(self._db_path) as conn:
            rows = conn.execute(
                "SELECT rl.item_id, SUM(rl.quantity) AS qty FROM return_line rl"
                " JOIN sales_return r ON r.id = rl.return_id"
                " WHERE r.original_sale_id = ? GROUP BY rl.item_id",
                (sale_id,),
            ).fetchall()
        return {r["item_id"]: int(r["qty"]) for r in rows}
