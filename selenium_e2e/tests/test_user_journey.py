from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from support import login_user, logout_user, open_user_menu, register_user


def test_home_page_smoke_and_navigation(clean_state, wait, base_url):
    driver = clean_state
    driver.get(f"{base_url}/")

    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".hero-title")))
    shop_now = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "a.hero-btn-primary")))
    shop_now.click()

    wait.until(EC.url_contains("/products"))
    title = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".products-header h1")))
    assert "Our Delicious Cakes" in title.text


def test_protected_route_redirects_to_login(clean_state, wait, base_url):
    driver = clean_state
    driver.get(f"{base_url}/cart")

    wait.until(EC.url_contains("/login"))
    assert "/login" in driver.current_url


def test_register_logout_and_login_flow(clean_state, wait, base_url):
    driver = clean_state
    creds = register_user(driver, wait, base_url)
    open_user_menu(driver, wait)
    logout_user(driver, wait)
    login_user(driver, wait, base_url, creds["email"], creds["password"])
    open_user_menu(driver, wait)
    profile_link = wait.until(EC.visibility_of_element_located((By.LINK_TEXT, "My Profile")))
    assert profile_link.is_displayed()
