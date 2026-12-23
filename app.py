"""Application entry point / composition root of the PoS system."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from flask import Flask, redirect, render_template, request, session, url_for

from pos.application.handle_returns_controller import HandleReturnsController
from pos.application.payment_factory import PaymentFactory
from pos.application.process_sale_controller import ProcessSaleController
from pos.application.register import Register
from pos.domain.inventory import Inventory
from pos.domain.money import Money
from pos.persistence.db import init_db
from pos.persistence.product_catalog import ProductCatalog
from pos.persistence.repositories import ReturnRepository, SaleRepository
from pos.technical_services.payment_gateway import CardTerminalAdapter
from pos.technical_services.receipt import ReceiptFormatter

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("POS_DB", str(BASE_DIR / "data" / "pos.db"))


def build_register(db_path: str = DB_PATH) -> tuple[Register, ProductCatalog, Inventory, SaleRepository]:
    """Wire the layers together.  The only place that knows concrete classes."""
    init_db(db_path)
    catalog = ProductCatalog(db_path)
    inventory = Inventory({str(p.item_id): p for p in catalog.all()})
    sale_repository = SaleRepository(db_path, catalog)
    return_repository = ReturnRepository(db_path)

    payment_factory = PaymentFactory(CardTerminalAdapter())
    sale_controller = ProcessSaleController(catalog, inventory, sale_repository, payment_factory)
    return_controller = HandleReturnsController(catalog, inventory, sale_repository, return_repository)
    register = Register(sale_controller, return_controller)
    return register, catalog, inventory, sale_repository


def create_app(db_path: str = DB_PATH) -> Flask:
    app = Flask(__name__, static_folder="pos/ui/static", template_folder="pos/ui/templates")
    app.secret_key = os.environ.get("POS_SECRET", "pos-demo-secret")

    register, catalog, inventory, sale_repository = build_register(db_path)
    formatter = ReceiptFormatter()
    app.config["POS"] = {
        "register": register,
        "catalog": catalog,
        "inventory": inventory,
        "sales": sale_repository,
        "formatter": formatter,
    }

    def sid() -> str:
        if "sid" not in session:
            session["sid"] = uuid.uuid4().hex
        return session["sid"]

    @app.context_processor
    def inject_globals():
        return {"cashier": "cashier01", "today": "2026-01-19"}

    # ---------------- Process Sale ----------------
    @app.get("/")
    def pos():
        reg = app.config["POS"]["register"]
        till = reg.session(sid())
        return render_template(
            "register.html",
            sale=till.sale,
            products=catalog.all(),
            active="sale",
            message=request.args.get("message"),
        )

    @app.post("/scan")
    def scan():
        reg = app.config["POS"]["register"]
        barcode = request.form.get("barcode", "").strip()
        qty = int(request.form.get("quantity") or 1)
        try:
            reg.scan(sid(), barcode, qty)
        except Exception as exc:  # POSError subclasses carry cashier-safe text
            return redirect(url_for("pos", message=str(exc)))
        return redirect(url_for("pos"))

    @app.post("/remove")
    def remove():
        reg = app.config["POS"]["register"]
        reg.remove(sid(), request.form["item_id"])
        return redirect(url_for("pos"))

    @app.post("/pricing")
    def pricing():
        reg = app.config["POS"]["register"]
        reg.set_pricing(sid(), request.form.get("pricing", "standard"))
        return redirect(url_for("pos"))

    @app.get("/checkout")
    def checkout():
        reg = app.config["POS"]["register"]
        till = reg.session(sid())
        if not till.sale.line_items:
            return redirect(url_for("pos", message="Basket is empty"))
        return render_template("checkout.html", sale=till.sale, active="sale")

    @app.post("/pay")
    def pay():
        reg = app.config["POS"]["register"]
        method = request.form.get("method", "CASH").upper()
        till = reg.session(sid())
        try:
            if method == "CASH":
                tendered = Money.of(request.form.get("tendered") or "0")
            else:
                tendered = till.sale.total()
            sale = reg.checkout(sid(), method, tendered)
        except Exception as exc:
            return redirect(url_for("checkout", message=str(exc)))
        return render_template(
            "receipt.html",
            sale=sale,
            receipt=formatter.format_sale(sale),
            active="sale",
        )

    # ---------------- Handle Returns ----------------
    @app.get("/returns")
    def returns():
        reg = app.config["POS"]["register"]
        till = reg.session(sid())
        return render_template(
            "returns.html",
            till=till,
            sales=sale_repository.recent(8),
            active="return",
            message=request.args.get("message"),
        )

    @app.post("/returns/start")
    def returns_start():
        reg = app.config["POS"]["register"]
        try:
            reg.begin_return(sid(), int(request.form.get("receipt_id") or 0))
        except Exception as exc:
            return redirect(url_for("returns", message=str(exc)))
        return redirect(url_for("returns"))

    @app.post("/returns/add")
    def returns_add():
        reg = app.config["POS"]["register"]
        try:
            reg.add_return_item(
                sid(), request.form["item_id"], int(request.form.get("quantity") or 1)
            )
        except Exception as exc:
            return redirect(url_for("returns", message=str(exc)))
        return redirect(url_for("returns"))

    @app.post("/returns/commit")
    def returns_commit():
        reg = app.config["POS"]["register"]
        try:
            sales_return = reg.commit_return(sid())
        except Exception as exc:
            return redirect(url_for("returns", message=str(exc)))
        return render_template(
            "refund.html",
            sales_return=sales_return,
            voucher=formatter.format_return(sales_return),
            active="return",
        )

    # ---------------- Back office ----------------
    @app.get("/inventory")
    def stock():
        return render_template("inventory.html", products=inventory.all_products(), active="stock")

    @app.get("/sales")
    def sales():
        return render_template(
            "sales.html",
            sales=sale_repository.recent(20),
            returns_count=0,
            active="sales",
        )

    @app.get("/reset")
    def reset():
        """Demo helper: start a fresh basket (used by the video demo)."""
        reg = app.config["POS"]["register"]
        reg.reset_sale(sid())
        return redirect(url_for("pos"))

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
