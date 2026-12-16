"""Low-stock levels and warnings on the website, and stock in the assistant chat."""

import re

from helpers import (
    api,
    api_token,
    body_text,
    button,
    click,
    go,
    type_into,
    wait,
    wait_for_text,
    xpath_text,
)
from selenium.webdriver.common.by import By

PACK = "Mango Pickle · 500 g jar"


def _level_box(driver, label):
    product, pack = label.split(" · ")
    return driver.find_element(
        By.CSS_SELECTOR, f"input[aria-label='Alert level for {product} {pack}']"
    )


def _row(driver, label):
    return driver.find_element(
        By.XPATH,
        "//section[.//h2[normalize-space()='Low-Stock Alerts']]"
        f"//tr[contains(., {xpath_text(label)})]",
    )


def _sellable(driver, label):
    return int(
        re.match(r"\d+", _row(driver, label).find_elements(By.TAG_NAME, "td")[1].text).group()
    )


def test_dashboard_pending_orders_counts_open_orders(seller):
    status, orders = api("/api/orders", token=api_token())
    assert status == 200
    open_states = {"awaiting_buyer_phone", "awaiting_confirm", "short", "label_pending"}
    expected = sum(o["status"] in open_states for o in orders)
    go(seller, "/seller")
    wait_for_text(seller, "Pending Orders")
    card = seller.find_element(
        By.XPATH, "//*[normalize-space()='Pending Orders']/ancestor::div[1]/.."
    )
    assert int(next(w for w in card.text.split() if w.isdigit())) == expected


def test_dashboard_low_stock_uses_alert_levels(seller):
    go(seller, "/seller")
    text = wait_for_text(seller, "Low Stock Alert")
    assert "Alert below" in text
    assert "below the alert level" in text or "Every pack is above its alert level" in text


def test_stock_page_lists_every_pack_with_its_level(seller):
    go(seller, "/seller/stock")
    text = wait_for_text(seller, "Low-Stock Alerts")
    for label in ["Mango Pickle · 200 g jar", PACK, "Rice Chakli · 250 g pack"]:
        assert label in text
    assert _level_box(seller, PACK).get_attribute("value").isdigit()


def test_raising_a_level_above_the_stock_warns_and_is_kept(seller):
    go(seller, "/seller/stock")
    wait_for_text(seller, "Low-Stock Alerts")
    original = _level_box(seller, PACK).get_attribute("value")
    above = _sellable(seller, PACK) + 5
    try:
        type_into(_level_box(seller, PACK), above)
        click(seller, button(seller, "Save", _row(seller, PACK)))
        wait_for_text(seller, "Low stock")
        seller.refresh()
        wait_for_text(seller, "Low-Stock Alerts")
        assert _level_box(seller, PACK).get_attribute("value") == str(above)
        assert "low" in _row(seller, PACK).text
    finally:
        type_into(_level_box(seller, PACK), original)
        click(seller, button(seller, "Save", _row(seller, PACK)))
        wait(seller).until(lambda d: "Saved" in body_text(d) or "Low stock" in body_text(d))


def test_a_negative_level_is_refused(seller):
    go(seller, "/seller/stock")
    wait_for_text(seller, "Low-Stock Alerts")
    original = _level_box(seller, PACK).get_attribute("value")
    type_into(_level_box(seller, PACK), "-3")
    click(seller, button(seller, "Save", _row(seller, PACK)))
    wait_for_text(seller, "Enter a whole number of 0 or more.")
    seller.refresh()
    wait_for_text(seller, "Low-Stock Alerts")
    assert _level_box(seller, PACK).get_attribute("value") == original


def test_assistant_shows_stock(seller):
    go(seller, "/seller/assistant")
    wait_for_text(seller, "Namaste!")
    type_into(seller.find_element(By.CSS_SELECTOR, "input[aria-label='Message']"), "stock")
    click(seller, button(seller, "Send"))
    text = wait_for_text(seller, "📦 Your stock (packs you can sell)", seconds=60)
    assert "Mango Pickle 200 g jar:" in text


def test_assistant_sets_an_alert_level(seller):
    go(seller, "/seller/assistant")
    wait_for_text(seller, "Namaste!")
    type_into(
        seller.find_element(By.CSS_SELECTOR, "input[aria-label='Message']"),
        "alert me when rice chakli is below 4",
    )
    click(seller, button(seller, "Send"))
    wait_for_text(seller, "I'll warn you when Rice Chakli 250 g pack goes below 4.", seconds=60)
    go(seller, "/seller/stock")
    wait_for_text(seller, "Low-Stock Alerts")
    assert _level_box(seller, "Rice Chakli · 250 g pack").get_attribute("value") == "4"
