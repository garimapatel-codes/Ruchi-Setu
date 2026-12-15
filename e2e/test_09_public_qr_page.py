"""The public page behind each label's QR code (served by the backend)."""

from helpers import API_URL, api, body_text


def test_qr_page_for_a_demo_batch(driver):
    driver.get(f"{API_URL}/p/RS-MNG-261110-01")
    text = body_text(driver)
    for words in ["Mango Pickle", "FSSAI", "RS-MNG-261110-01"]:
        assert words in text
    for private in ["Ramesh Stores", "Kirana Mart", "919900000002"]:
        assert private not in text


def test_qr_page_for_an_unknown_batch_is_not_found():
    status, _ = api("/p/RS-NOPE-000000-99")
    assert status == 404


def test_backend_health_check():
    assert api("/health") == (200, {"ok": True})
