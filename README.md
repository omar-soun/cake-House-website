# Cake House — Online Bakery Platform

A full-stack e-commerce web application for an artisan cake shop. Customers can browse products, place regular or bulk orders, request custom cakes via an AI chatbot, pay with Stripe, and track their orders in real time. An admin panel provides complete store management.

---

## Architecture Overview

```
cake-House-website/
├── src/                   # React 19 frontend (Vite)
├── backend/               # Node.js + Express REST API (MongoDB)
├── chat-api-fastapi/      # Python FastAPI — AI chatbot & custom-order service
└── selenium_e2e/          # Python Selenium end-to-end tests
```

| Service        | Tech                          | Default Port |
|----------------|-------------------------------|--------------|
| Frontend       | React 19, Vite                | 5173         |
| Backend API    | Node.js, Express, MongoDB     | 5001         |
| Chat API       | Python, FastAPI, Gemini AI    | 8001         |

---

## Features

### Customer-Facing
- Product catalog with search, filter, and category browsing
- Product detail pages with reviews
- Shopping cart and Stripe-powered checkout
- Bulk order submission with threshold validation
- Custom cake requests via AI chatbot (with image upload)
- Order tracking with live status updates
- Real-time in-app notifications (WebSocket)
- User profile and order history
- Loyalty program

### Admin Panel (`/admin`)
- Dashboard with sales analytics
- Product & category management (CRUD + image upload)
- Order management with status updates
- Bulk order confirmation/cancellation (triggers email + SMS)
- Custom order review and payment confirmation
- Inventory management
- Customer & user management
- Review moderation
- Notification center

---

## Prerequisites

- **Node.js** v18+
- **Python** 3.10+
- **MongoDB** (local or Atlas connection string)
- **Chrome** browser (for E2E tests)

---

## Getting Started

### 1. Get the project

**Option A — Clone with Git (recommended)**

```bash
git clone https://github.com/omar-soun/cake-House-website.git
cd cake-House-website
```

**Option B — Download as ZIP**

1. Go to [https://github.com/omar-soun/cake-House-website](https://github.com/omar-soun/cake-House-website)
2. Click the green **Code** button
3. Select **Download ZIP**
4. Extract the ZIP and open the folder

### 2. Backend — Express API

```bash
cd backend
npm install
```

Create a `.env` file inside `backend/`:

```env
# Required
MONGODB_URI=mongodb://localhost:27017/cake-house
JWT_SECRET=your_jwt_secret_here
PORT=5001

# Optional — Stripe (for payment processing)
STRIPE_SECRET_KEY=sk_test_...

# Optional — Email notifications (Gmail App Password or SMTP)
SMTP_HOST=smtp.gmail.com
SMTP_USER=your@gmail.com
SMTP_PASS=your_app_password

# Optional — SMS notifications (Twilio)
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=your_auth_token
TWILIO_PHONE_NUMBER=+1xxxxxxxxxx

# Optional — CORS (defaults to *)
CORS_ORIGIN=http://localhost:5173
```

Seed the database with admin accounts and sample products:

```bash
npm run seed
```

This creates:
- **Admin:** `admin@example.com` / `admin123`
- **Manager:** `manager@example.com` / `manager123`

Start the backend:

```bash
npm run dev
```

API is available at `http://localhost:5001/api`

---

### 3. Chat API — FastAPI (optional, for AI chatbot)

```bash
cd chat-api-fastapi
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file inside `chat-api-fastapi/` (copy from `.env.example`):

```env
GEMINI_API_KEY=your_gemini_api_key   # optional — fallback text used if missing
MONGODB_URI=mongodb://localhost:27017/cake-house
```

Start the chat API:

```bash
uvicorn app.main:app --reload --port 8001
```

Chat API is available at `http://localhost:8001/chat-api/v1`

> If `GEMINI_API_KEY` is missing, the chatbot still works with safe fallback responses.

---

### 4. Frontend — React + Vite

```bash
# from the project root
npm install
```

Create a `.env` file in the project root (optional — defaults shown):

```env
VITE_API_URL=http://localhost:5001/api
VITE_CHAT_API_URL=http://localhost:8001/chat-api/v1
VITE_STRIPE_PUBLISHABLE_KEY=pk_test_...
```

Start the frontend dev server:

```bash
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Running All Services

Open three terminals and run:

```bash
# Terminal 1 — Backend
cd backend && npm run dev

# Terminal 2 — Chat API (optional)
cd chat-api-fastapi && uvicorn app.main:app --reload --port 8001

# Terminal 3 — Frontend
npm run dev
```

---

## Admin Panel

Navigate to `http://localhost:5173/admin/login` and sign in with the seeded admin credentials:

| Email                  | Password     | Role    |
|------------------------|--------------|---------|
| admin@example.com      | admin123     | Admin   |
| manager@example.com    | manager123   | Manager |

---

## API Reference

Base URL: `http://localhost:5001/api`

| Route                              | Description                          |
|------------------------------------|--------------------------------------|
| `POST /auth/register`              | Register a new customer              |
| `POST /auth/login`                 | Login (customer or admin)            |
| `GET /products`                    | List all products                    |
| `POST /products`                   | Create product (admin)               |
| `PUT /products/:id`                | Update product (admin)               |
| `DELETE /products/:id`             | Delete product (admin)               |
| `GET /categories`                  | List categories                      |
| `GET /orders`                      | List orders (admin)                  |
| `POST /orders`                     | Place an order (checkout)            |
| `GET /bulk-orders`                 | List bulk orders                     |
| `POST /bulk-orders`                | Submit a bulk order                  |
| `PATCH /bulk-orders/:id/confirm`   | Confirm bulk order (admin)           |
| `PATCH /bulk-orders/:id/cancel`    | Cancel bulk order (admin)            |
| `GET /custom-orders`               | List custom orders                   |
| `POST /custom-orders`              | Submit a custom order                |
| `GET /inventory`                   | View inventory (admin)               |
| `GET /analytics`                   | Sales analytics (admin)              |
| `GET /cart`                        | Get cart                             |
| `GET /reviews`                     | List reviews                         |
| `GET /notifications/:email`        | Get user notifications               |
| `PATCH /notifications/:id/read`    | Mark notification as read            |
| `GET /users`                       | List customers (admin)               |
| `GET /health`                      | Health check                         |

---

## End-to-End Tests (Selenium)

Requires Chrome, the frontend, and the backend to be running.

```bash
cd selenium_e2e
pip install -r requirements.txt
pytest
```

Run specific test suites:

```bash
pytest -m auth        # Authentication flows
pytest -m checkout    # Cart and checkout
pytest -m orders      # Order status and tracking
pytest -m bulk        # Bulk order threshold tests
pytest -m custom      # Custom cake request tests
pytest -m regression  # Full regression pack
```

Environment variables (optional):

| Variable             | Default                    | Description                  |
|----------------------|----------------------------|------------------------------|
| `E2E_BASE_URL`       | `http://localhost:5173`    | Frontend URL                 |
| `E2E_HEADLESS`       | `true`                     | Run Chrome headless          |
| `E2E_WAIT_TIMEOUT`   | `20`                       | Element wait timeout (sec)   |
| `E2E_ADMIN_EMAIL`    | `admin@example.com`        | Admin login email            |
| `E2E_ADMIN_PASSWORD` | `admin123`                 | Admin login password         |

Screenshots of failed tests are saved to `selenium_e2e/artifacts/`.

---

## Build for Production

```bash
# Frontend — outputs to dist/
npm run build

# Preview the production build locally
npm run preview
```

---

## Project Structure

```
src/
├── api/            # Axios API client
├── assets/         # Static images and icons
├── components/
│   ├── admin/      # Admin UI components (sidebar, data table, stat cards)
│   └── client/     # Customer UI components (navbar, chatbot, product card)
├── context/        # React contexts (Auth, Cart, Order, Product)
├── pages/
│   ├── admin/      # Admin pages (dashboard, orders, products, etc.)
│   └── client/     # Customer pages (home, products, cart, checkout, etc.)
└── utils/          # Shared utilities

backend/
├── config/         # MongoDB connection
├── middleware/     # Auth, error handler
├── models/         # Mongoose models (User, Product, Order, etc.)
├── routes/         # Express route handlers
├── scripts/        # Database seeding scripts
├── services/       # Notification, real-time WebSocket services
├── utils/          # Shared backend utilities
└── validators/     # express-validator schemas

chat-api-fastapi/
└── app/            # FastAPI app (chatbot, custom orders, WebSocket)
```

---

## Tech Stack

**Frontend:** React 19, Vite, React Router v7, MUI v7, Framer Motion, Axios, Stripe.js, react-hot-toast

**Backend:** Node.js, Express 4, MongoDB, Mongoose 8, JWT (jsonwebtoken), bcryptjs, Helmet, express-rate-limit, Multer, Nodemailer, Twilio, WebSocket (ws)

**Chat API:** Python, FastAPI, Google Gemini AI, WebSocket

**Testing:** Python, Selenium 4, Pytest, webdriver-manager
