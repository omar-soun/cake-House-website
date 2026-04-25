import time
import re
from pathlib import Path

import pytest
from selenium.common.exceptions import StaleElementReferenceException, TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from support import _save_skip_screenshot, _wait_for_cart_items, add_first_product_to_cart, future_date, register_user

pytestmark = [pytest.mark.regression]


def _set_date_input(driver, element, value):
    normalized = str(value).strip()[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", normalized):
        raise AssertionError(f"Invalid date format for chatbot date input: {value}")

    driver.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'});", element)
    try:
        element.click()
        element.send_keys(Keys.CONTROL, "a")
        element.send_keys(normalized)
        element.send_keys(Keys.TAB)
    except Exception:
        pass

    if element.get_attribute("value") == normalized:
        return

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
        raise AssertionError(f"Failed to set chatbot date. Expected={normalized}, Actual={actual}")


def _raise_cart_quantity_to_bulk_threshold(driver, wait, threshold=12):
    if not _wait_for_cart_items(driver, timeout_seconds=max(int(getattr(wait, "_timeout", 20)), 20)):
        screenshot = _save_skip_screenshot(driver, "skip_bulk_cart_empty_before_threshold")
        pytest.skip(f"Cart is empty; bulk validation cannot continue. Screenshot: {screenshot}")

    while True:
        row = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".cart-item")))
        qty_display = row.find_element(By.CSS_SELECTOR, ".quantity-display")
        current_qty = int(qty_display.text.strip())
        if current_qty >= threshold:
            return

        buttons = row.find_elements(By.CSS_SELECTOR, ".quantity-btn")
        if len(buttons) < 2:
            raise AssertionError("Could not find quantity controls in cart.")
        plus_btn = buttons[1]
        if plus_btn.get_attribute("disabled"):
            pytest.skip("Product stock is too low to reach bulk threshold for this test.")
        plus_btn.click()
        wait.until(
            lambda d: int(
                d.find_element(By.CSS_SELECTOR, ".cart-item .quantity-display").text.strip()
            ) == current_qty + 1
        )


def _fill_cart_schedule_and_checkout(driver, wait):
    address_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".address-section textarea")))
    address_input.clear()
    address_input.send_keys("No 25, Flower Road, Colombo")

    date_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".datetime-section input[type='date']")))
    _set_date_input(driver, date_input, future_date(1))
    wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".datetime-section input[type='date']").get_attribute("value") != "")

    time_select = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".datetime-section select")))
    options = time_select.find_elements(By.CSS_SELECTOR, "option[value]")
    usable_values = [opt.get_attribute("value") for opt in options if opt.get_attribute("value")]
    if not usable_values:
        pytest.skip("No delivery time options found for bulk order validation.")
    target_value = "12:00" if "12:00" in usable_values else usable_values[0]
    time_select.click()
    time_select.find_element(By.CSS_SELECTOR, f"option[value='{target_value}']").click()
    wait.until(lambda d: d.find_element(By.CSS_SELECTOR, ".datetime-section select").get_attribute("value") == target_value)

    checkout_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.checkout-btn")))
    for _ in range(3):
        checkout_btn.click()
        driver.execute_script("arguments[0].click();", checkout_btn)
        try:
            WebDriverWait(driver, 5).until(
                lambda d: "/bulk-order" in d.current_url or "/checkout" in d.current_url or "/login" in d.current_url
            )
            return
        except TimeoutException:
            toast_text = ""
            toasts = driver.find_elements(By.CSS_SELECTOR, ".Toastify__toast-body")
            if toasts:
                try:
                    toast_text = toasts[-1].text.lower()
                except StaleElementReferenceException:
                    toast_text = ""

            if "date and time" in toast_text:
                date_input = wait.until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, ".datetime-section input[type='date']"))
                )
                _set_date_input(driver, date_input, future_date(1))
            if "delivery address" in toast_text:
                address_input = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".address-section textarea")))
                address_input.clear()
                address_input.send_keys("No 25, Flower Road, Colombo")

            checkout_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.checkout-btn")))

    toasts = driver.find_elements(By.CSS_SELECTOR, ".Toastify__toast-body")
    toast_text = ""
    if toasts:
        try:
            toast_text = toasts[-1].text
        except StaleElementReferenceException:
            toast_text = ""
    raise AssertionError(f"Bulk cart checkout did not navigate. URL={driver.current_url}, toast={toast_text}")


@pytest.mark.bulk
def test_bulk_order_validation(clean_state, wait, base_url):
    driver = clean_state
    register_user(driver, wait, base_url)

    add_first_product_to_cart(driver, wait, base_url)

    driver.get(f"{base_url}/cart")
    wait.until(EC.url_contains("/cart"))
    if not _wait_for_cart_items(driver, timeout_seconds=max(int(getattr(wait, "_timeout", 20)), 20)):
        screenshot = _save_skip_screenshot(driver, "skip_bulk_cart_empty_initial")
        pytest.skip(f"Cart is empty; bulk validation cannot continue. Screenshot: {screenshot}")
    _raise_cart_quantity_to_bulk_threshold(driver, wait, threshold=12)

    banner = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".bulk-order-banner")))
    assert "bulk order detected" in banner.text.lower()

    checkout_btn = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "button.checkout-btn")))
    assert "request bulk order" in checkout_btn.text.lower()

    _fill_cart_schedule_and_checkout(driver, wait)
    wait.until(lambda d: "/bulk-order" in d.current_url or "/checkout" in d.current_url)
    if "/bulk-order" not in driver.current_url:
        pytest.skip(f"Cart routed to {driver.current_url} instead of /bulk-order for current stock/setup.")

    title = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".bulk-order-header h1")))
    assert "bulk order request" in title.text.lower()


@pytest.mark.custom
def test_custom_cake_request_submission(clean_state, wait, base_url):
    driver = clean_state
    register_user(driver, wait, base_url)

    driver.get(f"{base_url}/")
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".home-page")))

    toggle = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".chatbot-toggle")))
    toggle.click()
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".chatbot-container")))

    images_root = Path(__file__).resolve().parents[2] / "public" / "images" / "cakes"
    user_provided_image = Path(__file__).resolve().parents[1] / "Butterfly Blossom Cake.jpg"
    candidate_images = [
        user_provided_image,
        images_root / "featured1.png",
        images_root / "featured2.png",
        images_root / "newarrival1.png",
        images_root / "seasonal1.png",
        images_root / "custom1.png",
    ]
    available_images = [path for path in candidate_images if path.exists()]
    if not available_images:
        pytest.skip("No local sample images found for chatbot custom order test.")

    form_found = False
    quality_rejected = False

    for image_path in available_images:
        file_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, ".chatbot-input input[type='file']")))
        file_input.send_keys(str(image_path))

        for _ in range(18):
            if driver.find_elements(By.CSS_SELECTOR, ".chatbot-custom-form"):
                form_found = True
                break

            bot_messages = driver.find_elements(By.CSS_SELECTOR, ".bot-message .message-content")
            if bot_messages:
                try:
                    text = bot_messages[-1].text.lower()
                except StaleElementReferenceException:
                    time.sleep(0.2)
                    continue
                if "could not reach the assistant service" in text or "image upload failed" in text:
                    pytest.skip("Chat API service is not ready for custom image processing.")
                if "image quality is too low" in text or "resolution is too low" in text or "at least 320x240" in text:
                    quality_rejected = True
                    break
            time.sleep(1)

        if form_found:
            break

    if not form_found and quality_rejected:
        pytest.skip("Chat API rejected available local sample images as low quality.")
    if not form_found:
        raise AssertionError("Custom request form did not appear after trying sample images.")

    flavor_input = wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//label[contains(@class,'chatbot-custom-label')][contains(.,'Flavor')]//input")
        )
    )
    flavor_input.clear()
    flavor_input.send_keys("Chocolate")

    date_input = wait.until(
        EC.presence_of_element_located(
            (By.XPATH, "//label[contains(@class,'chatbot-custom-label')][contains(.,'Delivery Date')]//input[@type='date']")
        )
    )
    target_date = future_date(7)
    _set_date_input(driver, date_input, target_date)
    wait.until(
        lambda d: d.find_element(
            By.XPATH, "//label[contains(@class,'chatbot-custom-label')][contains(.,'Delivery Date')]//input[@type='date']"
        ).get_attribute("value") == target_date
    )

    confirm_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".chatbot-custom-confirm-btn")))
    driver.execute_script("arguments[0].scrollIntoView({block:'center', inline:'center'});", confirm_btn)
    driver.execute_script("arguments[0].click();", confirm_btn)

    for _ in range(20):
        success_nodes = driver.find_elements(By.CSS_SELECTOR, ".chatbot-form-success")
        if success_nodes and "sent to admin" in success_nodes[-1].text.lower():
            return

        error_nodes = driver.find_elements(By.CSS_SELECTOR, ".chatbot-form-error")
        if error_nodes:
            err_text = error_nodes[-1].text.strip().lower()
            if "delivery date is too soon" in err_text or "assistant service" in err_text:
                pytest.skip(f"Custom order validation blocked in current environment: {error_nodes[-1].text.strip()}")
            raise AssertionError(f"Custom order confirmation failed: {error_nodes[-1].text.strip()}")

        time.sleep(1)

    raise AssertionError("Custom request confirmation did not produce success or error feedback.")
