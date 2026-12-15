import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import SellerLayout from "../components/SellerLayout";

import { API_URL as API_BASE, ORDER_STATUS } from "../api";

function formatRupees(paise) {
  if (paise === null || paise === undefined) return "—";
  const amount = paise / 100;
  return Number.isInteger(amount) ? `₹${amount}` : `₹${amount.toFixed(2)}`;
}

function formatError(data, fallback) {
  if (!data) return fallback;
  const detail = data.detail ?? data;
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object") {
    const parts = [];
    if (detail.message) parts.push(detail.message);
    if (Array.isArray(detail.missing) && detail.missing.length) {
      parts.push(detail.missing.join(" "));
    }
    if (detail.guidance) parts.push(detail.guidance);
    if (parts.length) return parts.join("\n");
  }
  return fallback;
}

export default function LabelGenerationPage() {
  const [orders, setOrders] = useState([]);
  const [selectedOrderId, setSelectedOrderId] = useState("");
  const [fssaiStatus, setFssaiStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [previewUrl, setPreviewUrl] = useState("");
  const [previewBatch, setPreviewBatch] = useState("");
  const [banner, setBanner] = useState({ type: "", text: "" });

  const token = localStorage.getItem("access_token");

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const loadWorkspace = useCallback(async () => {
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const [ordersRes, fssaiRes] = await Promise.all([
        fetch(`${API_BASE}/api/orders`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`${API_BASE}/api/seller/fssai`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      if (!ordersRes.ok) {
        if (ordersRes.status === 401) {
          localStorage.removeItem("access_token");
          throw new Error("Session expired. Please log in again.");
        }
        const err = await ordersRes.json().catch(() => null);
        throw new Error(formatError(err, "Unable to load orders."));
      }

      const ordersData = await ordersRes.json();
      // Only orders that have stock set aside can have labels.
      // Orders waiting for approval come first.
      const rank = { label_pending: 0, approved: 1, delivered: 2 };
      const list = (Array.isArray(ordersData) ? ordersData : [])
        .filter((o) => o.status in rank)
        .sort((a, b) => rank[a.status] - rank[b.status] || b.id - a.id);
      setOrders(list);
      setSelectedOrderId((prev) => {
        if (prev && list.some((o) => String(o.id) === String(prev))) return prev;
        return list.length ? String(list[0].id) : "";
      });

      if (fssaiRes.ok) {
        setFssaiStatus(await fssaiRes.json());
      }
    } catch (err) {
      setBanner({ type: "error", text: err.message || "Could not load label workspace." });
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    const id = setTimeout(() => {
      loadWorkspace();
    }, 0);
    return () => clearTimeout(id);
  }, [loadWorkspace]);

  const selectedOrder = orders.find((o) => String(o.id) === String(selectedOrderId)) || null;
  const fssaiOk = Boolean(fssaiStatus?.ok_to_label);

  async function fetchPdfBlob(labelId) {
    const res = await fetch(`${API_BASE}/api/labels/${labelId}/pdf`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) {
      const err = await res.json().catch(() => null);
      throw new Error(formatError(err, "Unable to fetch label PDF."));
    }
    return res.blob();
  }

  async function handlePreview(label) {
    setBanner({ type: "", text: "" });
    try {
      const blob = await fetchPdfBlob(label.id);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(URL.createObjectURL(blob));
      setPreviewBatch(label.batch_no || `Label #${label.id}`);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  }

  async function handleDownload(label) {
    setBanner({ type: "", text: "" });
    try {
      const blob = await fetchPdfBlob(label.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `label-${label.batch_no || label.id}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    }
  }

  async function handleGenerateLabels() {
    if (!selectedOrder || !token) return;
    setWorking(true);
    setBanner({ type: "", text: "" });
    try {
      const res = await fetch(`${API_BASE}/api/orders/${selectedOrder.id}/labels`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        throw new Error(formatError(data, "Label generation failed."));
      }
      setBanner({
        type: "success",
        text: `Generated ${data.labels?.length || 0} label(s) for Order #${selectedOrder.id}.`,
      });
      await loadWorkspace();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setWorking(false);
    }
  }

  async function handleOrderAction(endpoint, successFallback) {
    if (!selectedOrder || !token) return;
    setWorking(true);
    setBanner({ type: "", text: "" });
    try {
      const res = await fetch(`${API_BASE}/api/orders/${selectedOrder.id}/${endpoint}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        throw new Error(formatError(data, "Action failed."));
      }
      const reply = Array.isArray(data)
        ? data.map((m) => m.text).filter(Boolean).join(" ")
        : successFallback;
      setBanner({ type: "success", text: reply || successFallback });
      await loadWorkspace();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setWorking(false);
    }
  }

  if (!token) {
    return (
      <SellerLayout>
        <div className="mx-auto max-w-2xl rounded-xl border border-[#EAE4D8] bg-white p-8 text-center">
          <h1 className="text-2xl font-bold text-[#173D30]">Login Required</h1>
          <p className="mt-2 text-gray-600">Please log in to generate and download FSSAI labels.</p>
          <Link
            to="/login"
            className="mt-5 inline-block rounded-lg bg-[#245C43] px-5 py-2.5 font-semibold text-white"
          >
            Go to Login
          </Link>
        </div>
      </SellerLayout>
    );
  }

  return (
    <SellerLayout>
      <div className="mx-auto max-w-7xl space-y-6">
        <div>
          <p className="text-sm font-medium text-[#D96B32]">SELLER WORKSPACE</p>
          <h1 className="mt-1 text-3xl font-bold text-[#173D30]">Label Generation &amp; Approval</h1>
          <p className="mt-1 text-gray-600">
            Generate FSSAI-compliant PDF labels from real order batch allocations, preview, approve, or request redo.
          </p>
        </div>

        {/* FSSAI Gate Banner */}
        {fssaiStatus && (
          <div
            className={`rounded-xl border p-4 text-sm ${
              fssaiOk
                ? "border-green-200 bg-green-50 text-green-900"
                : "border-red-200 bg-red-50 text-red-900"
            }`}
          >
            <p className="font-semibold">
              {fssaiOk ? "FSSAI Verified ✓ — Ready to generate labels" : "FSSAI Blocked — Cannot generate labels"}
            </p>
            {!fssaiOk && Array.isArray(fssaiStatus.missing) && fssaiStatus.missing.length > 0 && (
              <ul className="mt-1 list-inside list-disc">
                {fssaiStatus.missing.map((m) => (
                  <li key={m}>{m}</li>
                ))}
              </ul>
            )}
            {fssaiStatus.guidance && (
              <p className="mt-2 whitespace-pre-line text-xs">{fssaiStatus.guidance}</p>
            )}
          </div>
        )}

        {banner.text && (
          <div
            className={`whitespace-pre-line rounded-xl border p-4 text-sm ${
              banner.type === "error"
                ? "border-red-200 bg-red-50 text-red-800"
                : "border-green-200 bg-green-50 text-green-800"
            }`}
          >
            {banner.text}
          </div>
        )}

        {loading ? (
          <div className="rounded-xl bg-white p-8 text-center text-gray-600">Loading orders...</div>
        ) : orders.length === 0 ? (
          <div className="rounded-xl bg-white p-8 text-center text-gray-600">
            No orders with labels yet. Confirm an order on the{" "}
            <Link to="/seller/orders" className="font-semibold text-[#245C43] underline">
              Orders page
            </Link>{" "}
            and its labels will appear here.
          </div>
        ) : (
          <div className="grid gap-8 lg:grid-cols-2">
            {/* Left column: order & label controls */}
            <div className="space-y-5 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
              <div>
                <label htmlFor="order-select" className="block text-sm font-semibold text-[#173D30]">
                  Select Order
                </label>
                <select
                  id="order-select"
                  value={selectedOrderId}
                  onChange={(e) => setSelectedOrderId(e.target.value)}
                  className="mt-2 w-full rounded-lg border border-gray-300 bg-white p-3 text-sm outline-none focus:border-[#245C43]"
                >
                  {orders.map((o) => (
                    <option key={o.id} value={String(o.id)}>
                      Order #{o.id} — {o.buyer_name || "Buyer"} ({o.delivery_date}) [{ORDER_STATUS[o.status] || o.status}]
                    </option>
                  ))}
                </select>
              </div>

              {selectedOrder && (
                <>
                  <div className="rounded-lg bg-[#FFF8E9] p-4 text-sm text-[#173D30]">
                    <p className="font-semibold">Order Details</p>
                    <p className="mt-1">Status: {ORDER_STATUS[selectedOrder.status] || selectedOrder.status}</p>
                    <p>Delivery Date: {selectedOrder.delivery_date}</p>
                    <div className="mt-2 space-y-1">
                      {(selectedOrder.items || []).map((item) => (
                        <p key={item.id}>
                          {item.quantity} × {item.product} ({item.pack}) — MRP{" "}
                          {formatRupees(item.mrp_paise)}
                        </p>
                      ))}
                    </div>
                    {Array.isArray(selectedOrder.allocations) &&
                      selectedOrder.allocations.length > 0 && (
                        <p className="mt-2 text-xs font-medium">
                          Batches:{" "}
                          {selectedOrder.allocations
                            .map((a) => `${a.batch_no} (${a.qty})`)
                            .join(", ")}
                        </p>
                      )}
                  </div>

                  <button
                    type="button"
                    disabled={working || !fssaiOk || selectedOrder.status !== "label_pending"}
                    title={
                      selectedOrder.status !== "label_pending"
                        ? "Labels are already approved for this order"
                        : undefined
                    }
                    onClick={handleGenerateLabels}
                    className="w-full rounded-lg bg-[#245C43] px-5 py-3 text-sm font-semibold text-white hover:bg-[#173D30] disabled:cursor-not-allowed disabled:bg-gray-400"
                  >
                    {working ? "Working..." : "Generate Labels"}
                  </button>

                  {/* Generated Labels List */}
                  <div className="space-y-3">
                    <h2 className="text-base font-semibold text-[#173D30]">Generated Labels</h2>
                    {!selectedOrder.labels || selectedOrder.labels.length === 0 ? (
                      <p className="text-sm text-gray-500">
                        No labels generated for this order yet.
                      </p>
                    ) : (
                      selectedOrder.labels.map((label) => (
                        <div
                          key={label.id}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-gray-200 p-3 text-sm"
                        >
                          <div>
                            <p className="font-semibold text-[#173D30]">
                              {label.batch_no || `Label #${label.id}`}
                            </p>
                            <p className="text-xs text-gray-500">
                              {label.approved_at
                                ? `Approved at ${label.approved_at}`
                                : "Pending seller approval"}
                            </p>
                            <a
                              href={label.qr_url}
                              target="_blank"
                              rel="noreferrer"
                              className="text-xs text-orange-700 hover:underline"
                            >
                              Public QR Page ({label.qr_url})
                            </a>
                          </div>
                          <div className="flex gap-2">
                            <button
                              type="button"
                              onClick={() => handlePreview(label)}
                              className="rounded-lg border border-[#245C43] px-3 py-1.5 text-xs font-semibold text-[#245C43] hover:bg-green-50"
                            >
                              Preview PDF
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDownload(label)}
                              className="rounded-lg bg-[#173D30] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#245C43]"
                            >
                              Download PDF
                            </button>
                          </div>
                        </div>
                      ))
                    )}
                  </div>

                  {/* Approve / Redo */}
                  {selectedOrder.status === "label_pending" && (
                    <div className="flex gap-3 pt-2">
                      <button
                        type="button"
                        disabled={working}
                        onClick={() =>
                          handleOrderAction("approve", "Labels approved for buyer delivery.")
                        }
                        className="flex-1 rounded-lg bg-[#173D30] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#245C43] disabled:bg-gray-400"
                      >
                        Approve Labels
                      </button>
                      <button
                        type="button"
                        disabled={working}
                        onClick={() =>
                          handleOrderAction("redo", "Order returned for corrections.")
                        }
                        className="flex-1 rounded-lg border border-red-300 px-4 py-2.5 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                      >
                        Request Corrections (Redo)
                      </button>
                    </div>
                  )}
                </>
              )}
            </div>

            {/* Right column: real backend PDF preview */}
            <div className="rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
              <h2 className="text-base font-semibold text-[#173D30]">
                PDF Preview {previewBatch ? `— ${previewBatch}` : ""}
              </h2>
              {previewUrl ? (
                <iframe
                  src={previewUrl}
                  title="Generated FSSAI Label PDF"
                  className="mt-4 h-[560px] w-full rounded-lg border border-gray-200"
                />
              ) : (
                <div className="mt-4 flex h-[560px] items-center justify-center rounded-lg border border-dashed border-gray-300 bg-[#FFF8E9] p-6 text-center text-sm text-gray-600">
                  Click <strong>Preview PDF</strong> on any generated label to view the actual backend PDF here.
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </SellerLayout>
  );
}
