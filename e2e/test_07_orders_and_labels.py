"""Orders from start to finish: create, confirm, labels, approve, download, deliver, cancel.

These tests run in order and share the orders they create.
"""

import datetime
import os

import pytest
from helpers import (
    API_URL,
    accept_alert,
    body_text,
    button,
    click,
    go,
    set_value,
    type_into,
    wait,
    wait_for_download,
    wait_for_text,
    xpath_text,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select


@pytest.fixture(scope="module")
def buyer(run_id):
    return f"Selenium Mart {run_id}"


@pytest.fixture(scope="module")
def other_buyer(run_id):
    return f"Cancel Kirana {run_id}"


def _phone(run_id, n):
    """A phone number only this run uses (the app finds buyers by phone)."""
    return f"9{n}{int(run_id, 16):08d}"[-10:]


def _card(driver, buyer_name):
    """The newest order card for this buyer."""
    xpath = (
        f"//span[contains(., 'Buyer:') and contains(., {xpath_text(buyer_name)})]"
        "/ancestor::div[.//button][1]"
    )
    wait(driver).until(lambda d: d.find_elements(By.XPATH, xpath))
    cards = driver.find_elements(By.XPATH, xpath)
    return max(cards, key=lambda c: int(c.text.split("Order #", 1)[1].split("B", 1)[0]))


def _create_order(driver, buyer_name, phone, qty):
    go(driver, "/seller/orders")
    wait_for_text(driver, "Create New Order")
    type_into(driver.find_element(By.ID, "buyer-name"), buyer_name)
    type_into(driver.find_element(By.ID, "buyer-phone"), phone)
    day = (datetime.date.today() + datetime.timedelta(days=5)).isoformat()
    set_value(driver, driver.find_element(By.ID, "delivery-date"), day)
    Select(driver.find_element(By.ID, "order-product")).select_by_visible_text("Mango Pickle")
    pack = Select(driver.find_element(By.ID, "order-pack"))
    pack.select_by_visible_text(
        next(o.text for o in pack.options if o.text.startswith("500 g jar"))
    )
    type_into(driver.find_element(By.ID, "order-qty"), qty)
    click(driver, button(driver, "Create Order"))
    accept_alert(driver)
    return _card(driver, buyer_name)


def test_order_form_lists_products_and_packs(seller):
    go(seller, "/seller/orders")
    wait_for_text(seller, "Create New Order")
    products = [o.text for o in Select(seller.find_element(By.ID, "order-product")).options]
    assert {"Mango Pickle", "Rice Chakli", "Spiced Peanut Mix"} <= set(products)
    Select(seller.find_element(By.ID, "order-product")).select_by_visible_text("Mango Pickle")
    packs = [o.text for o in Select(seller.find_element(By.ID, "order-pack")).options]
    assert any(p.startswith("200 g jar") for p in packs)
    assert any(p.startswith("500 g jar") for p in packs)


def test_create_an_order(seller, buyer, run_id):
    card = _create_order(seller, buyer, _phone(run_id, 1), 2)
    assert "Waiting for confirm" in card.text
    assert "2 × Mango Pickle (500 g jar)" in card.text
    assert "Total: ₹520" in card.text


def test_confirming_the_order_reserves_stock_and_makes_labels(seller, buyer):
    go(seller, "/seller/orders")
    click(seller, button(seller, "Confirm & Generate Labels", _card(seller, buyer)))
    accept_alert(seller)
    wait(seller, 60).until(lambda d: "Labels ready" in _card(d, buyer).text)
    card = _card(seller, buyer)
    assert "Batch Allocations:" in card.text
    assert "RS-MNG-" in card.text
    for name in ["Download PDF", "Approve Labels", "Redo Order"]:
        assert button(seller, name, card)


def test_label_pdf_downloads_from_the_orders_page(seller, buyer, download_dir):
    go(seller, "/seller/orders")
    before = set(os.listdir(download_dir))
    click(seller, button(seller, "Download PDF", _card(seller, buyer)))
    pdf = wait_for_download(download_dir, ".pdf", before=before)
    with open(pdf, "rb") as handle:
        assert handle.read(5) == b"%PDF-"


def test_labels_page_previews_and_approves(seller, buyer):
    go(seller, "/seller/labels")
    wait_for_text(seller, "Label Generation & Approval")
    picker = Select(seller.find_element(By.XPATH, "//select[.//option[contains(., 'Order #')]]"))
    picker.select_by_visible_text(next(o.text for o in picker.options if buyer in o.text))
    text = wait_for_text(seller, "Pending seller approval")
    assert "Public QR Page" in text

    click(seller, button(seller, "Preview PDF"))
    wait_for_text(seller, "PDF Preview — RS-MNG-")
    assert seller.find_elements(By.CSS_SELECTOR, "iframe, embed, object"), "no PDF preview frame"

    click(seller, button(seller, "Approve Labels"))
    accept_alert(seller)
    wait_for_text(seller, f"Sent to {buyer}", seconds=60)
    wait_for_text(seller, "Approved at")


def test_approved_order_can_be_marked_delivered(seller, buyer):
    go(seller, "/seller/orders")
    card = _card(seller, buyer)
    assert "Approved" in card.text
    click(seller, button(seller, "Mark as Delivered", card))
    accept_alert(seller)
    wait(seller, 60).until(lambda d: "Delivered" in _card(d, buyer).text)
    assert not _card(seller, buyer).find_elements(
        By.XPATH, ".//button[normalize-space()='Mark as Delivered']"
    )


def test_an_order_can_be_cancelled(seller, other_buyer, run_id):
    card = _create_order(seller, other_buyer, _phone(run_id, 2), 1)
    click(seller, button(seller, "Cancel Order", card))
    accept_alert(seller)
    wait_for_text(seller, "Order cancelled", seconds=60)
    wait(seller, 60).until(lambda d: "Cancelled" in _card(d, other_buyer).text)


def test_confirming_without_enough_stock_gives_a_cooking_plan(seller):
    """Demo order #2 asks for Rice Chakli that is out of stock."""
    go(seller, "/seller/orders")
    wait_for_text(seller, "Create New Order")
    cards = seller.find_elements(
        By.XPATH,
        "//span[contains(., 'Buyer:') and contains(., 'Kirana Mart (')]"
        "/ancestor::div[.//button][1]",
    )
    waiting = [c for c in cards if "Waiting for confirm" in c.text and "Rice Chakli" in c.text]
    if not waiting:
        pytest.skip("demo order #2 was already handled on this server")
    click(seller, button(seller, "Confirm & Generate Labels", waiting[0]))
    accept_alert(seller)
    text = wait_for_text(seller, "Not enough stock.", seconds=60)
    assert "Cook:" in text


def test_delivery_date_filter(seller, buyer):
    go(seller, "/seller/orders")
    wait_for_text(seller, "Filter order by date")
    wait_for_text(seller, buyer)
    start, end = seller.find_elements(
        By.XPATH,
        "//label[normalize-space()='Delivery from' or normalize-space()='Delivery to']"
        "/following-sibling::input",
    )[:2]
    set_value(seller, start, "2099-01-01")
    assert end.get_attribute("min") == "2099-01-02"
    set_value(seller, end, "2099-12-31")
    wait_for_text(seller, "No orders found for the selected filter.")

    # Changing Delivery from to >= Delivery to clears Delivery to automatically.
    set_value(seller, start, "2099-12-31")
    assert end.get_attribute("value") == ""
    assert end.get_attribute("min") == "2100-01-01"

    # Invalid manual Delivery to <= Delivery from shows validation error and is not applied.
    set_value(seller, end, "2099-12-31")
    wait_for_text(seller, "Delivery to must be later than Delivery from.")

    click(seller, button(seller, "Clear"))
    wait_for_text(seller, buyer)

    # Labels page must not display the delivery date filter.
    go(seller, "/seller/labels")
    wait_for_text(seller, "Label Generation & Approval")
    labels_text = body_text(seller)
    assert "Filter order by date" not in labels_text
    assert not seller.find_elements(
        By.XPATH,
        "//label[normalize-space()='Delivery from' or normalize-space()='Delivery to']",
    )


def test_public_qr_page_shows_label_facts_but_no_buyers(seller, buyer, run_id):
    go(seller, "/seller/orders")
    card = _card(seller, buyer)
    qr = card.find_element(By.XPATH, ".//a[contains(normalize-space(), 'QR Page')]").get_attribute(
        "href"
    )
    assert qr.startswith(API_URL + "/p/")
    seller.get(qr)
    text = body_text(seller)
    for words in ["Mango Pickle", "FSSAI"]:
        assert words in text
    for private in [buyer, "Ramesh Stores", "Kirana Mart", _phone(run_id, 1)]:
        assert private not in text
