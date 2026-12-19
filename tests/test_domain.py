"""Domain tests for Money, Sale, SalesLineItem and pricing strategies."""

from __future__ import annotations

import pytest

from pos.domain.money import Money
from pos.domain.payment import CashPayment
from pos.domain.pricing import BundlePricing, MemberPricing, StandardPricing
from pos.domain.product import ItemId, ProductDescription
from pos.domain.sale import Sale


def product(name="Coke", price="3.50", stock=50, item_id="1001"):
    return ProductDescription(ItemId(item_id), name, Money.of(price), "Beverage", stock)


def test_money_adds_and_formats():
    total = Money.of("3.50").add(Money.of(6.50))
    assert total.cents == 1000
    assert str(total) == "¥10.00"


def test_money_multiplies_quantity():
    assert Money.of("1.99").multiply(3).cents == 597


def test_line_item_subtotal_uses_unit_price():
    sale = Sale()
    line = sale.add_line_item(product(price="3.50"), 3)
    assert line.subtotal() == Money.of("10.50")


def test_same_product_merges_into_one_line():
    sale = Sale()
    sale.add_line_item(product(), 1)
    sale.add_line_item(product(), 2)
    assert len(sale.line_items) == 1
    assert sale.line_items[0].quantity == 3


def test_sale_total_sums_lines():
    sale = Sale()
    sale.add_line_item(product("Coke", "3.50"), 2)
    sale.add_line_item(product("Chips", "6.50", item_id="1002"), 1)
    assert sale.total() == Money.of("13.50")


def test_member_pricing_takes_five_percent_off():
    sale = Sale(pricing_strategy=MemberPricing())
    sale.add_line_item(product("Coke", "10.00"), 2)
    assert sale.discount() == Money.of("1.00")
    assert sale.total() == Money.of("19.00")


def test_bundle_pricing_only_discounts_lines_of_three_or_more():
    sale = Sale(pricing_strategy=BundlePricing())
    sale.add_line_item(product("Coke", "10.00"), 3)
    sale.add_line_item(product("Chips", "5.00", item_id="1002"), 1)
    assert sale.discount() == Money.of("3.00")


def test_standard_pricing_has_no_discount():
    sale = Sale(pricing_strategy=StandardPricing())
    sale.add_line_item(product("Coke", "10.00"), 1)
    assert sale.discount().cents == 0


def test_cash_payment_must_cover_total():
    sale = Sale()
    sale.add_line_item(product("Coke", "10.00"), 1)
    with pytest.raises(ValueError):
        sale.complete(CashPayment(Money.of("9.99")))
    assert sale.is_complete is False


def test_change_due_is_tendered_minus_total():
    sale = Sale()
    sale.add_line_item(product("Coke", "12.50"), 1)
    sale.complete(CashPayment(Money.of("20.00")))
    assert sale.change_due() == Money.of("7.50")
    assert sale.is_complete is True


def test_empty_sale_cannot_be_completed():
    with pytest.raises(ValueError):
        Sale().complete(CashPayment(Money.of("10.00")))
