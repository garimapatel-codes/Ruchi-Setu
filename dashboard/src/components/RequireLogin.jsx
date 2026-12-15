import { Navigate, useLocation } from "react-router-dom";
import { getToken } from "../api";

// True when the saved login token exists and has not expired yet.
// The token's middle part holds its expiry time ("exp", in seconds).
function hasValidToken() {
  const token = getToken();
  if (!token) return false;
  try {
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    return typeof payload.exp !== "number" || payload.exp * 1000 > Date.now();
  } catch {
    return false;
  }
}

// Wrap a seller page: without a valid login, go to the login page instead,
// and come back to this page after logging in.
export default function RequireLogin({ children }) {
  const location = useLocation();
  if (!hasValidToken()) {
    localStorage.removeItem("access_token");
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return children;
}
