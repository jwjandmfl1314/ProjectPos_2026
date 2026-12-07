"""ProductCatalog: mapper/repository between ProductDescription and SQLite."""

from __future__ import annotations

from typing import Dict, List, Optional

from ..domain.money import Money
from ..domain.product import ItemId, ProductDescription
from .db import connect


class ProductCatalog:
    """Loads and stores ProductDescriptions and maintains the in-memory cache.

    It is the Information Expert for "which product has this barcode", so
    controllers ask it instead of querying the database themselves.
    """

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._cache: Dict[str, ProductDescription] = {}
        self._loaded = False

    # ---------- queries ----------
    def _ensure_loaded(self) -> None:
        if not self._loaded:
            self.reload()

    def reload(self) -> None:
        with connect(self._db_path) as conn:
            rows = conn.execute("SELECT * FROM product ORDER BY name").fetchall()
        self._cache = {
            row["item_id"]: ProductDescription(
                item_id=ItemId(row["item_id"]),
                name=row["name"],
                unit_price=Money(row["unit_price_cents"]),
                category=row["category"],
                stock=row["stock"],
            )
            for row in rows
        }
        self._loaded = True

    def get(self, item_id: str) -> Optional[ProductDescription]:
        self._ensure_loaded()
        return self._cache.get(str(item_id).strip())

    def all(self) -> List[ProductDescription]:
        self._ensure_loaded()
        return sorted(self._cache.values(), key=lambda p: p.name)

    def search(self, keyword: str) -> List[ProductDescription]:
        self._ensure_loaded()
        keyword = keyword.strip().lower()
        return [
            p for p in self.all()
            if keyword in p.name.lower() or keyword in str(p.item_id)
        ]

    # ---------- commands ----------
    def save_stock(self, product: ProductDescription) -> None:
        with connect(self._db_path) as conn:
            conn.execute(
                "UPDATE product SET stock = ? WHERE item_id = ?",
                (product.stock, str(product.item_id)),
            )
            conn.commit()

    def save(self, product: ProductDescription) -> None:
        """Insert or update a product description."""
        with connect(self._db_path) as conn:
            conn.execute(
                "INSERT INTO product (item_id, name, unit_price_cents, category, stock)"
                " VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT(item_id) DO UPDATE SET name=excluded.name,"
                " unit_price_cents=excluded.unit_price_cents,"
                " category=excluded.category, stock=excluded.stock",
                (
                    str(product.item_id),
                    product.name,
                    product.unit_price.cents,
                    product.category,
                    product.stock,
                ),
            )
            conn.commit()
        self._cache[str(product.item_id)] = product
