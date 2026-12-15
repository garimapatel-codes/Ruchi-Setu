
import { Routes, Route } from "react-router-dom";

import HomePage from "../pages/HomePage";
import RegisterPage from "../pages/RegisterPage";
import LoginPage from "../pages/LoginPage";
import SellerDashboard from "../pages/SellerDashboard";
import SellerProfilePage from "../pages/SellerProfilePage";
import ProductsPage from "../pages/ProductsPage";
import StockPage from "../pages/StockPage";
import OrdersPage from "../pages/OrdersPage";
import BatchLookupPage from "../pages/BatchLookupPage";
import LabelGenerationPage from "../pages/LabelGenerationPage";
import ForgotPasswordPage from "../pages/ForgotPasswordPage";
import ResetPasswordPage from "../pages/ResetPasswordPage";
import AssistantPage from "../pages/AssistantPage";


function NotFoundPage() {
    return <h1 className="p-8 text-2xl">404 - Page Not Found</h1>;
}

function AppRoutes() {
    return (
        <div className="relative min-h-screen isolate">


            <div className="relative z-10">
                <Routes>
                    <Route path="/" element={<HomePage />} />
                    <Route path="/register" element={<RegisterPage />} />
                    <Route path="/login" element={<LoginPage />} />
                    <Route path="/seller" element={<SellerDashboard />} />
                    <Route path="/seller/profile" element={<SellerProfilePage />} />
                    <Route path="/seller/products" element={<ProductsPage />} />
                    <Route path="/seller/stock" element={<StockPage />} />
                    <Route path="/seller/orders" element={<OrdersPage />} />
                    <Route path="*" element={<NotFoundPage />} />
                    <Route path="/batch/:batchNo" element={<BatchLookupPage />} />
                    <Route path="/seller/labels" element={<LabelGenerationPage />}/>
                    <Route path="/seller/assistant" element={<AssistantPage />} />
                    <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                    <Route path="/reset-password" element={<ResetPasswordPage />} />
                </Routes>
            </div>
        </div>
    );
}

export default AppRoutes;
