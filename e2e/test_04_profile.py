"""Business profile and FSSAI details."""

import os

import pytest
from helpers import button, click, go, type_into, wait_for_any_text, wait_for_text
from selenium.webdriver.common.by import By

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CERT_PHOTO = os.path.join(REPO, "data", "demo", "lakshmi-cert-valid.png")


def _field(driver, name, tag="input"):
    return driver.find_element(By.CSS_SELECTOR, f"{tag}[name='{name}']")


def test_profile_is_filled_in_from_the_account(seller):
    go(seller, "/seller/profile")
    wait_for_text(seller, "Business Information")
    assert _field(seller, "name").get_attribute("value")
    assert _field(seller, "business_name").get_attribute("value")
    assert _field(seller, "address", "textarea").get_attribute("value")
    fssai = _field(seller, "fssai_number").get_attribute("value")
    assert len(fssai) == 14 and fssai.isdigit()


def test_fssai_status_is_shown(seller):
    go(seller, "/seller/profile")
    text = wait_for_text(seller, "FSSAI Verification Status")
    assert "14/14 digits" in text


def test_saving_the_profile_keeps_the_change_after_refresh(seller, run_id):
    go(seller, "/seller/profile")
    wait_for_text(seller, "Business Information")
    care = _field(seller, "customer_care")
    original = care.get_attribute("value")
    new_number = "98450" + str(int(run_id, 16)).rjust(5, "0")[-5:]
    try:
        type_into(care, new_number)
        click(seller, button(seller, "Save Changes"))
        wait_for_text(seller, "Business profile saved successfully.")
        seller.refresh()
        wait_for_text(seller, "Business Information")
        assert _field(seller, "customer_care").get_attribute("value") == new_number
    finally:
        care = _field(seller, "customer_care")
        type_into(care, original)
        click(seller, button(seller, "Save Changes"))
        wait_for_text(seller, "Business profile saved successfully.")


def test_fssai_number_counter_counts_digits(seller):
    go(seller, "/seller/profile")
    wait_for_text(seller, "14/14 digits")
    box = _field(seller, "fssai_number")
    original = box.get_attribute("value")
    type_into(box, "1234")
    wait_for_text(seller, "4/14 digits")
    type_into(box, original)  # not saved: just put it back
    wait_for_text(seller, "14/14 digits")


@pytest.mark.ai
def test_certificate_photo_is_read(seller):
    if not os.path.exists(CERT_PHOTO):
        pytest.skip("demo certificate photo not found")
    go(seller, "/seller/profile")
    wait_for_text(seller, "Upload FSSAI Certificate Photo")
    seller.find_element(By.CSS_SELECTOR, "input[type=file]").send_keys(CERT_PHOTO)
    upload = [b for b in seller.find_elements(By.TAG_NAME, "button") if "Upload" in b.text]
    assert upload, "no upload button after choosing a photo"
    click(seller, upload[0])
    wait_for_any_text(
        seller,
        ["Certificate details extracted successfully.", "Certificate processed"],
        seconds=90,
    )
