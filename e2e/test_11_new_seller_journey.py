"""A brand-new seller from sign-up to a delivered order, with the values of the manual test plan.

This is the same journey the team follows by hand (docs: manual test plan), so the
numbers here are the numbers they should see.
"""

import datetime

import pytest
from helpers import (
    accept_alert,
    body_text,
    button,
    click,
    field_by_label,
    go,
    logout,
    set_value,
    type_into,
    wait,
    wait_for_path,
    wait_for_text,
    xpath_text,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

PASSWORD = "test1234"


@pytest.fixture(scope="module")
def me(run_id):
    n = int(run_id, 16) % 100000
    return {
        "name": "Journey Tester",
        "email": f"journey-{run_id}@example.com",
        "phone": f"98{n:08d}",
        "business": f"Journey Foods {run_id}",
        "buyer": f"Test Buyer {run_id}",
        "buyer_phone": f"97{n:08d}",
    }


def _placeholder(root, text, index=0):
    return root.find_elements(By.CSS_SELECTOR, f"[placeholder='{text}']")[index]


def test_1_register_and_log_in(driver, me):
    logout(driver)
    go(driver, "/register")
    for field, value in [
        ("name", me["name"]),
        ("email", me["email"]),
        ("phone", me["phone"]),
        ("password", PASSWORD),
        ("confirmPassword", PASSWORD),
        ("business_name", me["business"]),
        ("address", "1 MG Road, Hubballi, Karnataka 580020"),
    ]:
        type_into(driver.find_element(By.ID, field), value)
    click(driver, button(driver, "Create Account"))
    wait_for_text(driver, "Account created successfully!")
    go(driver, "/login")
    type_into(driver.find_element(By.ID, "email"), me["email"])
    type_into(driver.find_element(By.ID, "password"), PASSWORD)
    click(driver, driver.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    wait_for_path(driver, "/seller")
    text = wait_for_text(driver, "Welcome back!")
    print("\nDASHBOARD (empty):", text[text.find("Business Overview") :][:300])


def test_2_profile_and_fssai(driver):
    go(driver, "/seller/profile")
    wait_for_text(driver, "Business Information")
    print("\nPROFILE BEFORE:", body_text(driver)[:1200])
    type_into(driver.find_element(By.NAME, "annual_turnover"), "800000")
    type_into(driver.find_element(By.NAME, "fssai_number"), "21225017000999")
    Select(driver.find_element(By.NAME, "fssai_type")).select_by_value("basic_registration")
    set_value(driver, driver.find_element(By.NAME, "fssai_valid_until"), "2027-12-31")
    type_into(driver.find_element(By.NAME, "customer_care"), "9876543210")
    click(driver, button(driver, "Save Changes"))
    wait_for_text(driver, "Business profile saved successfully.")
    driver.refresh()
    text = wait_for_text(driver, "FSSAI Verification Status")
    print("\nPROFILE AFTER:", text[text.find("FSSAI Verification Status") :][:700])


def _add_product(driver, name, category, ingredients, yield_g, packs, shelf, storage):
    go(driver, "/seller/products")
    wait_for_text(driver, "Product Catalogue")
    click(driver, button(driver, "+ Add Product"))
    form = driver.find_element(By.TAG_NAME, "form")
    type_into(_placeholder(form, "e.g. Homemade Mango Pickle"), name)
    type_into(_placeholder(form, "e.g. Pickles"), category)
    for i, (ing, qty, unit, price) in enumerate(ingredients):
        if i:
            click(driver, button(driver, "+ Add Ingredient", form))
        type_into(field_by_label(driver, "Ingredient name", form)[i], ing)
        type_into(field_by_label(driver, "Quantity per batch", form)[i], qty)
        Select(field_by_label(driver, "Unit", form, tag="select")[i]).select_by_value(unit)
        type_into(field_by_label(driver, "Price", form)[i], price)
    type_into(_placeholder(form, "e.g. 5000"), yield_g)
    for i, (label, grams, mrp, units) in enumerate(packs):
        if i:
            click(driver, button(driver, "+ Add Pack Size", form))
        type_into(_placeholder(form, "200 g jar", i), label)
        type_into(_placeholder(form, "200", i), grams)
        type_into(_placeholder(form, "150", i), mrp)
        units_box = field_by_label(driver, "Units per Batch", form)[i]
        assert units_box.get_attribute("readonly") is not None
        assert units_box.get_attribute("value") == units
    type_into(_placeholder(form, "e.g. 180"), shelf)
    type_into(_placeholder(form, "e.g. Store in a cool, dry place."), storage)
    click(driver, form.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    wait_for_text(driver, name, seconds=60)
    driver.refresh()
    wait_for_text(driver, name)
    row = driver.find_element(By.XPATH, f"//tr[contains(normalize-space(.), {xpath_text(name)})]")
    print(f"\nCATALOGUE ROW {name}:", row.text)
    click(driver, button(driver, "Set Costing", row))
    panel = driver.find_element(By.XPATH, "//section[.//*[normalize-space()='PRODUCT COSTING']]")
    print(f"\nCOSTING {name}:", panel.text)
    click(driver, button(driver, "Close", panel))
    row = driver.find_element(By.XPATH, f"//tr[contains(normalize-space(.), {xpath_text(name)})]")
    click(driver, button(driver, "Review / Edit", row))
    panel = driver.find_element(
        By.XPATH, "//section[.//*[normalize-space()='PRODUCT INFORMATION']]"
    )
    print(f"\nFOOD INFO {name}:", panel.text)


def test_3_add_ragi_cookies_with_two_packs(driver):
    _add_product(
        driver,
        "Ragi Cookies",
        "Snacks",
        [("ragi flour", "1", "kg", "50"), ("jaggery", "400", "g", "60")],
        "1200",
        [("150 g pack", "150", "80", "8"), ("300 g pack", "300", "150", "4")],
        "60",
        "Keep in an airtight container.",
    )


def test_4_add_lemon_pickle(driver):
    _add_product(
        driver,
        "Lemon Pickle",
        "Pickles",
        [
            ("lemon", "2", "kg", "80"),
            ("salt", "200", "g", "25"),
            ("red chilli powder", "100", "g", "400"),
            ("mustard oil", "300", "ml", "180"),
        ],
        "2500",
        [("250 g jar", "250", "120", "10")],
        "180",
        "Store in a cool, dry place. Use a dry spoon.",
    )


def _add_batch(driver, option, qty):
    go(driver, "/seller/stock")
    wait_for_text(driver, "Batch Inventory")
    click(driver, button(driver, "+ Add Stock"))
    form = driver.find_element(
        By.XPATH, "//form[.//button[normalize-space()='Confirm & Add Batch']]"
    )
    Select(form.find_element(By.TAG_NAME, "select")).select_by_visible_text(option)
    type_into(form.find_element(By.CSS_SELECTOR, "input[placeholder='e.g. 50']"), qty)
    click(driver, button(driver, "Confirm & Add Batch", form))
    wait(driver).until(
        lambda d: not d.find_elements(By.XPATH, "//button[normalize-space()='Confirm & Add Batch']")
    )


def test_5_add_stock(driver):
    _add_batch(driver, "Ragi Cookies · 150 g pack", 20)
    _add_batch(driver, "Ragi Cookies · 300 g pack", 6)
    _add_batch(driver, "Lemon Pickle · 250 g jar", 12)
    driver.refresh()
    wait_for_text(driver, "Batch Inventory")
    inv = driver.find_element(By.XPATH, "//table[.//th[normalize-space()='Jars Left']]").text
    lows = driver.find_element(
        By.XPATH, "//section[.//h2[normalize-space()='Low-Stock Alerts']]"
    ).text
    print("\nINVENTORY:", inv)
    print("\nLOW-STOCK TABLE:", lows)


def test_6_order_confirm_labels_approve_deliver(driver, me):
    go(driver, "/seller/orders")
    wait_for_text(driver, "Create New Order")
    type_into(driver.find_element(By.ID, "buyer-name"), me["buyer"])
    type_into(driver.find_element(By.ID, "buyer-phone"), me["buyer_phone"])
    day = (datetime.date.today() + datetime.timedelta(days=3)).isoformat()
    set_value(driver, driver.find_element(By.ID, "delivery-date"), day)
    Select(driver.find_element(By.ID, "order-product")).select_by_visible_text("Ragi Cookies")
    pack = Select(driver.find_element(By.ID, "order-pack"))
    pack.select_by_visible_text(
        next(o.text for o in pack.options if o.text.startswith("150 g pack"))
    )
    type_into(driver.find_element(By.ID, "order-qty"), 3)
    click(driver, button(driver, "Create Order"))
    accept_alert(driver)
    xpath = f"//span[contains(., 'Buyer:') and contains(., {xpath_text(me['buyer'])})]/ancestor::div[.//button][1]"
    wait(driver).until(lambda d: d.find_elements(By.XPATH, xpath))
    print("\nORDER CREATED:", driver.find_element(By.XPATH, xpath).text)
    click(driver, button(driver, "Confirm & Generate Labels", driver.find_element(By.XPATH, xpath)))
    accept_alert(driver)
    wait(driver, 60).until(lambda d: "Labels ready" in d.find_element(By.XPATH, xpath).text)
    print("\nORDER CONFIRMED:", driver.find_element(By.XPATH, xpath).text)

    go(driver, "/seller/labels")
    wait_for_text(driver, "Label Generation & Approval")
    picker = Select(driver.find_element(By.XPATH, "//select[.//option[contains(., 'Order #')]]"))
    picker.select_by_visible_text(next(o.text for o in picker.options if me["buyer"] in o.text))
    text = wait_for_text(driver, "Pending seller approval")
    print("\nLABELS PAGE:", text[text.find("Label Generation") :][:900])
    click(driver, button(driver, "Approve Labels"))
    accept_alert(driver)
    wait_for_text(driver, f"Sent to {me['buyer']}", seconds=60)

    go(driver, "/seller/orders")
    wait(driver).until(lambda d: d.find_elements(By.XPATH, xpath))
    card = driver.find_element(By.XPATH, xpath)
    qr = card.find_element(By.XPATH, ".//a[contains(normalize-space(), 'QR Page')]").get_attribute(
        "href"
    )
    click(driver, button(driver, "Mark as Delivered", card))
    accept_alert(driver)
    wait(driver, 60).until(lambda d: "Delivered" in d.find_element(By.XPATH, xpath).text)
    print("\nDELIVERED:", driver.find_element(By.XPATH, xpath).text)

    driver.get(qr)
    print("\nQR PAGE:", body_text(driver)[:1200])
    assert "Ragi Cookies" in body_text(driver)
    assert me["buyer"] not in body_text(driver)


def test_7_dashboard_after(driver):
    go(driver, "/seller")
    text = wait_for_text(driver, "Low Stock Alert")
    print("\nDASHBOARD AFTER:", text[text.find("Business Overview") :][:1400])
