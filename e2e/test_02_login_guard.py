"""Seller pages and the seller API need a login."""

import pytest
from helpers import (
    EMAIL,
    PASSWORD,
    SELLER_PAGES,
    api,
    button,
    click,
    go,
    login,
    type_into,
    wait_for_path,
    wait_for_text,
)
from selenium.webdriver.common.by import By


@pytest.mark.parametrize("path", SELLER_PAGES + ["/batch/RS-MNG-261110-01"])
def test_seller_pages_send_a_logged_out_visitor_to_login(logged_out, path):
    go(logged_out, path)
    wait_for_path(logged_out, "/login")
    wait_for_text(logged_out, "Login to your account")


def test_after_login_you_land_on_the_page_you_asked_for(logged_out):
    go(logged_out, "/seller/stock")
    wait_for_path(logged_out, "/login")
    type_into(logged_out.find_element(By.ID, "email"), EMAIL)
    type_into(logged_out.find_element(By.ID, "password"), PASSWORD)
    click(logged_out, logged_out.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    wait_for_path(logged_out, "/seller/stock")
    wait_for_text(logged_out, "Stock & Batches")


def test_login_from_the_login_page_opens_the_dashboard(logged_out):
    login(logged_out)
    wait_for_path(logged_out, "/seller")
    wait_for_text(logged_out, "Welcome back!")


def test_a_fake_token_is_not_accepted(logged_out):
    go(logged_out, "/")
    logged_out.execute_script("localStorage.setItem('access_token', 'not-a-real-token');")
    go(logged_out, "/seller/orders")
    wait_for_path(logged_out, "/login")


def test_log_out_button_ends_the_session(logged_out):
    login(logged_out)
    wait_for_path(logged_out, "/seller")
    click(logged_out, button(logged_out, "Log out"))
    wait_for_path(logged_out, "/login")
    go(logged_out, "/seller/products")
    wait_for_path(logged_out, "/login")


@pytest.mark.parametrize(
    "path",
    [
        "/api/products",
        "/api/stock",
        "/api/orders",
        "/api/seller/me",
        "/api/seller/fssai",
        "/api/stock/history",
    ],
)
def test_seller_api_refuses_requests_without_a_login(path):
    status, _ = api(path)
    assert status == 401


def test_seller_api_refuses_a_forged_token():
    status, _ = api("/api/products", token="eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.forged")
    assert status == 401
