"""Matching misspelt products and loose pack sizes, and the questions the bot asks."""

import pytest

from app.agents.matching import match_pack, match_product, repair
from app.models import (
    IntakeIntent,
    IntakeItem,
    IntakeResult,
    ProductRef,
    StockIn,
)

PRODUCTS = [
    ProductRef(product_id=1, name="Mango Pickle", pack_sizes=["200 g jar", "500 g jar"]),
    ProductRef(product_id=2, name="Rice Chakli", pack_sizes=["250 g pack"]),
    ProductRef(product_id=3, name="Spiced Peanut Mix", pack_sizes=["100 g pouch"]),
    ProductRef(product_id=4, name="Lime Pickle", pack_sizes=["200 g jar"]),
]


@pytest.mark.parametrize(
    "written, expected",
    [
        ("Mango Pickle", "Mango Pickle"),
        ("mangoe pickels", "Mango Pickle"),
        ("mango", "Mango Pickle"),
        ("mango pickle jars", "Mango Pickle"),
        ("chaklis", "Rice Chakli"),
        ("peanuts", "Spiced Peanut Mix"),
        ("lime pickel", "Lime Pickle"),
    ],
)
def test_misspelt_products_are_matched(written, expected):
    assert match_product(written, PRODUCTS).name == expected


@pytest.mark.parametrize("written", ["pickle", "lemon pickle", "masala peanut", "xyz", "", None])
def test_unclear_or_unknown_products_are_not_guessed(written):
    """'pickle' could be two products; 'lemon pickle' isn't sold. Ask, don't guess."""
    assert match_product(written, PRODUCTS) is None


@pytest.mark.parametrize(
    "written, expected",
    [
        ("500 g jar", "500 g jar"),
        ("500g", "500 g jar"),
        ("500 gm", "500 g jar"),
        ("half kg", "500 g jar"),
        ("0.5 kg", "500 g jar"),
        ("200", "200 g jar"),
        (None, None),  # two packs: must ask
        ("1 kg", None),  # no such pack
        ("jar", None),  # both are jars
    ],
)
def test_pack_sizes_are_matched(written, expected):
    assert match_pack(written, PRODUCTS[0]) == expected


def test_a_product_with_one_pack_needs_no_pack_in_the_message():
    assert match_pack(None, PRODUCTS[1]) == "250 g pack"


def test_repair_fills_what_the_ai_left_empty_and_drops_those_codes():
    ai = IntakeResult(
        intent=IntakeIntent.new_order,
        items=[IntakeItem(product_name_raw="mangoe pickels", pack_size_label="500g", quantity=2)],
        buyer_name="Aarav Kumar",
        delivery_date="2026-12-21",
        missing_fields=["pack_size", "buyer_name", "product", "buyer_phone"],
    )
    fixed = repair(ai, PRODUCTS)

    assert fixed.items[0].product_id == 1
    assert fixed.items[0].pack_size_label == "500 g jar"
    assert fixed.missing_fields == ["buyer_phone"]


def test_repair_matches_stock_too():
    ai = IntakeResult(
        intent=IntakeIntent.add_stock,
        stock=StockIn(product_name_raw="chaklis", quantity=10),
        missing_fields=["pack_size"],
    )
    fixed = repair(ai, PRODUCTS)

    assert (fixed.stock.product_id, fixed.stock.pack_size_label) == (2, "250 g pack")
    assert fixed.missing_fields == []


def test_repair_never_keeps_a_product_id_that_isnt_the_sellers():
    ai = IntakeResult(
        intent=IntakeIntent.new_order,
        items=[IntakeItem(product_id=99, product_name_raw="caviar", quantity=1)],
    )
    assert repair(ai, PRODUCTS).items[0].product_id is None
