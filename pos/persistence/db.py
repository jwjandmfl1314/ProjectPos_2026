"""SQLite connection, schema and demo data (persistence layer)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS product (
    item_id          TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    category         TEXT NOT NULL DEFAULT 'General',
    stock            INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS sale (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at       TEXT NOT NULL,
    cashier          TEXT NOT NULL,
    pricing          TEXT NOT NULL,
    subtotal_cents   INTEGER NOT NULL,
    discount_cents   INTEGER NOT NULL,
    total_cents      INTEGER NOT NULL,
    payment_method   TEXT NOT NULL,
    tendered_cents   INTEGER NOT NULL,
    auth_code        TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS sale_line (
    sale_id          INTEGER NOT NULL REFERENCES sale(id),
    item_id          TEXT NOT NULL,
    name             TEXT NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    quantity         INTEGER NOT NULL,
    PRIMARY KEY (sale_id, item_id)
);

CREATE TABLE IF NOT EXISTS sales_return (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    original_sale_id INTEGER REFERENCES sale(id),
    created_at       TEXT NOT NULL,
    cashier          TEXT NOT NULL,
    reason           TEXT NOT NULL,
    refund_cents     INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS return_line (
    return_id        INTEGER NOT NULL REFERENCES sales_return(id),
    item_id          TEXT NOT NULL,
    name             TEXT NOT NULL,
    unit_price_cents INTEGER NOT NULL,
    quantity         INTEGER NOT NULL,
    PRIMARY KEY (return_id, item_id)
);
"""

SEED_PRODUCTS = [
    ("6901028089296", "Marlboro Ice Blast", 25.00, "Tobacco", 60),
    ("6920202888001", "Nongfu Spring 550ml", 2.00, "Beverage", 240),
    ("6921168509256", "Coca-Cola 500ml", 3.50, "Beverage", 180),
    ("6925303721463", "Uni-President Iced Tea", 4.00, "Beverage", 150),
    ("6902083891319", "Lay's Chips Classic", 6.50, "Snacks", 96),
    ("6924743915824", "Oreo Biscuit 116g", 7.90, "Snacks", 80),
    ("6923450656181", "Yili Pure Milk 250ml", 3.20, "Dairy", 120),
    ("6907992512936", "Master Kong Instant Noodles", 4.50, "Instant Food", 200),
    ("6925495186873", "Dove Chocolate 43g", 9.90, "Snacks", 64),
    ("6972345610018", "Sunsilk Shampoo 200ml", 24.90, "Daily Use", 40),
    ("6972345610025", "Tissue Pack (3 pcs)", 11.90, "Daily Use", 70),
    ("6972345610032", "Banana (500g)", 6.80, "Fresh", 35),
]


def connect(db_path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str | Path, seed: bool = True) -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with connect(db_path) as conn:
        conn.executescript(SCHEMA)
        if seed:
            count = conn.execute("SELECT COUNT(*) AS n FROM product").fetchone()["n"]
            if count == 0:
                conn.executemany(
                    "INSERT INTO product (item_id, name, unit_price_cents, category, stock)"
                    " VALUES (?, ?, ?, ?, ?)",
                    [(i, n, int(round(p * 100)), c, s) for i, n, p, c, s in SEED_PRODUCTS],
                )
        conn.commit()
