import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager


ROOT_DIR = Path(__file__).resolve().parent
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

MAIN_UPDATE_LABELS = {
    "tests/test_auth_regression.py::test_user_register_login_logout": "User registration/login/logout",
    "tests/test_auth_regression.py::test_admin_login_logout": "Admin login/logout",
    "tests/test_catalog_checkout_regression.py::test_product_search_filter": "Product search/filter",
    "tests/test_catalog_checkout_regression.py::test_add_to_cart": "Add to cart",
    "tests/test_catalog_checkout_regression.py::test_checkout_with_cod": "Checkout with COD",
    "tests/test_orders_regression.py::test_admin_updates_order_status": "Admin updates order status",
    "tests/test_orders_regression.py::test_user_notification_and_tracking_update": "User sees notification/tracking update",
    "tests/test_orders_regression.py::test_cancel_order_rule_validation": "Cancel order rule validation",
    "tests/test_bulk_custom_regression.py::test_bulk_order_validation": "Bulk order validation",
    "tests/test_bulk_custom_regression.py::test_custom_cake_request_submission": "Custom cake request submission",
}


def _as_bool(value: Optional[str], default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _build_driver() -> webdriver.Chrome:
    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    if _as_bool(os.getenv("E2E_HEADLESS"), default=True):
        options.add_argument("--headless=new")

    custom_driver_path = os.getenv("CHROMEDRIVER_PATH")
    if custom_driver_path:
        service = Service(custom_driver_path)
    else:
        service = Service(ChromeDriverManager().install())

    return webdriver.Chrome(service=service, options=options)


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.getenv("E2E_BASE_URL", "http://localhost:5173").rstrip("/")


@pytest.fixture
def driver() -> webdriver.Chrome:
    driver = _build_driver()
    driver.set_page_load_timeout(int(os.getenv("E2E_PAGELOAD_TIMEOUT", "45")))
    yield driver
    driver.quit()


@pytest.fixture
def wait(driver: webdriver.Chrome) -> WebDriverWait:
    timeout = int(os.getenv("E2E_WAIT_TIMEOUT", "20"))
    return WebDriverWait(driver, timeout)


@pytest.fixture
def clean_state(driver: webdriver.Chrome, base_url: str) -> webdriver.Chrome:
    driver.get(base_url)
    driver.delete_all_cookies()
    driver.execute_script("window.localStorage.clear(); window.sessionStorage.clear();")
    driver.get(base_url)
    return driver


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when != "call" or not report.failed:
        return

    driver = item.funcargs.get("driver")
    if not driver:
        return

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_path = ARTIFACTS_DIR / f"{item.name}_{timestamp}.png"
    driver.save_screenshot(str(screenshot_path))
    report.sections.append(("screenshot", f"Saved screenshot: {screenshot_path}"))


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    def resolve_status(nodeid):
        if any(getattr(rep, "nodeid", "") == nodeid for rep in terminalreporter.stats.get("failed", [])):
            return "FAILED"
        if any(getattr(rep, "nodeid", "") == nodeid for rep in terminalreporter.stats.get("error", [])):
            return "ERROR"
        if any(getattr(rep, "nodeid", "") == nodeid for rep in terminalreporter.stats.get("skipped", [])):
            return "SKIPPED"
        if any(getattr(rep, "nodeid", "") == nodeid for rep in terminalreporter.stats.get("passed", [])):
            return "PASSED"
        return "NOT RUN"

    terminalreporter.write_sep("=", "main update")
    for nodeid, label in MAIN_UPDATE_LABELS.items():
        status = resolve_status(nodeid)
        terminalreporter.write_line(f"{label}: {status}")
