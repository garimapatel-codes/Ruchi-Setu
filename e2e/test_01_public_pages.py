"""Pages anyone can open: home, register, login, password recovery, 404."""

from helpers import (
    BASE_URL,
    EMAIL,
    body_text,
    button,
    click,
    go,
    type_into,
    wait_for_path,
    wait_for_text,
)
from selenium.webdriver.common.by import By


def test_browser_tab_says_ruchi_setu(logged_out):
    go(logged_out, "/")
    assert logged_out.title == "Ruchi-Setu"


def test_home_page_explains_the_product_and_links_to_signup(logged_out):
    go(logged_out, "/")
    text = wait_for_text(logged_out, "Your business.")
    for words in [
        "Product Management",
        "Stock Management",
        "Order Management",
        "Batch Traceability",
    ]:
        assert words in text
    links = {
        a.text.strip(): a.get_attribute("href") for a in logged_out.find_elements(By.TAG_NAME, "a")
    }
    assert links["Login"] == BASE_URL + "/login"
    assert links["Register"] == BASE_URL + "/register"
    assert links["Get Started"] == BASE_URL + "/register"


def test_home_login_link_opens_login_page(logged_out):
    go(logged_out, "/")
    click(logged_out, logged_out.find_element(By.LINK_TEXT, "Login"))
    wait_for_path(logged_out, "/login")
    wait_for_text(logged_out, "Login to your account")


def test_unknown_address_shows_not_found(logged_out):
    go(logged_out, "/this-page-does-not-exist")
    wait_for_text(logged_out, "404 - Page Not Found")


def test_opening_a_page_directly_and_refreshing_keeps_it(logged_out):
    """Needs the host's 'all pages go to index.html' rule (Render rewrite / Vite)."""
    go(logged_out, "/forgot-password")
    wait_for_text(logged_out, "Forgot your password?")
    logged_out.refresh()
    wait_for_text(logged_out, "Forgot your password?")


def test_register_refuses_different_passwords(logged_out):
    go(logged_out, "/register")
    type_into(logged_out.find_element(By.ID, "name"), "Test Seller")
    type_into(logged_out.find_element(By.ID, "email"), "mismatch@example.com")
    type_into(logged_out.find_element(By.ID, "phone"), "9000000001")
    type_into(logged_out.find_element(By.ID, "password"), "password123")
    type_into(logged_out.find_element(By.ID, "confirmPassword"), "password999")
    type_into(logged_out.find_element(By.ID, "business_name"), "Test Foods")
    type_into(logged_out.find_element(By.ID, "address"), "1 Test Road, Hubballi")
    click(logged_out, button(logged_out, "Create Account"))
    wait_for_text(logged_out, "Passwords do not match.")


def _register(driver, email, phone, password="sel-pass-123"):
    go(driver, "/register")
    type_into(driver.find_element(By.ID, "name"), "Selenium Seller")
    type_into(driver.find_element(By.ID, "email"), email)
    type_into(driver.find_element(By.ID, "phone"), phone)
    type_into(driver.find_element(By.ID, "password"), password)
    type_into(driver.find_element(By.ID, "confirmPassword"), password)
    type_into(driver.find_element(By.ID, "business_name"), "Selenium Foods")
    type_into(driver.find_element(By.ID, "address"), "2 Test Road, Hubballi")
    click(driver, button(driver, "Create Account"))


def test_new_seller_can_register_then_log_in(logged_out, run_id):
    email = f"selenium-{run_id}@example.com"
    phone = "91" + str(int(run_id, 16)).rjust(8, "0")[-8:]
    _register(logged_out, email, phone)
    wait_for_text(logged_out, "Account created successfully!")

    go(logged_out, "/login")
    type_into(logged_out.find_element(By.ID, "email"), email)
    type_into(logged_out.find_element(By.ID, "password"), "sel-pass-123")
    click(logged_out, logged_out.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    wait_for_path(logged_out, "/seller")
    wait_for_text(logged_out, "Welcome back!")


def test_registering_an_email_twice_is_refused(logged_out):
    _register(logged_out, EMAIL, "9000000002")
    wait_for_text(logged_out, "already exists")


def test_wrong_password_is_refused_with_a_clear_message(logged_out):
    go(logged_out, "/login")
    type_into(logged_out.find_element(By.ID, "email"), EMAIL)
    type_into(logged_out.find_element(By.ID, "password"), "definitely-wrong")
    click(logged_out, logged_out.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    wait_for_text(logged_out, "Invalid email or password.")
    assert logged_out.current_url.startswith(BASE_URL + "/login")


def test_unknown_email_gets_the_same_message_as_a_wrong_password(logged_out):
    go(logged_out, "/login")
    type_into(logged_out.find_element(By.ID, "email"), "nobody-here@example.com")
    type_into(logged_out.find_element(By.ID, "password"), "whatever123")
    click(logged_out, logged_out.find_element(By.CSS_SELECTOR, "button[type=submit]"))
    wait_for_text(logged_out, "Invalid email or password.")


def test_forgot_password_confirms_without_revealing_accounts(logged_out):
    go(logged_out, "/forgot-password")
    type_into(logged_out.find_element(By.ID, "email"), "nobody-here@example.com")
    click(logged_out, button(logged_out, "Send Reset Instructions"))
    wait_for_text(logged_out, "If an account exists for")


def test_reset_page_without_a_link_explains_what_to_do(logged_out):
    go(logged_out, "/reset-password")
    type_into(logged_out.find_element(By.ID, "password"), "newpassword1")
    type_into(logged_out.find_element(By.ID, "confirmPassword"), "newpassword1")
    click(logged_out, button(logged_out, "Update Password"))
    wait_for_text(logged_out, "needs the reset link")


def test_reset_page_checks_password_length_and_match(logged_out):
    go(logged_out, f"/reset-password?token={'x' * 32}")
    type_into(logged_out.find_element(By.ID, "password"), "short")
    type_into(logged_out.find_element(By.ID, "confirmPassword"), "short")
    click(logged_out, button(logged_out, "Update Password"))
    wait_for_text(logged_out, "at least 8 characters")

    type_into(logged_out.find_element(By.ID, "password"), "longenough1")
    type_into(logged_out.find_element(By.ID, "confirmPassword"), "longenough2")
    click(logged_out, button(logged_out, "Update Password"))
    wait_for_text(logged_out, "Passwords do not match.")


def test_reset_page_refuses_a_made_up_link(logged_out):
    go(logged_out, f"/reset-password?token={'x' * 32}")
    type_into(logged_out.find_element(By.ID, "password"), "longenough1")
    type_into(logged_out.find_element(By.ID, "confirmPassword"), "longenough1")
    click(logged_out, button(logged_out, "Update Password"))
    wait_for_text(logged_out, "invalid or has expired")
    assert "Login to your account" not in body_text(logged_out)
