import time

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from support import (
    create_cod_order_as_new_user,
    login_admin,
    login_user,
    logout_admin,
    logout_user,
    update_admin_order_status,
)

pytestmark = [pytest.mark.regression, pytest.mark.orders]


def _open_tracking_page(driver, wait, base_url, order_id):
    driver.get(f"{base_url}/orders/{order_id}/tracking")
    wait.until(EC.url_contains(f"/orders/{order_id}/tracking"))
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".order-tracking-summary")))


def _current_tracking_status(wait):
    status_el = wait.until(
        EC.visibility_of_element_located(
            (By.XPATH, "//div[contains(@class,'tracking-summary-item')][span[normalize-space()='Current Status']]/strong")
        )
    )
    return status_el.text.strip().lower()


def test_admin_updates_order_status(clean_state, wait, base_url):
    driver = clean_state
    ctx = create_cod_order_as_new_user(driver, wait, base_url)

    login_admin(driver, wait, base_url)
    update_admin_order_status(driver, wait, base_url, ctx["order_id"], "in_progress")

    row = wait.until(
        EC.presence_of_element_located((By.XPATH, f"//tbody/tr[td[contains(normalize-space(), '{ctx['order_id']}')]]"))
    )
    assert "in progress" in row.text.lower()

    logout_admin(driver, wait)


def test_user_notification_and_tracking_update(clean_state, wait, base_url):
    driver = clean_state
    ctx = create_cod_order_as_new_user(driver, wait, base_url)

    login_admin(driver, wait, base_url)
    update_admin_order_status(driver, wait, base_url, ctx["order_id"], "in_progress")
    logout_admin(driver, wait)

    login_user(driver, wait, base_url, ctx["email"], ctx["password"])
    driver.get(f"{base_url}/notifications")
    wait.until(EC.url_contains("/notifications"))
    time.sleep(5)

    notification_items = []
    for _ in range(12):
        notification_items = driver.find_elements(By.CSS_SELECTOR, ".notifications-item")
        if notification_items:
            break
        time.sleep(1)
        driver.refresh()

    assert notification_items, "No notifications were shown after admin status update."
    all_text = " ".join(item.text for item in notification_items).lower()
    assert ("order" in all_text) or (ctx["order_id"].lower() in all_text)

    _open_tracking_page(driver, wait, base_url, ctx["order_id"])
    assert "in progress" in _current_tracking_status(wait)


def test_cancel_order_rule_validation(clean_state, wait, base_url):
    driver = clean_state
    ctx = create_cod_order_as_new_user(driver, wait, base_url)

    login_user(driver, wait, base_url, ctx["email"], ctx["password"])
    _open_tracking_page(driver, wait, base_url, ctx["order_id"])

    cancel_buttons = driver.find_elements(By.CSS_SELECTOR, ".order-cancel-btn")
    assert cancel_buttons, "Cancel button should be available while order is still pending."
    logout_user(driver, wait)

    login_admin(driver, wait, base_url)
    update_admin_order_status(driver, wait, base_url, ctx["order_id"], "in_progress")
    logout_admin(driver, wait)

    login_user(driver, wait, base_url, ctx["email"], ctx["password"])
    _open_tracking_page(driver, wait, base_url, ctx["order_id"])

    cancel_note = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".order-cancel-note")))
    assert "pending or ready" in cancel_note.text.lower()
