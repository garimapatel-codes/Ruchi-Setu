"""The dashboard and the sidebar that links every seller page."""

import pytest
from helpers import click, go, wait_for_path, wait_for_text
from selenium.webdriver.common.by import By

SIDEBAR = [
    ("Dashboard", "/seller", "Welcome back!"),
    ("My Profile", "/seller/profile", "Business Profile"),
    ("Products", "/seller/products", "My Products"),
    ("Stock", "/seller/stock", "Stock & Batches"),
    ("Orders", "/seller/orders", "Orders & Labels"),
    ("Labels", "/seller/labels", "Label Generation & Approval"),
    ("Assistant", "/seller/assistant", "Chat with Ruchi-Setu"),
]


def test_dashboard_shows_the_business_overview(seller):
    go(seller, "/seller")
    text = wait_for_text(seller, "Business Overview")
    for card in ["Total Products", "Available Stock", "Pending Orders", "Total Orders"]:
        assert card in text
    for section in ["Recent Orders", "Low Stock Alert", "Quick Actions"]:
        assert section in text


def test_dashboard_numbers_match_the_products_page(seller):
    go(seller, "/seller")
    wait_for_text(seller, "Products in your catalogue")
    card = seller.find_element(
        By.XPATH, "//*[normalize-space()='Total Products']/ancestor::div[1]/.."
    )
    dashboard_count = next(int(w) for w in card.text.split() if w.isdigit())

    go(seller, "/seller/products")
    wait_for_text(seller, "Product Catalogue")
    rows = seller.find_elements(
        By.XPATH, "//table//tbody/tr[.//button[normalize-space()='Set Costing']]"
    )
    assert dashboard_count == len(rows)


@pytest.mark.parametrize("link, path, heading", SIDEBAR)
def test_sidebar_link_opens_its_page(seller, link, path, heading):
    go(seller, "/seller")
    wait_for_text(seller, "SELLER WORKSPACE")
    nav = seller.find_element(By.TAG_NAME, "nav")
    target = nav.find_element(By.XPATH, f".//a[contains(normalize-space(.), '{link}')]")
    click(seller, target)
    wait_for_path(seller, path)
    wait_for_text(seller, heading)


@pytest.mark.parametrize(
    "link, path",
    [
        ("Manage Products", "/seller/products"),
        ("Update Stock", "/seller/stock"),
        ("View Orders", "/seller/orders"),
    ],
)
def test_quick_action_cards_open_the_right_page(seller, link, path):
    go(seller, "/seller")
    wait_for_text(seller, "Quick Actions")
    click(seller, seller.find_element(By.XPATH, f"//a[contains(normalize-space(.), '{link}')]"))
    wait_for_path(seller, path)


def test_seller_pages_load_without_javascript_errors(seller):
    seller.get_log("browser")  # clear what came before
    for _, path, heading in SIDEBAR:
        go(seller, path)
        wait_for_text(seller, heading)
    errors = [
        entry["message"]
        for entry in seller.get_log("browser")
        if entry["level"] == "SEVERE" and "favicon" not in entry["message"]
    ]
    assert not errors, "Browser console errors:\n" + "\n".join(errors)


def test_back_to_homepage_link(seller):
    go(seller, "/seller")
    click(seller, seller.find_element(By.LINK_TEXT, "← Back to Homepage"))
    wait_for_path(seller, "/")
