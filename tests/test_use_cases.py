"""Use-case level tests for ProcessSaleController and HandleReturnsController."""

from __future__ import annotations

import pytest

from pos.application.errors import OutOfStockError, ReturnNotAllowedError, UnknownItemError
from pos.application.handle_returns_controller import HandleReturnsController
from pos.application.payment_factory import PaymentFactory
from pos.application.process_sale_controller import ProcessSaleController
from pos.domain.inventory import Inventory
from pos.domain.money import Money
from pos.persistence.db import init_db
from pos.persistence.product_catalog import ProductCatalog
from pos.persistence.repositories import ReturnRepository, SaleRepository
from pos.technical_services.payment_gateway import AlwaysApprovedTerminal


COKE = "6921168509256"   # 3.50, stock 180
CHIPS = "6902083891319"  # 6.50, stock 96


@pytest.fixture()
def ctx(tmp_path):
    db = tmp_path / "test.db"
    init_db(str(db))
    catalog = ProductCatalog(str(db))
    inventory = Inventory({str(p.item_id): p for p in catalog.all()})
    sales = SaleRepository(str(db), catalog)
    returns = ReturnRepository(str(db))
    sale_ctl = ProcessSaleController(
        catalog, inventory, sales, PaymentFactory(AlwaysApprovedTerminal())
    )
    return_ctl = HandleReturnsController(catalog, inventory, sales, returns)
    return catalog, inventory, sales, returns, sale_ctl, return_ctl


def test_process_sale_happy_path(ctx):
    catalog, inventory, _, _, sale_ctl, _ = ctx
    sale = sale_ctl.start_sale()
    sale_ctl.enter_item(sale, COKE, 2)
    sale_ctl.enter_item(sale, CHIPS, 1)
    assert sale.total() == Money.of("13.50")

    stock_before = catalog.get(COKE).stock
    completed = sale_ctl.make_payment(sale, "CASH", Money.of("20.00"))

    assert completed.id is not None
    assert completed.is_complete
    assert completed.change_due() == Money.of("6.50")
    assert catalog.get(COKE).stock == stock_before - 2


def test_unknown_barcode_is_rejected(ctx):
    _, _, _, _, sale_ctl, _ = ctx
    sale = sale_ctl.start_sale()
    with pytest.raises(UnknownItemError):
        sale_ctl.enter_item(sale, "0000000000000", 1)


def test_cannot_sell_more_than_stock(ctx):
    _, _, _, _, sale_ctl, _ = ctx
    sale = sale_ctl.start_sale()
    with pytest.raises(OutOfStockError):
        sale_ctl.enter_item(sale, COKE, 999)


def test_card_payment_gets_authorisation_code(ctx):
    _, _, _, _, sale_ctl, _ = ctx
    sale = sale_ctl.start_sale()
    sale_ctl.enter_item(sale, COKE, 1)
    completed = sale_ctl.make_payment(sale, "CARD", sale.total())
    assert completed.payment.method == "CARD"
    assert completed.payment.auth_code == "TEST-OK"


def test_return_restores_stock_and_refunds_price_paid(ctx):
    catalog, _, _, _, sale_ctl, return_ctl = ctx
    sale = sale_ctl.start_sale()
    sale_ctl.enter_item(sale, COKE, 2)
    completed = sale_ctl.make_payment(sale, "CASH", Money.of("10.00"))
    stock_after_sale = catalog.get(COKE).stock

    sales_return, items = return_ctl.start_return(completed.id)
    return_ctl.add_return_item(sales_return, items, COKE, 1)
    assert sales_return.refund_total() == Money.of("3.50")
    done = return_ctl.finish_return(sales_return)

    assert done.id is not None
    assert catalog.get(COKE).stock == stock_after_sale + 1


def test_cannot_return_more_than_was_bought(ctx):
    _, _, _, _, sale_ctl, return_ctl = ctx
    sale = sale_ctl.start_sale()
    sale_ctl.enter_item(sale, CHIPS, 1)
    completed = sale_ctl.make_payment(sale, "CASH", Money.of("10.00"))

    sales_return, items = return_ctl.start_return(completed.id)
    with pytest.raises(ReturnNotAllowedError):
        return_ctl.add_return_item(sales_return, items, CHIPS, 2)


def test_same_item_cannot_be_refunded_twice(ctx):
    _, _, _, _, sale_ctl, return_ctl = ctx
    sale = sale_ctl.start_sale()
    sale_ctl.enter_item(sale, CHIPS, 1)
    completed = sale_ctl.make_payment(sale, "CASH", Money.of("10.00"))

    sales_return, items = return_ctl.start_return(completed.id)
    return_ctl.add_return_item(sales_return, items, CHIPS, 1)
    return_ctl.finish_return(sales_return)

    with pytest.raises(ReturnNotAllowedError):
        return_ctl.start_return(completed.id)


def test_unknown_receipt_is_rejected(ctx):
    _, _, _, _, _, return_ctl = ctx
    with pytest.raises(ReturnNotAllowedError):
        return_ctl.start_return(999)
