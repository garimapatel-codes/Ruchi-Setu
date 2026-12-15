"""Small helpers shared by every Selenium test."""

import json
import os
import time
import urllib.error
import urllib.request

from selenium.common.exceptions import NoAlertPresentException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:5173").rstrip("/")
API_URL = os.getenv("E2E_API_URL", "http://127.0.0.1:8000").rstrip("/")
EMAIL = os.getenv("E2E_EMAIL", "lakshmi@example.com")
PASSWORD = os.getenv("E2E_PASSWORD", "demo1234")
WAIT = float(os.getenv("E2E_WAIT", "20"))  # seconds to wait for a page to react

SELLER_PAGES = [
    "/seller",
    "/seller/profile",
    "/seller/products",
    "/seller/stock",
    "/seller/orders",
    "/seller/labels",
    "/seller/assistant",
]


# ---------- talking to the backend directly ----------


def api(path, method="GET", body=None, token=None, timeout=120):
    """Call the backend. Returns (status, parsed JSON or text)."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API_URL + path, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            raw = res.read().decode()
            status = res.status
    except urllib.error.HTTPError as err:
        raw = err.read().decode()
        status = err.code
    try:
        return status, json.loads(raw)
    except ValueError:
        return status, raw


def api_token():
    status, data = api("/api/auth/login", "POST", {"email": EMAIL, "password": PASSWORD})
    assert status == 200, f"Login through the API failed: {status} {data}"
    return data["access_token"]


# ---------- driving the browser ----------


def wait(driver, seconds=None):
    return WebDriverWait(driver, seconds or WAIT)


def body_text(driver):
    return driver.find_element(By.TAG_NAME, "body").text


def wait_for_text(driver, text, seconds=None):
    """Wait until `text` shows anywhere on the page, then return the page text."""
    try:
        wait(driver, seconds).until(lambda d: text in body_text(d))
    except TimeoutException as exc:
        raise AssertionError(
            f"Never saw {text!r} on {driver.current_url}.\nPage says:\n{body_text(driver)[:1500]}"
        ) from exc
    return body_text(driver)


def wait_for_any_text(driver, texts, seconds=None):
    try:
        wait(driver, seconds).until(lambda d: any(t in body_text(d) for t in texts))
    except TimeoutException as exc:
        raise AssertionError(
            f"Never saw any of {texts!r} on {driver.current_url}.\n"
            f"Page says:\n{body_text(driver)[:1500]}"
        ) from exc
    return body_text(driver)


def wait_for_path(driver, path, seconds=None):
    try:
        wait(driver, seconds).until(
            lambda d: d.current_url.split("?")[0].rstrip("/") == BASE_URL + path.rstrip("/")
        )
    except TimeoutException as exc:
        raise AssertionError(f"Expected to be on {path}, but on {driver.current_url}") from exc


def go(driver, path):
    """Open a page of the website and wait until the app has drawn it."""
    driver.get(BASE_URL + path)
    wait(driver).until(
        lambda d: d.execute_script(
            "const r = document.getElementById('root');"
            "return document.readyState === 'complete' && r && r.children.length > 0;"
        )
    )


def button(driver, text, within=None):
    """The visible button whose text is exactly `text`."""
    root = within or driver
    xpath = f".//button[normalize-space()={xpath_text(text)}]"
    wait(driver).until(lambda d: any(b.is_displayed() for b in root.find_elements(By.XPATH, xpath)))
    return next(b for b in root.find_elements(By.XPATH, xpath) if b.is_displayed())


def click(driver, element):
    """Scroll an element into view and click it (also works under sticky headers)."""
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
    wait(driver).until(EC.element_to_be_clickable(element))
    try:
        element.click()
    except Exception:  # noqa: BLE001 - covered by an overlay: click through JavaScript
        driver.execute_script("arguments[0].click();", element)


def field_by_label(driver, label, within=None, tag="input"):
    """An input inside a <label> that holds `label`, or one with that aria-label."""
    root = within or driver
    found = root.find_elements(
        By.XPATH,
        f".//label[contains(normalize-space(.), {xpath_text(label)})]//{tag}"
        f" | .//{tag}[@aria-label={xpath_text(label)}]",
    )
    assert found, f"No {tag} labelled {label!r}"
    return found


def type_into(element, text):
    element.clear()
    element.send_keys(str(text))


def set_value(driver, element, value):
    """Set a field the way React notices (date pickers can't be typed into reliably)."""
    driver.execute_script(
        "const proto = arguments[0].tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype"
        " : HTMLInputElement.prototype;"
        "Object.getOwnPropertyDescriptor(proto, 'value').set.call(arguments[0], arguments[1]);"
        "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
        "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
        element,
        value,
    )


def accept_alert(driver):
    try:
        driver.switch_to.alert.accept()
    except NoAlertPresentException:
        pass


def xpath_text(text):
    """Quote a string for XPath, even when it holds both kinds of quotes."""
    if "'" not in text:
        return f"'{text}'"
    if '"' not in text:
        return f'"{text}"'
    parts = text.split("'")
    return "concat(" + ', "\'", '.join(f"'{p}'" for p in parts) + ")"


def login(driver, email=EMAIL, password=PASSWORD):
    """Log in through the real login form."""
    go(driver, "/login")
    type_into(wait(driver).until(EC.visibility_of_element_located((By.ID, "email"))), email)
    type_into(driver.find_element(By.ID, "password"), password)
    click(driver, driver.find_element(By.CSS_SELECTOR, "button[type=submit]"))


def logout(driver):
    """Forget the login token in this browser and start from the home page."""
    go(driver, "/")
    driver.execute_script("localStorage.clear();")


def ensure_logged_in(driver):
    """Log in fast: put a fresh token in the browser instead of typing the form."""
    if not driver.current_url.startswith(BASE_URL):
        go(driver, "/")
    if not driver.execute_script("return localStorage.getItem('access_token');"):
        token = api_token()
        driver.execute_script("localStorage.setItem('access_token', arguments[0]);", token)


def wait_for_download(folder, suffix=".pdf", seconds=60, before=()):
    """Wait for a finished download in `folder` that wasn't there before."""
    end = time.time() + seconds
    while time.time() < end:
        done = [
            f
            for f in os.listdir(folder)
            if f.endswith(suffix) and f not in before and not f.endswith(".crdownload")
        ]
        if done:
            return os.path.join(folder, done[0])
        time.sleep(0.5)
    raise AssertionError(f"No {suffix} file was downloaded within {seconds} s")
