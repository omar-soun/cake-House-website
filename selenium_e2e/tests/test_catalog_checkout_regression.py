import pytest
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from support import (
    _save_skip_screenshot,
    add_first_product_to_cart,
    create_cod_order_as_new_user,
    register_user,
)

pytestmark = [pytest.mark.regression]


@pytest.mark.catalog
def test_product_search_filter(clean_state, wait, base_url):
    driver = clean_state
    driver.get(f"{base_url}/products")
    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".products-header h1")))

    wait.until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, ".product-card")) > 0
        or len(d.find_elements(By.CSS_SELECTOR, ".no-results")) > 0
    )
    if driver.find_elements(By.CSS_SELECTOR, ".no-results"):
        time.sleep(3)
        if not driver.find_elements(By.CSS_SELECTOR, ".product-card"):
            screenshot = _save_skip_screenshot(driver, "skip_no_products_search_filter")
            pytest.skip(f"No products available in catalog for search/filter flow. Screenshot: {screenshot}")

    first_title = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".product-title"))).text.strip()
    if not first_title:
        raise AssertionError("Could not read a product title for search validation.")

    query = first_title.split()[0]
    search_box = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".search-input")))
    search_box.clear()
    search_box.send_keys(query)
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".product-card")) > 0)

    category_items = driver.find_elements(By.CSS_SELECTOR, ".category-item")
    if len(category_items) > 1:
        target_text = category_items[1].text.strip()
        category_items[1].click()
        wait.until(
            lambda d: any(
                ("active" in el.get_attribute("class"))
                and (target_text.lower() in el.text.lower())
                for el in d.find_elements(By.CSS_SELECTOR, ".category-item")
            )
        )

    result_info = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".products-result-info"))).text.lower()
    assert "product" in result_info


@pytest.mark.catalog
def test_add_to_cart(clean_state, wait, base_url):
    driver = clean_state
    register_user(driver, wait, base_url)
    add_first_product_to_cart(driver, wait, base_url)

    driver.get(f"{base_url}/cart")
    wait.until(EC.url_contains("/cart"))
    cart_items = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".cart-item")))
    assert len(cart_items) >= 1


@pytest.mark.checkout
def test_checkout_with_cod(clean_state, wait, base_url):
    driver = clean_state
    ctx = create_cod_order_as_new_user(driver, wait, base_url)

    assert ctx["order_id"]
    status_badge = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".success-status-badge")))
    assert "payment confirmed" in status_badge.text.strip().lower()
