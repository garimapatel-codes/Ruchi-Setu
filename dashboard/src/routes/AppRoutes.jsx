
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
import RequireLogin from "../components/RequireLogin";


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
                    <Route path="/seller" element={<RequireLogin><SellerDashboard /></RequireLogin>} />
                    <Route path="/seller/profile" element={<RequireLogin><SellerProfilePage /></RequireLogin>} />
                    <Route path="/seller/products" element={<RequireLogin><ProductsPage /></RequireLogin>} />
                    <Route path="/seller/stock" element={<RequireLogin><StockPage /></RequireLogin>} />
                    <Route path="/seller/orders" element={<RequireLogin><OrdersPage /></RequireLogin>} />
                    <Route path="/batch/:batchNo" element={<RequireLogin><BatchLookupPage /></RequireLogin>} />
                    <Route path="/seller/labels" element={<RequireLogin><LabelGenerationPage /></RequireLogin>} />
                    <Route path="/seller/assistant" element={<RequireLogin><AssistantPage /></RequireLogin>} />
                    <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                    <Route path="/reset-password" element={<ResetPasswordPage />} />
                    <Route path="*" element={<NotFoundPage />} />
                </Routes>
            </div>
        </div>
    );
}

export default AppRoutes;
