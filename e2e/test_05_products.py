"""Products: catalogue, adding a product, costing and food information.

These tests run in order and share the product they add.
"""

import pytest
from helpers import (
    body_text,
    button,
    click,
    field_by_label,
    go,
    login,
    logout,
    type_into,
    wait,
    wait_for_text,
    xpath_text,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select


@pytest.fixture(scope="module")
def product_name(run_id):
    return f"Ragi Cookies {run_id}"


def _row(driver, name):
    rows = driver.find_elements(By.XPATH, f"//tr[contains(normalize-space(.), {xpath_text(name)})]")
    assert rows, f"No catalogue row for {name}"
    return rows[0]


def _placeholder(root, text):
    return root.find_element(By.CSS_SELECTOR, f"[placeholder='{text}']")


def test_catalogue_lists_the_demo_products_with_costing(seller):
    go(seller, "/seller/products")
    text = wait_for_text(seller, "Product Catalogue")
    for name in ["Mango Pickle", "Rice Chakli", "Spiced Peanut Mix"]:
        assert name in text
    assert "Nutrition: IFCT estimate" in text
    assert "₹" in _row(seller, "Mango Pickle").text


def test_add_product_form_refuses_an_empty_product(seller):
    go(seller, "/seller/products")
    wait_for_text(seller, "Product Catalogue")
    rows_before = len(seller.find_elements(By.XPATH, "//tbody/tr"))
    click(seller, button(seller, "+ Add Product"))
    form = seller.find_element(By.TAG_NAME, "form")
    click(seller, form.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    name_box = _placeholder(form, "e.g. Homemade Mango Pickle")
    browser_says = seller.execute_script("return arguments[0].validationMessage;", name_box)
    if not browser_says:
        wait_for_text(seller, "Please complete all product details.")
    assert len(seller.find_elements(By.XPATH, "//tbody/tr")) == rows_before


def test_add_a_product_with_ingredient_prices(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, "Product Catalogue")
    click(seller, button(seller, "+ Add Product"))
    form = seller.find_element(By.TAG_NAME, "form")

    type_into(_placeholder(form, "e.g. Homemade Mango Pickle"), product_name)
    type_into(_placeholder(form, "e.g. Pickles"), "Snacks")

    type_into(field_by_label(seller, "Ingredient name", form)[0], "jaggery")
    type_into(field_by_label(seller, "Quantity per batch", form)[0], "400")
    type_into(field_by_label(seller, "Price", form)[0], "60")

    click(seller, button(seller, "+ Add Ingredient", form))
    type_into(field_by_label(seller, "Ingredient name", form)[1], "ragi flour")
    type_into(field_by_label(seller, "Quantity per batch", form)[1], "1")
    Select(field_by_label(seller, "Unit", form, tag="select")[1]).select_by_value("kg")
    type_into(field_by_label(seller, "Price", form)[1], "50")

    type_into(_placeholder(form, "e.g. 5000"), "1200")
    type_into(_placeholder(form, "200 g jar"), "150 g pack")
    type_into(_placeholder(form, "200"), "150")
    type_into(_placeholder(form, "150"), "80")
    type_into(_placeholder(form, "25"), "8")
    type_into(_placeholder(form, "e.g. 180"), "60")
    type_into(_placeholder(form, "e.g. Store in a cool, dry place."), "Keep airtight.")
    click(seller, form.find_element(By.CSS_SELECTOR, "button[type=submit]"))

    wait_for_text(seller, product_name, seconds=60)
    assert "Pending" not in _row(seller, product_name).text.split("Nutrition")[0]


def test_new_product_is_still_there_after_refresh(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    seller.refresh()
    row_text = wait_for_text(seller, product_name) and _row(seller, product_name).text
    assert "150 g pack" in row_text
    assert "₹80" in row_text


def test_costing_editor_saves_packaging_cost(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    click(seller, button(seller, "Set Costing", _row(seller, product_name)))
    panel = seller.find_element(By.XPATH, "//section[.//*[normalize-space()='PRODUCT COSTING']]")
    type_into(field_by_label(seller, "Jar / packet + label (₹)", panel)[0], "5")
    click(seller, button(seller, "Save Costing", panel))
    wait(seller).until(
        lambda d: (
            not d.find_elements(By.XPATH, "//section[.//*[normalize-space()='PRODUCT COSTING']]")
        )
    )

    # 400 g jaggery at Rs 60/kg + 1 kg ragi at Rs 50/kg = Rs 74 per 1200 g batch,
    # so a 150 g pack holds Rs 9.25 of ingredients; plus Rs 5 packaging = Rs 14.25.
    seller.refresh()
    wait_for_text(seller, product_name)
    click(seller, button(seller, "Set Costing", _row(seller, product_name)))
    panel = seller.find_element(By.XPATH, "//section[.//*[normalize-space()='PRODUCT COSTING']]")
    assert "₹14.25" in panel.text, panel.text[-400:]
    click(seller, button(seller, "Close", panel))


def test_food_information_saves_reviewed_allergens(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    click(seller, button(seller, "Review / Edit", _row(seller, product_name)))
    panel = seller.find_element(
        By.XPATH, "//section[.//*[normalize-space()='PRODUCT INFORMATION']]"
    )
    type_into(_placeholder(panel, "e.g. mustard"), "gluten")
    click(
        seller, panel.find_element(By.XPATH, ".//*[contains(text(), 'I have checked this list')]")
    )
    click(seller, button(seller, "Save Product Information", panel))

    seller.refresh()
    wait_for_text(seller, product_name)
    row_text = _row(seller, product_name).text
    assert "Allergens reviewed" in row_text
    assert "IFCT" in row_text


def test_summary_counts_include_the_new_product(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    rows = seller.find_elements(By.XPATH, "//tbody/tr[.//button[normalize-space()='Set Costing']]")
    text = body_text(seller)
    total = int(text.split("Total Products")[1].split()[0])
    assert total == len(rows)


def _dialog(driver):
    dialogs = driver.find_elements(By.CSS_SELECTOR, "[role='dialog']")
    assert dialogs, "Delete confirmation dialog did not appear"
    return dialogs[0]


def test_delete_dialog_opens_and_cancel_sends_no_request(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    seller.execute_script(
        "window.__deleteCalls = 0;"
        "const orig = window.fetch;"
        "window.__origFetch = orig;"
        "window.fetch = function(url, opts) {"
        "  if (opts && opts.method === 'DELETE') window.__deleteCalls += 1;"
        "  return orig.apply(this, arguments);"
        "};"
    )
    try:
        row = _row(seller, product_name)
        click(seller, button(seller, "Delete Product", row))
        dialog = _dialog(seller)
        assert "Delete Product?" in dialog.text
        assert f"Are you sure you want to permanently delete {product_name}?" in dialog.text

        click(seller, button(seller, "Cancel", dialog))
        wait(seller).until(lambda d: not d.find_elements(By.CSS_SELECTOR, "[role='dialog']"))
        assert seller.execute_script("return window.__deleteCalls;") == 0
        assert product_name in body_text(seller)
    finally:
        seller.execute_script(
            "if (window.__origFetch) { window.fetch = window.__origFetch; }"
        )


def test_delete_in_use_product_shows_cannot_delete_and_keeps_product(seller):
    go(seller, "/seller/products")
    wait_for_text(seller, "Mango Pickle")
    click(seller, button(seller, "Delete Product", _row(seller, "Mango Pickle")))
    dialog = _dialog(seller)
    assert "Are you sure you want to permanently delete Mango Pickle?" in dialog.text
    click(seller, button(seller, "Delete Product", dialog))

    wait_for_text(seller, "Cannot Delete Product")
    text = body_text(seller)
    assert (
        "This product cannot be deleted because it is currently being used in one or more "
        "batches, orders, stock records or other records." in text
    )
    assert _row(seller, "Mango Pickle")
    seller.refresh()
    wait_for_text(seller, "Mango Pickle")


def test_delete_loading_state_prevents_duplicate_requests_and_handles_error(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    seller.execute_script(
        "window.__deleteCalls = 0;"
        "const orig = window.fetch;"
        "window.__origFetch = orig;"
        "window.fetch = function(url, opts) {"
        "  if (opts && opts.method === 'DELETE') {"
        "    window.__deleteCalls += 1;"
        "    return new Promise((resolve) => setTimeout(() => resolve("
        "      new Response(JSON.stringify({detail: 'Simulated server error.'}), {"
        "        status: 500, headers: {'Content-Type': 'application/json'}"
        "      })"
        "    ), 350));"
        "  }"
        "  return orig.apply(this, arguments);"
        "};"
    )
    try:
        click(seller, button(seller, "Delete Product", _row(seller, product_name)))
        dialog = _dialog(seller)
        confirm_btn = button(seller, "Delete Product", dialog)
        # Rapidly click twice in the same tick to test duplicate-request guard.
        seller.execute_script("arguments[0].click(); arguments[0].click();", confirm_btn)

        wait(seller).until(lambda d: "Deleting..." in _dialog(d).text)
        assert confirm_btn.get_attribute("disabled") is not None

        wait_for_text(seller, "Simulated server error.")
        assert seller.execute_script("return window.__deleteCalls;") == 1
        assert _row(seller, product_name)
    finally:
        seller.execute_script(
            "if (window.__origFetch) { window.fetch = window.__origFetch; }"
        )


def test_delete_unused_product_removes_it_and_persists_across_pages(seller, product_name):
    go(seller, "/seller/products")
    wait_for_text(seller, product_name)
    total_before = int(body_text(seller).split("Total Products")[1].split()[0])

    click(seller, button(seller, "Delete Product", _row(seller, product_name)))
    dialog = _dialog(seller)
    click(seller, button(seller, "Delete Product", dialog))

    wait_for_text(seller, f"{product_name} was permanently deleted.")
    wait(seller).until(
        lambda d: not d.find_elements(
            By.XPATH, f"//tbody/tr[contains(normalize-space(.), {xpath_text(product_name)})]"
        )
    )
    total_after = int(body_text(seller).split("Total Products")[1].split()[0])
    assert total_after == total_before - 1

    # Persists after browser refresh.
    seller.refresh()
    wait_for_text(seller, "Product Catalogue")
    assert product_name not in body_text(seller)

    # Not selectable in Stock or Orders dropdowns.
    go(seller, "/seller/stock")
    wait_for_text(seller, "Batch Inventory")
    click(seller, button(seller, "+ Add Stock"))
    stock_form = seller.find_element(
        By.XPATH, "//form[.//button[normalize-space()='Confirm & Add Batch']]"
    )
    stock_options = stock_form.find_element(By.TAG_NAME, "select").text
    assert product_name not in stock_options

    go(seller, "/seller/orders")
    wait_for_text(seller, "Create New Order")
    order_options = seller.find_element(By.ID, "order-product").text
    assert product_name not in order_options

    # Persists after logging out and logging back in, and dashboard count matches.
    logout(seller)
    login(seller)
    wait_for_text(seller, "Business Overview")
    wait(seller).until(
        lambda d: (
            d.find_element(
                By.XPATH, "//div[.//p[normalize-space()='Total Products']]//h3"
            ).text.strip()
            == str(total_after)
        )
    )
    go(seller, "/seller/products")
    wait_for_text(seller, "Product Catalogue")
    assert product_name not in body_text(seller)
