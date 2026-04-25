import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { CartProvider } from './context/CartContext';
import { OrderProvider } from './context/OrderContext';
import { ProductProvider } from './context/ProductContext';
import { ToastContainer } from 'react-toastify';
import 'react-toastify/dist/ReactToastify.css';

// Client Pages (lazy-loaded for smaller initial bundle)
const Home = lazy(() => import('./pages/client/Home'));
const Login = lazy(() => import('./pages/client/Login'));
const Register = lazy(() => import('./pages/client/Register'));
const Products = lazy(() => import('./pages/client/Products'));
const ProductDetail = lazy(() => import('./pages/client/ProductDetail'));
const Cart = lazy(() => import('./pages/client/Cart'));
const Checkout = lazy(() => import('./pages/client/Checkout'));
const BulkOrder = lazy(() => import('./pages/client/BulkOrder'));
const OrderSuccess = lazy(() => import('./pages/client/OrderSuccess'));
const Profile = lazy(() => import('./pages/client/Profile'));
const About = lazy(() => import('./pages/client/About'));
const Notifications = lazy(() => import('./pages/client/Notifications'));
const OrderTracking = lazy(() => import('./pages/client/OrderTracking'));
const BulkOrderTracking = lazy(() => import('./pages/client/BulkOrderTracking'));
const CustomOrderPayment = lazy(() => import('./pages/client/CustomOrderPayment'));

// Admin Pages (lazy-loaded)
const AdminLogin = lazy(() => import('./pages/admin/AdminLogin'));
const AdminDashboard = lazy(() => import('./pages/admin/AdminDashboard'));
const AdminProducts = lazy(() => import('./pages/admin/AdminProducts'));
const AdminCategories = lazy(() => import('./pages/admin/AdminCategories'));
const AdminOrders = lazy(() => import('./pages/admin/AdminOrders'));
const AdminBulkOrders = lazy(() => import('./pages/admin/AdminBulkOrders'));
const AdminCustomOrders = lazy(() => import('./pages/admin/AdminCustomOrders'));
const AdminInventory = lazy(() => import('./pages/admin/AdminInventory'));
const AdminReviews = lazy(() => import('./pages/admin/AdminReviews'));
const AdminNotifications = lazy(() => import('./pages/admin/AdminNotifications'));
const AdminUsers = lazy(() => import('./pages/admin/AdminUsers'));

// Protected Routes
const AdminProtectedRoute = lazy(() => import('./components/AdminProtectedRoute'));
const UserProtectedRoute = lazy(() => import('./components/UserProtectedRoute'));
import Navbar from './components/client/Navbar';

const RouteFallback = () => (
  <div style={{
    minHeight: '60vh',
    display: 'grid',
    placeItems: 'center',
    color: 'var(--text-light)',
  }}
  >
    Loading...
  </div>
);

function AppContent() {
  const location = useLocation();
  const isAdminRoute = location.pathname.startsWith('/admin');
  
  return (
    <div className="App">
      {!isAdminRoute && <Navbar />}
      
      <Suspense fallback={<RouteFallback />}>
        <Routes>
          {/* Public Routes */}
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/products" element={<ProductProvider><Products /></ProductProvider>} />
          <Route path="/product/:id" element={<ProductDetail />} />
          <Route path="/about" element={<About />} />

          {/* User Protected Routes */}
          <Route path="/cart" element={<UserProtectedRoute><Cart /></UserProtectedRoute>} />
          <Route path="/checkout" element={<UserProtectedRoute><Checkout /></UserProtectedRoute>} />
          <Route path="/bulk-order" element={<UserProtectedRoute><BulkOrder /></UserProtectedRoute>} />
          <Route path="/order-success" element={<UserProtectedRoute><OrderSuccess /></UserProtectedRoute>} />
          <Route path="/profile" element={<UserProtectedRoute><Profile /></UserProtectedRoute>} />
          <Route path="/notifications" element={<UserProtectedRoute><Notifications /></UserProtectedRoute>} />
          <Route path="/orders/:orderId/tracking" element={<UserProtectedRoute><OrderTracking /></UserProtectedRoute>} />
          <Route path="/bulk-orders/:bulkOrderId/tracking" element={<UserProtectedRoute><BulkOrderTracking /></UserProtectedRoute>} />
          <Route path="/custom-orders/:customOrderId/payment" element={<UserProtectedRoute><CustomOrderPayment /></UserProtectedRoute>} />

          {/* Admin Login Route */}
          <Route path="/admin/login" element={<AdminLogin />} />

          {/* Admin Routes - All protected */}
          <Route path="/admin/dashboard" element={<AdminProtectedRoute><AdminDashboard /></AdminProtectedRoute>} />
          <Route path="/admin/orders" element={<AdminProtectedRoute><AdminOrders /></AdminProtectedRoute>} />
          <Route path="/admin/bulk-orders" element={<AdminProtectedRoute><AdminBulkOrders /></AdminProtectedRoute>} />
          <Route path="/admin/custom-orders" element={<AdminProtectedRoute><AdminCustomOrders /></AdminProtectedRoute>} />
          <Route path="/admin/products" element={<AdminProtectedRoute><AdminProducts /></AdminProtectedRoute>} />
          <Route path="/admin/categories" element={<AdminProtectedRoute><AdminCategories /></AdminProtectedRoute>} />
          <Route path="/admin/inventory" element={<AdminProtectedRoute><AdminInventory /></AdminProtectedRoute>} />
          <Route path="/admin/reviews" element={<AdminProtectedRoute><AdminReviews /></AdminProtectedRoute>} />
          <Route path="/admin/notifications" element={<AdminProtectedRoute><AdminNotifications /></AdminProtectedRoute>} />
          <Route path="/admin/users" element={<AdminProtectedRoute><AdminUsers /></AdminProtectedRoute>} />
          
          {/* Redirect /admin to dashboard */}
          <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />

          {/* Redirect to home for unknown routes */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
      
      <ToastContainer position="top-right" autoClose={3000} />
    </div>
  );
}

function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <OrderProvider>
          <Router>
            <AppContent />
          </Router>
        </OrderProvider>
      </CartProvider>
    </AuthProvider>
  );
}

export default App;

