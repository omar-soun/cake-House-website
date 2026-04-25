import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from support import login_admin, login_user, logout_admin, logout_user, open_user_menu, register_user

pytestmark = [pytest.mark.regression, pytest.mark.auth]


def test_user_register_login_logout(clean_state, wait, base_url):
    driver = clean_state
    creds = register_user(driver, wait, base_url)

    logout_user(driver, wait)
    login_user(driver, wait, base_url, creds["email"], creds["password"])

    open_user_menu(driver, wait)
    profile_link = wait.until(EC.visibility_of_element_located((By.LINK_TEXT, "My Profile")))
    assert profile_link.is_displayed()


def test_admin_login_logout(clean_state, wait, base_url):
    driver = clean_state
    login_admin(driver, wait, base_url)

    wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".admin-page-title, .admin-sidebar")))
    logout_admin(driver, wait)
    assert "/admin/login" in driver.current_url
