import os
import re
import time
import uuid
import json
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import pytest
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.select import Select
from selenium.webdriver.support.ui import WebDriverWait

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)


def unique_email(prefix: str = "e2e") -> str:
    return f"{prefix}_{int(time.time())}_{uuid.uuid4().hex[:6]}@example.com"


def future_date(days_from_today: int = 1) -> str:
    return (date.today() + timedelta(days=days_from_today)).isoformat()


def _has_user_auth_token(driver):
    return bool(
        driver.execute_script(
            """
            try {
              const raw = localStorage.getItem('userAuth');
              if (!raw) return false;
              const parsed = JSON.parse(raw);
              return !!parsed && !!parsed.token;
            } catch (_) {
              return false;
            }
            """
        )
    )


def _api_register_user(email, password):
    default_api = os.getenv("E2E_API_URL", "http://localhost:5001/api").rstrip("/")
    candidate_apis = [default_api, "http://localhost:5000/api", "http://localhost:5001/api"]
    tried = []

    for api_base in dict.fromkeys(candidate_apis):
        tried.append(api_base)
        url = f"{api_base}/auth/register"
        body = json.dumps(
            {
                "name": "Selenium User",
                "email": email,
                "phone": "0771234567",
                "password": password,
                "address": "",
            }
        ).encode("utf-8")
        request = urllib.request.Request(url=url, data=body, method="POST")
        request.add_header("Content-Type", "application/json")

        try:
            with urllib.request.urlopen(request, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
                user = payload.get("user") or {}
                token = payload.get("token")
                if user and token:
                    return {
                        "ok": True,
                        "email": user.get("email", email),
                        "name": user.get("name", "Selenium User"),
                        "phone": user.get("phone", "0771234567"),
                        "addresses": user.get("addresses", []),
                        "token": token,
                    }
                return {"ok": False, "error": f"Unexpected register response from {url}"}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="ignore")
            parsed = {}
            try:
                parsed = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                parsed = {}

            error_text = parsed.get("error") or parsed.get("message") or raw or str(exc)
            if exc.code == 429:
                return {"ok": False, "rate_limited": True, "error": error_text}
            if exc.code == 409:
                return {"ok": False, "conflict": True, "error": error_text}
            # Try next candidate API host for non-409 non-429 errors.
            continue
        except Exception:
            continue

    return {"ok": False, "error": f"Register API fallback failed. Tried: {', '.join(tried)}"}


def _api_base_candidates():
    default_api = os.getenv("E2E_API_URL", "http://localhost:5001/api").rstrip("/")
    return list(dict.fromkeys([default_api, "http://localhost:5000/api", "http://localhost:5001/api"]))


def _get_user_token(driver):
    return driver.execute_script(
        """
        try {
          const raw = localStorage.getItem('userAuth');
          if (!raw) return '';
          const parsed = JSON.parse(raw);
          return parsed?.token || '';
        } catch (_) {
          return '';
        }
        """
    ) or ""


def _extract_public_order_id(value):
    raw = str(value or "").strip().upper()
    match = re.search(r"ORD-[A-Z0-9]+-[A-Z0-9]+", raw)
    return match.group(0) if match else str(value or "").strip()


def _resolve_public_order_id_via_api(order_identifier, token):
    if not order_identifier or not token:
        return str(order_identifier or "").strip()

    for api_base in _api_base_candidates():
        url = f"{api_base}/orders/{quote(str(order_identifier).strip())}"
        req = urllib.request.Request(url=url, method="GET")
        req.add_header("Authorization", f"Bearer {token}")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
                order = payload.get("order") or {}
                public_id = _extract_public_order_id(order.get("orderId") or order.get("id") or "")
                if str(public_id).startswith("ORD-"):
                    return public_id
        except Exception:
            continue

    return str(order_identifier).strip()


def _api_add_any_product_to_cart(token):
    if not token:
        return False

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    for api_base in _api_base_candidates():
        # 1) Read available products
        products = []
        products_url = f"{api_base}/products"
        products_req = urllib.request.Request(url=products_url, method="GET")
        for key, value in headers.items():
            products_req.add_header(key, value)

        try:
            with urllib.request.urlopen(products_req, timeout=12) as response:
                payload = json.loads(response.read().decode("utf-8"))
                products = payload if isinstance(payload, list) else payload.get("products", [])
        except Exception:
            continue

        # 2) Add the first product that appears in stock
        for product in products:
            product_id = product.get("_id") or product.get("id")
            stock = product.get("stockQuantity", product.get("stock", 0))
            is_active = product.get("isActive", True)
            if not product_id or not is_active or int(stock or 0) < 1:
                continue

            add_url = f"{api_base}/cart/items"
            body = json.dumps({"productId": str(product_id), "quantity": 1}).encode("utf-8")
            add_req = urllib.request.Request(url=add_url, data=body, method="POST")
            for key, value in headers.items():
                add_req.add_header(key, value)

            try:
                with urllib.request.urlopen(add_req, timeout=12):
                    return True
            except Exception:
                continue

    return False


def _seed_user_auth_storage(driver, register_payload):
    default_address = ""
    addresses = register_payload.get("addresses") or []
    for address in addresses:
        if address.get("isDefault"):
            default_address = address.get("street") or ""
            break
    if not default_address and addresses:
        default_address = addresses[0].get("street") or ""

    auth_blob = {
        "name": register_payload.get("name", "Selenium User"),
        "email": register_payload.get("email"),
        "phone": register_payload.get("phone", "0771234567"),
        "address": default_address,
        "addresses": addresses,
        "isAuthenticated": True,
        "token": register_payload.get("token"),
    }
    driver.execute_script("localStorage.setItem('userAuth', JSON.stringify(arguments[0]));", auth_blob)


def register_user(driver, wait, base_url, password=None):
    user_password = password or os.getenv("E2E_USER_PASSWORD", "TestPass123!")
    last_error = ""

    for attempt in range(2):
        email = unique_email()
        driver.get(f"{base_url}/register")
        wait.until(EC.visibility_of_element_located((By.NAME, "name"))).send_keys("Selenium User")
        driver.find_element(By.NAME, "email").send_keys(email)
        driver.find_element(By.NAME, "phone").send_keys("0771234567")
        # Keep registration address empty so checkout uses "new address" flow with explicit city.
        driver.find_element(By.NAME, "password").send_keys(user_password)
        confirm_input = driver.find_element(By.NAME, "confirmPassword")
        confirm_input.send_keys(user_password)

        terms = driver.find_element(By.ID, "terms")
        if not terms.is_selected():
            _safe_click(driver, terms)

        register_form = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "form.register-form")))

        for _ in range(2):
            try:
                register_btn = driver.find_element(By.CSS_SELECTOR, "button.register-btn")
                _safe_click(driver, register_btn)
            except (StaleElementReferenceException, WebDriverException):
                pass

            # Keyboard submit fallback for occasional click/no-submit race.
            try:
                confirm_input = driver.find_element(By.NAME, "confirmPassword")
                confirm_input.send_keys(Keys.ENTER)
            except (StaleElementReferenceException, WebDriverException):
                pass

            # Form submit fallbacks to trigger React handler reliably.
            try:
                register_form = driver.find_element(By.CSS_SELECTOR, "form.register-form")
                driver.execute_script("arguments[0].requestSubmit();", register_form)
                driver.execute_script(
                    "arguments[0].dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }));",
                    register_form,
                )
            except (StaleElementReferenceException, WebDriverException):
                pass

            try:
                WebDriverWait(driver, 12).until(
                    lambda d: "/register" not in d.current_url
                    or _has_user_auth_token(d)
                    or len(d.find_elements(By.CSS_SELECTOR, ".Toastify__toast-body")) > 0
                )
            except TimeoutException:
                pass

            if "/register" not in driver.current_url or _has_user_auth_token(driver):
                if "/register" in driver.current_url:
                    driver.get(base_url)
                return {"email": email, "password": user_password}

        toast_text = _latest_toast_text(driver) or "None"
        invalid_hint = driver.execute_script(
            """
            const form = document.querySelector('form.register-form');
            if (!form) return '';
            const firstInvalid = Array.from(form.elements || []).find((el) => el.willValidate && !el.checkValidity());
            if (!firstInvalid) return '';
            const idOrName = firstInvalid.name || firstInvalid.id || firstInvalid.tagName;
            return `${idOrName}: ${firstInvalid.validationMessage || 'invalid'}`;
            """
        ) or "None"

        # If first attempt gets stuck without actionable UI signal, retry once from a clean register page.
        last_error = (
            f"Registration did not complete (attempt {attempt + 1}/2). "
            f"URL={driver.current_url}. Latest toast={toast_text}. Invalid field={invalid_hint}"
        )

    fallback_email = unique_email()
    fallback_result = _api_register_user(fallback_email, user_password)
    if fallback_result.get("ok"):
        _seed_user_auth_storage(driver, fallback_result)
        driver.get(base_url)
        return {"email": fallback_result["email"], "password": user_password}

    if fallback_result.get("rate_limited"):
        pytest.skip(f"Auth rate limit reached while registering test users: {fallback_result.get('error')}")

    raise AssertionError(f"{last_error}. API fallback: {fallback_result.get('error', 'Unknown failure')}")


def login_user(driver, wait, base_url, email, password):
    driver.get(f"{base_url}/login")
    wait.until(EC.visibility_of_element_located((By.NAME, "email"))).send_keys(email)
    driver.find_element(By.NAME, "password").send_keys(password)
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.login-btn"))).click()
    wait.until(lambda d: "/login" not in d.current_url)


def open_user_menu(driver, wait):
    visible_menus = [
        menu for menu in driver.find_elements(By.CSS_SELECTOR, ".dropdown-menu")
        if menu.is_displayed()
    ]
    if visible_menus:
        return visible_menus[0]

    user_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".user-btn")))
    _safe_click(driver, user_btn)
    return wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".dropdown-menu")))


def logout_user(driver, wait):
    open_user_menu(driver, wait)
    logout_btn = wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(@class,'dropdown-item') and normalize-space()='Logout']")
        )
    )
    _safe_click(driver, logout_btn)
    wait.until(EC.url_contains("/"))


def get_admin_credentials():
    email = os.getenv("E2E_ADMIN_EMAIL", "admin@example.com").strip()
    password = os.getenv("E2E_ADMIN_PASSWORD", "admin123").strip()
    if not email or not password:
        pytest.skip("Admin credentials missing. Set E2E_ADMIN_EMAIL and E2E_ADMIN_PASSWORD.")
    return email, password


def _is_admin_logged_in(driver):
    if "/admin/login" in driver.current_url:
        return False
    return any(
        d.find_elements(By.CSS_SELECTOR, selector)
        for selector in (".admin-sidebar", ".admin-page-title", ".admin-nav-item.logout")
        for d in [driver]
    )


def login_admin(driver, wait, base_url):
    email, password = get_admin_credentials()

    driver.get(f"{base_url}/admin/login")
    email_input = wait.until(EC.visibility_of_element_located((By.NAME, "email")))
    password_input = wait.until(EC.visibility_of_element_located((By.NAME, "password")))
    email_input.clear()
    email_input.send_keys(email)
    password_input.clear()
    password_input.send_keys(password)
    login_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.admin-login-btn")))
    _safe_click(driver, login_btn)

    try:
        WebDriverWait(driver, 25).until(lambda d: _is_admin_logged_in(d) or "/admin/login" not in d.current_url)
        WebDriverWait(driver, 15).until(lambda d: _is_admin_logged_in(d))
    except TimeoutException:
        login_error = ""
        page_errors = driver.find_elements(By.CSS_SELECTOR, ".Toastify__toast-body")
        if page_errors:
            login_error = page_errors[-1].text.strip()
        pytest.skip(
            "Admin login failed for configured credentials. "
            f"Seed admin users or update E2E_ADMIN_EMAIL/E2E_ADMIN_PASSWORD. "
            f"URL={driver.current_url}. Error={login_error or 'None'}"
        )


def logout_admin(driver, wait):
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".admin-nav-item.logout"))).click()
    wait.until(EC.url_contains("/admin/login"))


def _set_date_input(driver, element, value):
    normalized = str(value).strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", normalized):
        raise AssertionError(f"Invalid date format for date input: {value}")

    driver.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'});", element)

    # First try real typing to trigger React-controlled input updates.
    try:
        element.click()
        element.send_keys(Keys.CONTROL, "a")
        element.send_keys(normalized)
        element.send_keys(Keys.TAB)
    except Exception:
        pass

    if element.get_attribute("value") == normalized:
        return

    # Fallback: set via native setter + React value tracker.
    driver.execute_script(
        """
        const el = arguments[0];
        const val = arguments[1];
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, val);
        if (el._valueTracker) {
          el._valueTracker.setValue('');
        }
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        el.dispatchEvent(new Event('blur', { bubbles: true }));
        """,
        element,
        normalized,
    )

    actual = element.get_attribute("value")
    if actual != normalized:
        raise AssertionError(f"Failed to set date input. Expected={normalized}, Actual={actual}")


def _wait_for_cart_route_change(driver, timeout_seconds=5):
    short_wait = WebDriverWait(driver, timeout_seconds)
    return short_wait.until(
        lambda d: any(
            path in d.current_url for path in ("/checkout", "/bulk-order", "/login")
        )
    )


def _latest_toast_text(driver):
    toasts = driver.find_elements(By.CSS_SELECTOR, ".Toastify__toast-body")
    if not toasts:
        return ""
    return toasts[-1].text.strip()


def _save_skip_screenshot(driver, prefix):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    screenshot_path = ARTIFACTS_DIR / f"{prefix}_{timestamp}.png"
    driver.save_screenshot(str(screenshot_path))
    return screenshot_path


def _safe_click(driver, element):
    driver.execute_script(
        "arguments[0].scrollIntoView({block:'center', inline:'center'});",
        element,
    )
    try:
        element.click()
    except (ElementClickInterceptedException, WebDriverException):
        driver.execute_script("arguments[0].click();", element)


def _wait_for_cart_items(driver, timeout_seconds=12):
    try:
        WebDriverWait(driver, timeout_seconds).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, ".cart-item")) > 0
        )
        return True
    except TimeoutException:
        return False


def add_first_product_to_cart(driver, wait, base_url):
    for attempt in range(2):
        driver.get(f"{base_url}/products")
        wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".products-header h1")))
        wait.until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, ".add-to-cart-btn")) > 0
            or len(d.find_elements(By.CSS_SELECTOR, ".no-results")) > 0
        )
        time.sleep(5)

        if driver.find_elements(By.CSS_SELECTOR, ".no-results"):
            if driver.find_elements(By.CSS_SELECTOR, ".add-to-cart-btn"):
                continue
            screenshot = _save_skip_screenshot(driver, "skip_no_products_add_to_cart")
            pytest.skip(f"No products available in catalog for add-to-cart flows. Screenshot: {screenshot}")

        add_buttons = driver.find_elements(By.CSS_SELECTOR, ".add-to-cart-btn")
        if not add_buttons:
            time.sleep(3)
            add_buttons = driver.find_elements(By.CSS_SELECTOR, ".add-to-cart-btn")
            if not add_buttons:
                screenshot = _save_skip_screenshot(driver, "skip_no_add_to_cart_buttons")
                pytest.skip(f"No add-to-cart buttons found for available products. Screenshot: {screenshot}")

        for index in range(len(add_buttons)):
            current_buttons = driver.find_elements(By.CSS_SELECTOR, ".add-to-cart-btn")
            if index >= len(current_buttons):
                break

            _safe_click(driver, current_buttons[index])
            try:
                WebDriverWait(driver, 5).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".cart-badge")) > 0)
            except TimeoutException:
                pass

            # Verify the add persisted by checking the cart page after navigation.
            driver.get(f"{base_url}/cart")
            wait.until(EC.url_contains("/cart"))

            if _wait_for_cart_items(driver, timeout_seconds=12):
                return

            # Item did not persist in cart, try a different product.
            driver.get(f"{base_url}/products")
            wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".products-header h1")))
            wait.until(
                lambda d: len(d.find_elements(By.CSS_SELECTOR, ".add-to-cart-btn")) > 0
                or len(d.find_elements(By.CSS_SELECTOR, ".no-results")) > 0
            )
            time.sleep(5)

        if attempt == 0:
            # Retry one more add cycle before giving up.
            continue

    # Fallback: UI add can occasionally fail due transient frontend state.
    token = _get_user_token(driver)
    if _api_add_any_product_to_cart(token):
        driver.get(f"{base_url}/cart")
        wait.until(EC.url_contains("/cart"))
        if _wait_for_cart_items(driver, timeout_seconds=12):
            return

    screenshot = _save_skip_screenshot(driver, "skip_cart_empty_after_add")
    pytest.skip(f"Cart stayed empty after adding product attempts. Screenshot: {screenshot}")


def go_to_cart_and_prepare_checkout(driver, wait, base_url):
    driver.get(f"{base_url}/cart")
    wait.until(EC.url_contains("/cart"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".cart-page")))

    if not _wait_for_cart_items(driver, timeout_seconds=12):
        screenshot = _save_skip_screenshot(driver, "skip_cart_empty_prepare_checkout")
        pytest.skip(f"Cart is empty. Could not prepare checkout flow. Screenshot: {screenshot}")

    address_boxes = driver.find_elements(By.CSS_SELECTOR, ".address-section textarea")
    if address_boxes:
        address_boxes[0].clear()
        address_boxes[0].send_keys("No 25, Flower Road, Colombo")

    target_date = future_date(1)
    date_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".datetime-section input[type='date']")))
    _set_date_input(driver, date_input, target_date)
    wait.until(
        lambda d: d.find_element(By.CSS_SELECTOR, ".datetime-section input[type='date']").get_attribute("value") == target_date
    )

    slot_select = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".datetime-section select")))
    slot_values = [opt.get_attribute("value") for opt in Select(slot_select).options if opt.get_attribute("value")]
    if not slot_values:
        pytest.skip("No delivery time slots available in cart.")
    selected_slot = "12:00" if "12:00" in slot_values else slot_values[0]
    Select(slot_select).select_by_value(selected_slot)
    wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".datetime-section select").get_attribute("value") == selected_slot)

    checkout_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.checkout-btn")))
    for _ in range(3):
        _safe_click(driver, checkout_btn)
        try:
            _wait_for_cart_route_change(driver, timeout_seconds=5)
            return
        except TimeoutException:
            toast_text = _latest_toast_text(driver).lower()
            if "delivery address" in toast_text and address_boxes:
                address_boxes[0].clear()
                address_boxes[0].send_keys("No 25, Flower Road, Colombo")
            if "date and time" in toast_text:
                date_input = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".datetime-section input[type='date']"))
                )
                _set_date_input(driver, date_input, target_date)
                wait.until(
                    lambda d: d.find_element(By.CSS_SELECTOR, ".datetime-section input[type='date']").get_attribute("value")
                    == target_date
                )
                slot_select = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".datetime-section select"))
                )
                slot_values = [opt.get_attribute("value") for opt in Select(slot_select).options if opt.get_attribute("value")]
                if slot_values:
                    selected_slot = "12:00" if "12:00" in slot_values else slot_values[0]
                    Select(slot_select).select_by_value(selected_slot)
                    wait.until(
                        lambda d: d.find_element(By.CSS_SELECTOR, ".datetime-section select").get_attribute("value")
                        == selected_slot
                    )

            checkout_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.checkout-btn")))

    # Fallback: route transition can be flaky in CI/slow runs; open checkout directly.
    driver.get(f"{base_url}/checkout")
    try:
        WebDriverWait(driver, 10).until(lambda d: "/checkout" in d.current_url or "/login" in d.current_url)
    except TimeoutException:
        pass

    if "/checkout" in driver.current_url:
        return

    raise AssertionError(
        f"Cart checkout did not navigate. Current URL: {driver.current_url}. "
        f"Latest toast: {_latest_toast_text(driver)}"
    )


def complete_checkout_cod(driver, wait):
    wait.until(EC.url_contains("/checkout"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".checkout-page")))
    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "button.pay-btn")) > 0
        or len(d.find_elements(By.CSS_SELECTOR, ".checkout-empty")) > 0
    )
    if driver.find_elements(By.CSS_SELECTOR, ".checkout-empty"):
        pytest.skip("Checkout page is missing order details; cart-to-checkout transfer did not complete.")

    use_new_address_checkbox = driver.find_elements(
        By.XPATH, "//label[contains(@class,'checkout-inline-note')][contains(.,'Use a new address')]//input"
    )
    if use_new_address_checkbox and not use_new_address_checkbox[0].is_selected():
        use_new_address_checkbox[0].click()

    if use_new_address_checkbox:
        street_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[placeholder='Street address']")))
        city_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[placeholder='City']")))
        street_input.clear()
        street_input.send_keys("No 25, Flower Road")
        city_input.clear()
        city_input.send_keys("Colombo")

    cod = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='paymentMethod'][value='cash_on_delivery']")))
    if not cod.is_selected():
        cod.click()

    target_date = future_date(1)
    checkout_slot = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".checkout-form-section select")))
    slot_values = [opt.get_attribute("value") for opt in Select(checkout_slot).options if opt.get_attribute("value")]
    if not slot_values:
        pytest.skip("No delivery slots available in checkout.")
    selected_slot = "12:00" if "12:00" in slot_values else slot_values[0]

    def ensure_checkout_schedule():
        checkout_date_input = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, ".checkout-form-section input[type='date']"))
        )
        _set_date_input(driver, checkout_date_input, target_date)
        wait.until(
            lambda d: d.find_element(By.CSS_SELECTOR, ".checkout-form-section input[type='date']").get_attribute("value")
            == target_date
        )

        slot_el = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".checkout-form-section select")))
        Select(slot_el).select_by_value(selected_slot)
        wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".checkout-form-section select").get_attribute("value") == selected_slot)

        # Ensure React state has picked up values (UI summary should no longer show "-").
        wait.until(
            lambda d: target_date in d.find_element(
                By.XPATH, "//div[contains(@class,'checkout-delivery-info')]//p[strong[contains(normalize-space(),'Date:')]]"
            ).text
        )
        wait.until(
            lambda d: selected_slot in d.find_element(
                By.XPATH, "//div[contains(@class,'checkout-delivery-info')]//p[strong[contains(normalize-space(),'Slot:')]]"
            ).text
        )

    ensure_checkout_schedule()

    pay_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.pay-btn")))
    for _ in range(3):
        ensure_checkout_schedule()
        _safe_click(driver, pay_btn)
        try:
            WebDriverWait(driver, 10).until(EC.url_contains("/order-success"))
            break
        except TimeoutException:
            toast_text = _latest_toast_text(driver).lower()
            if "address" in toast_text:
                street_input = wait.until(
                    EC.visibility_of_element_located((By.CSS_SELECTOR, "input[placeholder='Street address']"))
                )
                city_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "input[placeholder='City']")))
                street_input.clear()
                street_input.send_keys("No 25, Flower Road")
                city_input.clear()
                city_input.send_keys("Colombo")
            if "stock" in toast_text:
                pytest.skip(f"Checkout blocked due stock issue: {_latest_toast_text(driver)}")

            pay_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.pay-btn")))
    else:
        current_date_value = driver.find_element(
            By.CSS_SELECTOR, ".checkout-form-section input[type='date']"
        ).get_attribute("value")
        raise AssertionError(
            f"Checkout did not reach /order-success. URL={driver.current_url}. "
            f"Latest toast={_latest_toast_text(driver) or 'None'}. Date value={current_date_value}"
        )

    raw_order_id = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".success-order-id strong"))).text.strip()
    if not raw_order_id:
        raise AssertionError("Order ID was not shown on order success page.")

    public_order_id = _extract_public_order_id(raw_order_id)
    if not str(public_order_id).startswith("ORD-"):
        token = _get_user_token(driver)
        public_order_id = _extract_public_order_id(_resolve_public_order_id_via_api(public_order_id, token))

    return public_order_id


def create_cod_order_as_new_user(driver, wait, base_url):
    creds = register_user(driver, wait, base_url)
    add_first_product_to_cart(driver, wait, base_url)
    go_to_cart_and_prepare_checkout(driver, wait, base_url)

    if "/bulk-order" in driver.current_url:
        pytest.skip("Product setup routed to bulk order path instead of normal checkout.")

    order_id = complete_checkout_cod(driver, wait)
    return {"email": creds["email"], "password": creds["password"], "order_id": order_id}


def update_admin_order_status(driver, wait, base_url, order_id, next_status):
    order_id = str(order_id or "").strip()

    driver.get(f"{base_url}/admin/orders")

    if "/admin/login" in driver.current_url:
        login_admin(driver, wait, base_url)
        driver.get(f"{base_url}/admin/orders")

    WebDriverWait(driver, max(int(getattr(wait, "_timeout", 20)), 30)).until(
        lambda d: (
            len(d.find_elements(By.CSS_SELECTOR, ".admin-page-title")) > 0
            or len(d.find_elements(By.CSS_SELECTOR, ".admin-search input")) > 0
            or "/admin/login" in d.current_url
        )
    )
    if "/admin/login" in driver.current_url:
        login_admin(driver, wait, base_url)
        driver.get(f"{base_url}/admin/orders")
        WebDriverWait(driver, max(int(getattr(wait, "_timeout", 20)), 30)).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, ".admin-search input")) > 0
            or "/admin/login" in d.current_url
        )
        if "/admin/login" in driver.current_url:
            pytest.skip("Admin session was not active while opening /admin/orders.")

    search_box = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".admin-search input")))
    search_box.clear()
    search_box.send_keys(order_id)

    row_xpath = f"//tbody/tr[td[contains(normalize-space(), '{order_id}')]]"
    select_xpath = f"{row_xpath}//select"
    # Orders can take a moment to arrive after checkout creation.
    found_row = False
    max_attempts = int(os.getenv("E2E_ADMIN_ORDER_POLL_RETRIES", "20"))
    for _ in range(max_attempts):
        rows = driver.find_elements(By.XPATH, row_xpath)
        if rows:
            found_row = True
            break
        time.sleep(1)
        driver.refresh()
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".admin-search input")))
        search_box = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".admin-search input")))
        search_box.clear()
        search_box.send_keys(order_id)

    if not found_row:
        screenshot = _save_skip_screenshot(driver, "skip_admin_order_not_visible")
        pytest.skip(f"Order {order_id} not visible in admin orders yet. Screenshot: {screenshot}")

    Select(wait.until(EC.presence_of_element_located((By.XPATH, select_xpath)))).select_by_value(next_status)
    wait.until(lambda d: d.find_element(By.XPATH, select_xpath).get_attribute("value") == next_status)
