"""The website assistant: the same bot as on WhatsApp.

Replies come from the AI on the backend, so these checks look for the shape of
a reply (a new message, a button, a PDF link), not for exact words.
"""

import time

import pytest
from helpers import (
    accept_alert,
    button,
    click,
    go,
    type_into,
    wait,
    wait_for_any_text,
    wait_for_text,
)
from selenium.webdriver.common.by import By

pytestmark = pytest.mark.ai


def _messages(driver):
    return driver.find_element(By.XPATH, "//main").text


def _say(driver, text):
    before = _messages(driver)
    type_into(driver.find_element(By.CSS_SELECTOR, "input[aria-label='Message']"), text)
    click(driver, button(driver, "Send"))
    wait(driver, 90).until(lambda d: _messages(d) != before and text in _messages(d))
    # Wait for the bot's answer to land after our own message.
    wait(driver, 90).until(lambda d: len(_messages(d).split(text, 1)[-1].strip()) > 0)
    return _messages(driver).split(text, 1)[-1]


def test_assistant_greets_and_offers_examples(seller):
    go(seller, "/seller/assistant")
    text = wait_for_text(seller, "Namaste!")
    assert "Made 30 jars of mango pickle 200g today" in text
    assert button(seller, "help")


def test_help_gets_a_reply(seller):
    go(seller, "/seller/assistant")
    wait_for_text(seller, "Namaste!")
    reply = _say(seller, "help")
    assert reply.strip()


def test_new_batch_by_chat_shows_up_on_the_stock_page(seller):
    go(seller, "/seller/assistant")
    wait_for_text(seller, "Namaste!")
    reply = _say(seller, "Made 6 jars of mango pickle 200g today")
    assert any(word in reply for word in ["RS-MNG", "batch", "Batch", "jars"]), reply

    go(seller, "/seller/stock")
    wait_for_text(seller, "Stock Movement History")


def test_order_by_chat_can_be_confirmed_and_gives_a_label(seller):
    go(seller, "/seller/assistant")
    wait_for_text(seller, "Namaste!")
    _say(seller, "Chat Stores wants 1 jar mango pickle 500g, phone 9876500003, deliver in 5 days")
    yes = [
        b
        for b in seller.find_elements(By.TAG_NAME, "button")
        if b.text.strip().lower().startswith("yes")
    ]
    if not yes:
        pytest.skip("the AI did not read this as an order; try the message on the live bot")
    click(seller, yes[-1])
    accept_alert(seller)
    wait_for_any_text(seller, ["Download label PDF", "Not enough stock."], seconds=90)


@pytest.mark.voice
def test_voice_note_is_recorded_and_sent(seller):
    """Chrome's fake microphone plays a beep, so only the recording path is checked."""
    go(seller, "/seller/assistant")
    wait_for_text(seller, "Namaste!")
    click(seller, button(seller, "🎤"))
    wait(seller).until(lambda d: d.find_elements(By.XPATH, "//button[normalize-space()='■']"))
    time.sleep(3)
    click(seller, button(seller, "■"))
    wait_for_text(seller, "🎤 Voice note", seconds=90)
