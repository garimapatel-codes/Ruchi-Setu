"""One Chrome window for the whole run, plus the settings every test uses.

Settings (environment variables):
  E2E_BASE_URL   the website     (default http://localhost:5173)
  E2E_API_URL    the backend     (default http://127.0.0.1:8000)
  E2E_EMAIL / E2E_PASSWORD       a seller login (default the Lakshmi demo account)
  E2E_HEADLESS=0                 show the browser while it runs
  CHROMEDRIVER                   path to a chromedriver, only if Selenium can't find one itself
"""

import os
import time
import uuid

import pytest
from helpers import API_URL, BASE_URL, api, logout
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


@pytest.fixture(scope="session")
def download_dir(tmp_path_factory):
    return str(tmp_path_factory.mktemp("downloads"))


@pytest.fixture(scope="session")
def run_id():
    """A short tag that makes names from this run unique (e.g. 'Sel Mart 4f2a')."""
    return uuid.uuid4().hex[:4]


@pytest.fixture(scope="session", autouse=True)
def backend_is_awake():
    """The free server sleeps; wake it before the first test (can take a minute)."""
    end = time.time() + 180
    while True:
        try:
            status, data = api("/health", timeout=90)
            if status == 200 and data == {"ok": True}:
                return
        except OSError:
            pass
        if time.time() > end:
            pytest.exit(f"Backend at {API_URL} is not answering /health", returncode=2)
        time.sleep(5)


@pytest.fixture(scope="session")
def driver(download_dir):
    options = webdriver.ChromeOptions()
    if os.getenv("E2E_HEADLESS", "1") != "0":
        options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    # A fake microphone, so the voice test can record without a real one.
    options.add_argument("--use-fake-ui-for-media-stream")
    options.add_argument("--use-fake-device-for-media-stream")
    options.add_experimental_option(
        "prefs",
        {
            "download.default_directory": download_dir,
            "download.prompt_for_download": False,
            "plugins.always_open_pdf_externally": True,
        },
    )
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    service = Service(os.environ["CHROMEDRIVER"]) if os.getenv("CHROMEDRIVER") else None
    browser = webdriver.Chrome(options=options, service=service)
    browser.set_page_load_timeout(120)
    print(f"\nTesting website {BASE_URL} with backend {API_URL}")
    yield browser
    browser.quit()


@pytest.fixture
def logged_out(driver):
    logout(driver)
    return driver


@pytest.fixture
def seller(driver):
    """A browser logged in as the demo seller."""
    from helpers import ensure_logged_in

    ensure_logged_in(driver)
    return driver


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a screenshot of the page whenever a test fails."""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed and "driver" in item.fixturenames:
        browser = item.funcargs.get("driver") or item.funcargs.get("seller")
        if browser is not None:
            os.makedirs("screenshots", exist_ok=True)
            path = os.path.join("screenshots", f"{item.name}.png")
            try:
                browser.save_screenshot(path)
                report.sections.append(("screenshot", path))
            except Exception:  # noqa: BLE001 - a screenshot must never hide the real failure
                pass
