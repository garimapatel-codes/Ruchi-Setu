"""Stock: batches, the FIFO preview, adding and correcting stock, history."""

from helpers import button, click, go, type_into, wait, wait_for_text, xpath_text
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

PEANUT = "Spiced Peanut Mix · 100 g pouch"
REASON_PREFIX = "selenium recount"


def _batch_rows(driver, product):
    return driver.find_elements(
        By.XPATH,
        "//table[.//th[normalize-space()='Jars Left']]//tbody"
        f"/tr[contains(normalize-space(.), {xpath_text(product)})]",
    )


def _jars(row):
    words = row.text.split()
    return int(words[words.index("jars") - 1])


def test_stock_page_lists_batches_oldest_first(seller):
    go(seller, "/seller/stock")
    text = wait_for_text(seller, "Batch Inventory")
    assert "Batches are displayed in oldest-first order." in text
    assert "Stock Movement History" in text
    assert _batch_rows(seller, "Mango Pickle"), "no Mango Pickle batches on the stock page"


def test_fifo_preview_does_not_change_stock(seller):
    go(seller, "/seller/stock")
    wait_for_text(seller, "FIFO Allocation Test")
    before = body_text_of_inventory(seller)
    Select(
        seller.find_element(By.XPATH, "//select[.//option[normalize-space()='Choose a product']]")
    ).select_by_visible_text("Mango Pickle · 200 g jar")
    type_into(seller.find_element(By.CSS_SELECTOR, "input[placeholder='e.g. 30']"), "1")
    click(seller, button(seller, "Preview Allocation"))
    text = wait_for_text(seller, "Preview only: stock quantities have not been changed.")
    assert "Enough eligible stock is available for this order." in text
    assert body_text_of_inventory(seller) == before


def test_fifo_preview_warns_when_stock_is_short(seller):
    go(seller, "/seller/stock")
    wait_for_text(seller, "FIFO Allocation Test")
    Select(
        seller.find_element(By.XPATH, "//select[.//option[normalize-space()='Choose a product']]")
    ).select_by_visible_text("Mango Pickle · 200 g jar")
    type_into(seller.find_element(By.CSS_SELECTOR, "input[placeholder='e.g. 30']"), "100000")
    click(seller, button(seller, "Preview Allocation"))
    wait_for_text(seller, "Insufficient eligible stock.")


def body_text_of_inventory(driver):
    return driver.find_element(By.XPATH, "//table[.//th[normalize-space()='Jars Left']]").text


def test_add_a_new_batch(seller):
    go(seller, "/seller/stock")
    wait_for_text(seller, "Batch Inventory")
    rows_before = len(_batch_rows(seller, PEANUT))
    click(seller, button(seller, "+ Add Stock"))
    form = seller.find_element(
        By.XPATH, "//form[.//button[normalize-space()='Confirm & Add Batch']]"
    )
    Select(form.find_element(By.TAG_NAME, "select")).select_by_visible_text(PEANUT)
    type_into(form.find_element(By.CSS_SELECTOR, "input[placeholder='e.g. 50']"), "7")
    click(seller, button(seller, "Confirm & Add Batch", form))
    wait(seller).until(lambda d: len(_batch_rows(d, PEANUT)) == rows_before + 1)

    seller.refresh()
    wait_for_text(seller, "Batch Inventory")
    assert len(_batch_rows(seller, PEANUT)) == rows_before + 1
    history = seller.find_element(By.XPATH, "//table[.//th[normalize-space()='Activity']]").text
    assert PEANUT in history and "Stock Added" in history


def test_correct_a_batch_after_a_recount(seller, run_id):
    go(seller, "/seller/stock")
    wait_for_text(seller, "Batch Inventory")
    row = _batch_rows(seller, PEANUT)[-1]
    batch_no = row.text.split()[0]
    new_count = max(_jars(row) - 1, 0)
    reason = f"{REASON_PREFIX} {run_id}"

    click(seller, button(seller, "Update", row))
    form = seller.find_element(By.XPATH, "//form[.//button[normalize-space()='Save Stock Update']]")
    type_into(form.find_element(By.CSS_SELECTOR, "input[type=number]"), new_count)
    type_into(
        form.find_element(By.CSS_SELECTOR, "input[placeholder='e.g. 2 jars broken, recounted']"),
        reason,
    )
    click(seller, button(seller, "Save Stock Update", form))

    seller.refresh()
    wait_for_text(seller, f"Corrected ({reason})")
    row = next(r for r in _batch_rows(seller, PEANUT) if r.text.startswith(batch_no))
    assert _jars(row) == new_count


def test_batch_lookup_page_shows_traceability(seller):
    go(seller, "/seller/stock")
    wait_for_text(seller, "Batch Inventory")
    batch_no = _batch_rows(seller, "Mango Pickle")[0].text.split()[0]
    go(seller, f"/batch/{batch_no}")
    text = wait_for_text(seller, "Batch Information")
    for words in [batch_no, "Product & Pack", "Manufactured On", "Best Before", "Quantity Left"]:
        assert words in text


def test_unknown_batch_number_is_reported(seller):
    go(seller, "/batch/RS-NOPE-000000-99")
    wait_for_text(seller, "not found")
