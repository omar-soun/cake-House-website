# Selenium E2E Tests (Python)

This folder contains end-to-end automation tests for the Cake House frontend using **Selenium + Pytest**.

## Folder structure

- `selenium_e2e/conftest.py` - driver setup, waits, clean session fixture, screenshot-on-failure hook
- `selenium_e2e/support.py` - shared Selenium helpers and reusable flow actions
- `selenium_e2e/tests/test_user_journey.py` - base smoke journey tests
- `selenium_e2e/tests/test_auth_regression.py` - user/admin auth regression tests
- `selenium_e2e/tests/test_catalog_checkout_regression.py` - search, cart, and COD checkout tests
- `selenium_e2e/tests/test_orders_regression.py` - order status, notifications, and cancel-rule tests
- `selenium_e2e/tests/test_bulk_custom_regression.py` - bulk threshold and custom-cake request tests
- `selenium_e2e/requirements.txt` - Python dependencies
- `selenium_e2e/pytest.ini` - Pytest config
- `selenium_e2e/artifacts/` - failure screenshots

## What these tests cover

1. User register -> login -> logout
2. Admin login -> logout
3. Product search/filter
4. Add to cart
5. Checkout with COD
6. Admin order status update
7. User notification + tracking update
8. Bulk-order threshold validation
9. Cancel-order rule validation
10. Custom cake request submission

## Prerequisites

- Frontend app running (default assumed URL: `http://localhost:5173`)
- Backend/API running and reachable by the frontend
- Chrome browser installed

## Install

```bash
cd selenium_e2e
pip install -r requirements.txt
```

## Run tests

```bash
cd selenium_e2e
pytest
```

Run only regression pack:

```bash
pytest -m regression
```

Run specific suite examples:

```bash
pytest -m auth
pytest -m checkout
pytest -m orders
pytest -m bulk
pytest -m custom
```

## Optional environment variables

- `E2E_BASE_URL` (default: `http://localhost:5173`)
- `E2E_HEADLESS` (default: `true`)
- `E2E_WAIT_TIMEOUT` (default: `20`)
- `E2E_PAGELOAD_TIMEOUT` (default: `45`)
- `CHROMEDRIVER_PATH` (optional manual chromedriver path)
- `E2E_USER_PASSWORD` (default registration password for generated test users: `TestPass123!`)
- `E2E_ADMIN_EMAIL` (default: `admin@example.com`)
- `E2E_ADMIN_PASSWORD` (default: `admin123`)

Notes:
- Admin tests are skipped if admin login fails (seed admin users first via backend `npm run seed`).
- Custom-cake test requires chat API endpoints to be running; if chat service is unavailable, that test is skipped.

Example:

```bash
set E2E_BASE_URL=http://localhost:5173
set E2E_HEADLESS=false
pytest
```

If a test fails, a screenshot is saved in `selenium_e2e/artifacts/`.
