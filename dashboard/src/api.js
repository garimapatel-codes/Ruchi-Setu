// One place for every call to the Ruchi-Setu backend.
// The backend address can be changed in dashboard/.env with VITE_API_URL.

export const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export function getToken() {
  return localStorage.getItem("access_token");
}

export function logout() {
  localStorage.removeItem("access_token");
  window.location.href = "/login";
}

// fetch() with the login token. Returns the JSON body, or throws an Error
// whose message is safe to show to the seller.
export async function api(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
    });
  } catch {
    throw new Error("Could not connect to the backend. Make sure it is running.");
  }

  if (response.status === 401) {
    logout();
    throw new Error("Please log in again.");
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const error = new Error(
      typeof detail === "string"
        ? detail
        : typeof data?.message === "string"
          ? data.message
          : "Something went wrong. Please try again."
    );
    error.status = response.status;
    throw error;
  }
  return data;
}

// Download a label PDF (needs the login token, so a plain link won't work).
export async function downloadLabel(labelId, fileName) {
  const response = await fetch(`${API_URL}/api/labels/${labelId}/pdf`, {
    headers: { Authorization: `Bearer ${getToken()}` },
  });
  if (!response.ok) throw new Error("Could not download the label.");
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName || `label-${labelId}.pdf`;
  link.click();
  URL.revokeObjectURL(url);
}

// The bot replies to actions (confirm, approve...) with WhatsApp-style
// messages. Join their text so the page can show it.
export function replyText(messages) {
  return (messages || [])
    .map((m) => m.text || m.caption)
    .filter(Boolean)
    .join("\n\n");
}

// ---------- small helpers ----------

export const rupees = (paise) => (paise == null ? null : paise / 100);

export function formatDate(iso) {
  if (!iso) return "";
  const [y, m, d] = iso.slice(0, 10).split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

// Backend order status -> words on the website.
// Backend order status -> the words a seller sees on every page.
export const ORDER_STATUS = {
  awaiting_buyer_phone: "Needs buyer phone",
  awaiting_confirm: "Waiting for confirm",
  short: "Stock short",
  label_pending: "Labels ready",
  approved: "Approved",
  delivered: "Delivered",
  cancelled: "Cancelled",
};
