# Cake House API Testing Guide (Postman)

This guide is for your current backend setup.

## 1. Backend credentials and base URL

Use these first:

1. Base URL: `http://localhost:5001/api`
2. Admin (seeded): `admin@example.com` / `admin123`
3. Admin (seeded): `manager@example.com` / `manager123`
4. User account: create via `POST /auth/register` (recommended in this guide)
5. Internal notification key (only for `/notifications/internal`):
   Read from `NOTIFICATION_INTERNAL_KEY` or `CHATBOT_NOTIFICATION_KEY` in `backend/.env`

## 2. Start backend before Postman

Run:

```bash
cd backend
npm install
npm run seed
npm run dev
```

## 3. Create Postman environment

Create environment `CakeHouse Local` with variables:

1. `base_url` = `http://localhost:5001/api`
2. `user_email` = (empty)
3. `user_password` = `User@12345`
4. `user_token` = (empty)
5. `admin_email` = `admin@example.com`
6. `admin_password` = `admin123`
7. `admin_token` = (empty)
8. `product_id` = (empty)
9. `category_id` = (empty)
10. `cart_item_id` = (empty)
11. `order_id` = (empty)
12. `bulk_order_id` = (empty)
13. `custom_order_id` = (empty)
14. `notification_id` = (empty)
15. `internal_notification_key` = (set from `.env` only when testing internal notification endpoint)

## 4. Create collection folders

Create Postman collection `Cake House API` with folders:

1. `00 - Health`
2. `01 - Auth`
3. `02 - Categories & Products`
4. `03 - Cart`
5. `04 - Orders`
6. `05 - Notifications`
7. `06 - Bulk Orders`
8. `07 - Custom Orders`
9. `08 - Admin Ops`

## 5. Request-by-request setup

### 00 - Health

Request:

1. `GET {{base_url}}/health`

Expected:

1. `200 OK`
2. JSON contains `"status": "ok"`

### 01 - Auth

Request A: Register user

1. `POST {{base_url}}/auth/register`
2. Body (raw JSON):

```json
{
  "name": "Postman User",
  "email": "postman+{{$timestamp}}@example.com",
  "password": "User@12345",
  "phone": "0771234567",
  "address": "No 25, Flower Road"
}
```

Tests tab script:

```javascript
const res = pm.response.json();
pm.environment.set("user_email", res?.user?.email || "");
pm.environment.set("user_password", "User@12345");
pm.environment.set("user_token", res?.token || "");
```

Request B: User login

1. `POST {{base_url}}/auth/login`
2. Body:

```json
{
  "email": "{{user_email}}",
  "password": "{{user_password}}"
}
```

Tests tab script:

```javascript
const res = pm.response.json();
pm.environment.set("user_token", res?.data?.token || "");
```

Request C: Admin login

1. `POST {{base_url}}/auth/admin/login`
2. Body:

```json
{
  "email": "{{admin_email}}",
  "password": "{{admin_password}}"
}
```

Tests tab script:

```javascript
const res = pm.response.json();
pm.environment.set("admin_token", res?.data?.token || "");
```

### 02 - Categories & Products

Request A: Get categories (public)

1. `GET {{base_url}}/categories`

Request B: Get products (public)

1. `GET {{base_url}}/products`

Tests tab script:

```javascript
const res = pm.response.json();
const list = Array.isArray(res) ? res : (res.products || []);
if (list.length > 0) {
  pm.environment.set("product_id", list[0]._id || list[0].id || "");
}
```

Request C: Create category (admin token)

1. `POST {{base_url}}/categories`
2. Header: `Authorization: Bearer {{admin_token}}`
3. Body:

```json
{
  "name": "Postman Category {{$timestamp}}",
  "description": "Created from Postman API test"
}
```

Request D: Create product (admin token)

1. `POST {{base_url}}/products`
2. Header: `Authorization: Bearer {{admin_token}}`
3. Body:

```json
{
  "productName": "Postman Test Cake {{$timestamp}}",
  "categoryId": "{{category_id}}",
  "price": 1999,
  "description": "API test cake",
  "stockQuantity": 25,
  "featured": true
}
```

Note:

1. Save `category_id` from created category response before this step.

### 03 - Cart

Use `Authorization: Bearer {{user_token}}` for all cart requests.

Request A: Add item

1. `POST {{base_url}}/cart/items`
2. Body:

```json
{
  "productId": "{{product_id}}",
  "quantity": 2
}
```

Tests tab script:

```javascript
const res = pm.response.json();
const first = (res.items || [])[0];
pm.environment.set("cart_item_id", first?._id || "");
```

Request B: Get cart

1. `GET {{base_url}}/cart`

Request C: Update quantity

1. `PUT {{base_url}}/cart/items/{{cart_item_id}}`
2. Body:

```json
{
  "quantity": 3
}
```

### 04 - Orders

Use `Authorization: Bearer {{user_token}}` unless noted.

Request A: Create order from cart

1. `POST {{base_url}}/orders`
2. Body:

```json
{
  "paymentMethod": "cash_on_delivery",
  "deliveryType": "delivery",
  "address": {
    "label": "Home",
    "street": "No 25, Flower Road",
    "city": "Colombo",
    "state": "",
    "zipCode": "10100",
    "country": "Sri Lanka"
  },
  "deliveryDate": "2026-03-30",
  "deliverySlot": "12:00",
  "notes": "Handle with care"
}
```

Tests tab script:

```javascript
const res = pm.response.json();
const orderId = res?.order?.orderId || res?.order?.id || "";
pm.environment.set("order_id", orderId);
```

Request B: Get my orders

1. `GET {{base_url}}/orders`

Request C: Track order

1. `GET {{base_url}}/orders/{{order_id}}/tracking`

Request D: Cancel order (user)

1. `PATCH {{base_url}}/orders/{{order_id}}/cancel`
2. Body:

```json
{
  "reason": "Changed my plan"
}
```

### 05 - Notifications

Use `Authorization: Bearer {{user_token}}`.

Request A: List notifications

1. `GET {{base_url}}/notifications`

Tests tab script:

```javascript
const res = pm.response.json();
const first = (res.notifications || [])[0];
pm.environment.set("notification_id", first?._id || "");
```

Request B: Mark single read

1. `PATCH {{base_url}}/notifications/{{notification_id}}/read`

Request C: Mark all read

1. `PATCH {{base_url}}/notifications/read-all`

Request D: Internal notification (system-to-system)

1. `POST {{base_url}}/notifications/internal`
2. Headers:
   `x-internal-notification-key: {{internal_notification_key}}`
3. Body:

```json
{
  "title": "API Test Notification",
  "message": "Sent from Postman internal endpoint",
  "type": "system",
  "target": "admins"
}
```

### 06 - Bulk Orders

Use `Authorization: Bearer {{user_token}}` unless noted.

Request A: Create bulk order

1. `POST {{base_url}}/bulk-orders`
2. Body:

```json
{
  "items": [
    {
      "productId": "{{product_id}}",
      "name": "Bulk Cake",
      "quantity": 12,
      "price": 1999
    }
  ],
  "customer": {
    "name": "Postman User",
    "email": "{{user_email}}",
    "phone": "0771234567"
  },
  "preferredDate": "2026-04-02",
  "preferredTime": "10:00",
  "subtotal": 23988,
  "tax": 0,
  "shipping": 0,
  "total": 23988,
  "additionalNotes": "Bulk order from Postman"
}
```

Tests tab script:

```javascript
const res = pm.response.json();
const id = res?.order?.bulkOrderId || res?.order?.id || "";
pm.environment.set("bulk_order_id", id);
```

Request B: Track bulk order

1. `GET {{base_url}}/bulk-orders/{{bulk_order_id}}/tracking`

Request C: Admin approve bulk order

1. `PATCH {{base_url}}/bulk-orders/{{bulk_order_id}}/approve`
2. Header: `Authorization: Bearer {{admin_token}}`

Request D: User set payment method after approval

1. `PATCH {{base_url}}/bulk-orders/{{bulk_order_id}}/payment-method`
2. Header: `Authorization: Bearer {{user_token}}`
3. Body:

```json
{
  "paymentMethod": "cash_on_delivery"
}
```

### 07 - Custom Orders

Important:

1. Custom orders are usually created by chatbot service flow.
2. You can test read/update endpoints if custom orders already exist.

User requests (`Authorization: Bearer {{user_token}}`):

1. `GET {{base_url}}/custom-orders`
2. `GET {{base_url}}/custom-orders/{{custom_order_id}}`
3. `PATCH {{base_url}}/custom-orders/{{custom_order_id}}/accept`
4. `PATCH {{base_url}}/custom-orders/{{custom_order_id}}/reject`
5. `POST {{base_url}}/custom-orders/{{custom_order_id}}/payment/confirm`

Admin requests (`Authorization: Bearer {{admin_token}}`):

1. `GET {{base_url}}/custom-orders/admin`
2. `GET {{base_url}}/custom-orders/admin/{{custom_order_id}}`
3. `PATCH {{base_url}}/custom-orders/admin/{{custom_order_id}}/review`
4. `PATCH {{base_url}}/custom-orders/admin/{{custom_order_id}}/approve`
5. `PATCH {{base_url}}/custom-orders/admin/{{custom_order_id}}/reject`
6. `PATCH {{base_url}}/custom-orders/admin/{{custom_order_id}}/status`

### 08 - Admin Ops

Use `Authorization: Bearer {{admin_token}}`.

Request A: Get all orders (admin)

1. `GET {{base_url}}/orders`

Request B: Update order status

1. `PATCH {{base_url}}/orders/{{order_id}}/status`
2. Body:

```json
{
  "status": "in_progress"
}
```

Request C: Mark orders viewed

1. `PATCH {{base_url}}/orders/mark-viewed`

Request D: Analytics dashboard

1. `GET {{base_url}}/analytics/dashboard`

## 6. Token/header rules

Use these exactly:

1. User protected endpoints: `Authorization: Bearer {{user_token}}`
2. Admin protected endpoints: `Authorization: Bearer {{admin_token}}`
3. Do not mix tokens between user/admin routes.

## 7. Common failure fixes

1. `401 Invalid or expired token`: login again and refresh token env var.
2. `403 Access denied`: you used user token on admin route.
3. `400 Bulk orders require quantity 12 or more`: set quantity to `12+`.
4. `400 Address street and city are required`: send full `address` object in order creation.
5. `409 stock issue`: reduce quantity or use in-stock product.

## 8. Suggested run order in Postman Runner

Run this sequence:

1. Health
2. Register user
3. User login
4. Admin login
5. Get products
6. Add to cart
7. Create order
8. Admin update order status
9. User notifications
10. Bulk order flow
