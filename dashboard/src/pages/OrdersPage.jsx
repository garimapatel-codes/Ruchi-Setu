import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import SellerLayout from "../components/SellerLayout";

import { API_URL as API_BASE } from "../api";

// Backend status -> words a seller understands.
const STATUS_WORDS = {
  awaiting_buyer_phone: "Needs buyer phone",
  awaiting_confirm: "Waiting for confirm",
  short: "Stock short",
  label_pending: "Labels ready",
  approved: "Approved",
  delivered: "Delivered",
  cancelled: "Cancelled",
};

const STATUS_BADGE = {
  awaiting_buyer_phone: "bg-amber-100 text-amber-800",
  awaiting_confirm: "bg-orange-100 text-orange-800",
  short: "bg-red-100 text-red-700",
  label_pending: "bg-blue-100 text-blue-800",
  approved: "bg-green-100 text-green-800",
  delivered: "bg-emerald-100 text-emerald-800",
  cancelled: "bg-gray-200 text-gray-700",
};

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

export default function OrdersPage() {
  const [orders, setOrders] = useState([]);
  const [products, setProducts] = useState([]);
  const [fssaiStatus, setFssaiStatus] = useState(null);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const [orderMode, setOrderMode] = useState("form"); // "form" | "text"
  const [typedOrder, setTypedOrder] = useState("");
  const [buyerName, setBuyerName] = useState("");
  const [buyerPhone, setBuyerPhone] = useState("");
  const [deliveryDate, setDeliveryDate] = useState("");
  const [productId, setProductId] = useState("");
  const [packSizeId, setPackSizeId] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [salePriceRupees, setSalePriceRupees] = useState("");

  const [loading, setLoading] = useState(true);
  const [busyOrderId, setBusyOrderId] = useState(null);
  const [submittingOrder, setSubmittingOrder] = useState(false);
  const [banner, setBanner] = useState({ type: "", text: "" });

  const token = localStorage.getItem("access_token");

  const loadData = useCallback(async () => {
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const params = new URLSearchParams();
      if (dateFrom) params.set("from", dateFrom);
      if (dateTo) params.set("to", dateTo);
      const query = params.toString() ? `?${params.toString()}` : "";

      const [ordersRes, fssaiRes, productsRes] = await Promise.all([
        fetch(`${API_BASE}/api/orders${query}`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`${API_BASE}/api/seller/fssai`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        fetch(`${API_BASE}/api/products`, {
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
      setOrders(Array.isArray(ordersData) ? ordersData : []);

      if (fssaiRes.ok) {
        setFssaiStatus(await fssaiRes.json());
      }
      if (productsRes.ok) {
        const prods = await productsRes.json();
        const prodList = Array.isArray(prods) ? prods : [];
        setProducts(prodList);
        if (prodList.length > 0) {
          setProductId((prev) => {
            const exists = prodList.some((p) => String(p.id) === String(prev));
            return exists ? prev : String(prodList[0].id);
          });
        }
      }
    } catch (err) {
      setBanner({ type: "error", text: err.message || "Could not connect to backend." });
    } finally {
      setLoading(false);
    }
  }, [token, dateFrom, dateTo]);

  useEffect(() => {
    const id = setTimeout(() => {
      loadData();
    }, 0);
    return () => clearTimeout(id);
  }, [loadData]);

  const selectedProduct = products.find((p) => String(p.id) === String(productId)) || null;
  const availablePacks = selectedProduct?.pack_sizes || [];
  const selectedPack =
    availablePacks.find((ps) => String(ps.id) === String(packSizeId)) || availablePacks[0] || null;
  const mrpPaise = selectedPack?.mrp_paise ?? null;

  async function handleCreateStructuredOrder(event) {
    event.preventDefault();
    if (!token) return;
    setBanner({ type: "", text: "" });

    if (!selectedProduct || !selectedPack) {
      setBanner({ type: "error", text: "Please select a product and pack size." });
      return;
    }

    const qtyNum = Number.parseInt(quantity, 10);
    if (!Number.isFinite(qtyNum) || qtyNum <= 0) {
      setBanner({ type: "error", text: "Quantity must be at least 1." });
      return;
    }

    let salePaise = null;
    if (salePriceRupees.trim() !== "") {
      const parsed = Number.parseFloat(salePriceRupees);
      if (!Number.isFinite(parsed) || parsed <= 0) {
        setBanner({ type: "error", text: "Selling price must be a positive amount." });
        return;
      }
      salePaise = Math.round(parsed * 100);
      if (mrpPaise !== null && salePaise > mrpPaise) {
        setBanner({
          type: "error",
          text: `Selling price cannot exceed MRP (${formatRupees(mrpPaise)}).`,
        });
        return;
      }
    }

    setSubmittingOrder(true);
    try {
      const res = await fetch(`${API_BASE}/api/orders`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          buyer_name: buyerName.trim(),
          buyer_phone: buyerPhone.trim(),
          delivery_date: deliveryDate,
          items: [
            {
              product_id: selectedProduct.id,
              pack_size_id: selectedPack.id,
              quantity: qtyNum,
              sale_price_paise: salePaise,
            },
          ],
        }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        throw new Error(formatError(data, "Could not create order."));
      }
      const replyText = Array.isArray(data)
        ? data.map((m) => m.text).filter(Boolean).join(" ")
        : "Order created.";
      setBuyerName("");
      setBuyerPhone("");
      setDeliveryDate("");
      setQuantity("1");
      setSalePriceRupees("");
      setBanner({ type: "success", text: replyText });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setSubmittingOrder(false);
    }
  }

  async function handleTypedOrder(event) {
    event.preventDefault();
    if (!typedOrder.trim() || !token) return;
    setSubmittingOrder(true);
    setBanner({ type: "", text: "" });

    try {
      const res = await fetch(`${API_BASE}/api/orders`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ text: typedOrder.trim() }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        throw new Error(formatError(data, "Could not create order."));
      }
      const replyText = Array.isArray(data)
        ? data.map((m) => m.text).filter(Boolean).join(" ")
        : "Order processed.";
      setTypedOrder("");
      setBanner({ type: "success", text: replyText });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setSubmittingOrder(false);
    }
  }

  async function runOrderAction(orderId, endpoint, fallbackError) {
    if (!token) return;
    setBusyOrderId(orderId);
    setBanner({ type: "", text: "" });

    try {
      const res = await fetch(`${API_BASE}/api/orders/${orderId}/${endpoint}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) {
        throw new Error(formatError(data, fallbackError));
      }
      const replyText = Array.isArray(data)
        ? data.map((m) => m.text).filter(Boolean).join(" ")
        : "Action completed.";
      setBanner({ type: "success", text: replyText });
      await loadData();
    } catch (err) {
      setBanner({ type: "error", text: err.message });
    } finally {
      setBusyOrderId(null);
    }
  }

  async function handleDownloadPdf(label) {
    if (!token) return;
    setBanner({ type: "", text: "" });
    try {
      const res = await fetch(`${API_BASE}/api/labels/${label.id}/pdf`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) {
        const err = await res.json().catch(() => null);
        throw new Error(formatError(err, "Unable to download label PDF."));
      }
      const blob = await res.blob();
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

  if (!token) {
    return (
      <SellerLayout>
        <div className="mx-auto max-w-2xl rounded-xl border border-[#EAE4D8] bg-white p-8 text-center">
          <h1 className="text-2xl font-bold text-[#173D30]">Login Required</h1>
          <p className="mt-2 text-gray-600">Please log in to view and manage your orders.</p>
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
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-[#D96B32]">ORDER MANAGEMENT</p>
            <h1 className="mt-1 text-3xl font-bold text-[#173D30]">Orders &amp; Labels</h1>
            <p className="mt-1 text-sm text-gray-600">
              Orders sorted by delivery date, with stock allocations, MRP vs sale price, and FSSAI labels.
            </p>
          </div>
          <Link
            to="/seller/labels"
            className="rounded-lg bg-[#173D30] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#245C43]"
          >
            Open Label Workspace
          </Link>
        </div>

        {fssaiStatus && !fssaiStatus.ok_to_label && (
          <div className="rounded-xl border border-orange-200 bg-orange-50 p-4 text-sm text-orange-900">
            <p className="font-semibold">Label generation blocked: FSSAI verification incomplete</p>
            {Array.isArray(fssaiStatus.missing) && fssaiStatus.missing.length > 0 && (
              <ul className="mt-1 list-inside list-disc">
                {fssaiStatus.missing.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            )}
            {fssaiStatus.guidance && (
              <p className="mt-2 whitespace-pre-line text-xs text-orange-800">{fssaiStatus.guidance}</p>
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

        {/* Order Creation Card */}
        <div className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-[#173D30]">Create New Order</h2>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setOrderMode("form")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                  orderMode === "form"
                    ? "bg-[#245C43] text-white"
                    : "border border-gray-300 text-gray-700"
                }`}
              >
                Order Form
              </button>
              <button
                type="button"
                onClick={() => setOrderMode("text")}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                  orderMode === "text"
                    ? "bg-[#245C43] text-white"
                    : "border border-gray-300 text-gray-700"
                }`}
              >
                Quick Free-Text (AI)
              </button>
            </div>
          </div>

          {orderMode === "form" ? (
            products.length === 0 ? (
              <p className="text-sm text-gray-600">
                No products found in your catalogue yet.{" "}
                <Link to="/seller/products" className="font-semibold text-[#245C43] underline">
                  Add a product first
                </Link>{" "}
                before creating an order.
              </p>
            ) : (
              <form onSubmit={handleCreateStructuredOrder} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <label htmlFor="buyer-name" className="block text-xs font-medium text-gray-700">
                    Customer Name
                  </label>
                  <input
                    id="buyer-name"
                    type="text"
                    required
                    value={buyerName}
                    onChange={(e) => setBuyerName(e.target.value)}
                    placeholder="e.g. Ramesh Stores"
                    className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label htmlFor="buyer-phone" className="block text-xs font-medium text-gray-700">
                    Customer WhatsApp Number
                  </label>
                  <input
                    id="buyer-phone"
                    type="tel"
                    required
                    value={buyerPhone}
                    onChange={(e) => setBuyerPhone(e.target.value)}
                    placeholder="e.g. 9900000002"
                    className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label htmlFor="delivery-date" className="block text-xs font-medium text-gray-700">
                    Delivery Date
                  </label>
                  <input
                    id="delivery-date"
                    type="date"
                    required
                    value={deliveryDate}
                    onChange={(e) => setDeliveryDate(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label htmlFor="order-product" className="block text-xs font-medium text-gray-700">
                    Product Name
                  </label>
                  <select
                    id="order-product"
                    value={productId}
                    onChange={(e) => {
                      setProductId(e.target.value);
                      setPackSizeId("");
                    }}
                    className="mt-1 w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  >
                    {products.map((p) => (
                      <option key={p.id} value={String(p.id)}>
                        {p.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="order-pack" className="block text-xs font-medium text-gray-700">
                    Pack Size
                  </label>
                  <select
                    id="order-pack"
                    value={selectedPack ? String(selectedPack.id) : ""}
                    onChange={(e) => setPackSizeId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  >
                    {availablePacks.map((ps) => (
                      <option key={ps.id} value={String(ps.id)}>
                        {ps.label} ({formatRupees(ps.mrp_paise)})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="order-qty" className="block text-xs font-medium text-gray-700">
                    Quantity
                  </label>
                  <input
                    id="order-qty"
                    type="number"
                    min="1"
                    required
                    value={quantity}
                    onChange={(e) => setQuantity(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label htmlFor="order-mrp" className="block text-xs font-medium text-gray-700">
                    MRP per Pack
                  </label>
                  <input
                    id="order-mrp"
                    type="text"
                    readOnly
                    value={formatRupees(mrpPaise)}
                    className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-sm text-gray-700"
                  />
                </div>

                <div>
                  <label htmlFor="order-sale-price" className="block text-xs font-medium text-gray-700">
                    Selling Price per Pack (₹, optional)
                  </label>
                  <input
                    id="order-sale-price"
                    type="number"
                    min="1"
                    step="0.01"
                    value={salePriceRupees}
                    onChange={(e) => setSalePriceRupees(e.target.value)}
                    placeholder={mrpPaise ? String(mrpPaise / 100) : "Defaults to MRP"}
                    className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
                  />
                </div>

                <div className="sm:col-span-2 lg:col-span-4 flex justify-end">
                  <button
                    type="submit"
                    disabled={submittingOrder}
                    className="rounded-lg bg-[#245C43] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#173D30] disabled:bg-gray-400"
                  >
                    {submittingOrder ? "Creating Order..." : "Create Order"}
                  </button>
                </div>
              </form>
            )
          ) : (
            <form onSubmit={handleTypedOrder}>
              <label htmlFor="typed-order" className="block text-xs font-medium text-gray-700">
                Free-Text Order (uses AI intake)
              </label>
              <div className="mt-2 flex flex-col gap-3 sm:flex-row">
                <input
                  id="typed-order"
                  type="text"
                  value={typedOrder}
                  onChange={(e) => setTypedOrder(e.target.value)}
                  placeholder='e.g. "Ramesh Stores 9900000002 wants 2 Mango Pickle 200 g jar by 2026-12-20"'
                  className="flex-1 rounded-lg border border-gray-300 px-4 py-2.5 text-sm outline-none focus:border-[#245C43]"
                />
                <button
                  type="submit"
                  disabled={submittingOrder || !typedOrder.trim()}
                  className="rounded-lg bg-[#245C43] px-5 py-2.5 text-sm font-semibold text-white hover:bg-[#173D30] disabled:bg-gray-400"
                >
                  {submittingOrder ? "Submitting..." : "Create Order"}
                </button>
              </div>
            </form>
          )}
        </div>

        {/* Date Filters */}
        <div className="flex flex-wrap items-end gap-4 rounded-xl border border-[#EAE4D8] bg-white p-4">
          <div>
            <label className="block text-xs font-medium text-gray-600">Delivery From</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
              className="mt-1 rounded-lg border border-gray-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-600">Delivery To</label>
            <input
              type="date"
              value={dateTo}
              onChange={(e) => setDateTo(e.target.value)}
              className="mt-1 rounded-lg border border-gray-300 px-3 py-2 text-sm"
            />
          </div>
          <button
            type="button"
            onClick={() => {
              setDateFrom("");
              setDateTo("");
            }}
            className="rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
          >
            Clear
          </button>
        </div>

        {/* Orders List */}
        {loading ? (
          <div className="rounded-xl bg-white p-8 text-center text-gray-600">Loading orders...</div>
        ) : orders.length === 0 ? (
          <div className="rounded-xl bg-white p-8 text-center text-gray-600">
            No orders found for the selected filter.
          </div>
        ) : (
          <div className="space-y-4">
            {orders.map((order) => {
              const isBusy = busyOrderId === order.id;
              return (
                <div
                  key={order.id}
                  className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-3">
                    <div>
                      <span className="text-lg font-bold text-[#173D30]">Order #{order.id}</span>
                      <span className="ml-3 text-sm text-gray-600">
                        Buyer: {order.buyer_name || "Pending"}{" "}
                        {order.buyer_phone ? `(${order.buyer_phone})` : ""}
                      </span>
                      <span className="ml-3 text-sm text-gray-600">
                        Delivery: <strong>{order.delivery_date}</strong>
                      </span>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="font-semibold text-[#173D30]">
                        Total: {formatRupees(order.total_paise)}
                      </span>
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          STATUS_BADGE[order.status] || "bg-gray-100 text-gray-700"
                        }`}
                      >
                        {STATUS_WORDS[order.status] || order.status}
                      </span>
                    </div>
                  </div>

                  {/* Items */}
                  <div className="mt-3 space-y-1 text-sm text-gray-700">
                    {(order.items || []).map((item) => (
                      <div key={item.id} className="flex flex-wrap justify-between gap-2">
                        <span>
                          {item.quantity} × {item.product} ({item.pack})
                        </span>
                        <span>
                          Sale: <strong>{formatRupees(item.sale_price_paise)}</strong>{" "}
                          <span className="text-gray-500">(MRP: {formatRupees(item.mrp_paise)})</span>
                        </span>
                      </div>
                    ))}
                  </div>

                  {/* Allocations */}
                  {Array.isArray(order.allocations) && order.allocations.length > 0 && (
                    <div className="mt-3 rounded-lg bg-[#FFF8E9] p-3 text-xs text-[#173D30]">
                      <span className="font-semibold">Batch Allocations: </span>
                      {order.allocations
                        .map((a) => `${a.batch_no} (${a.qty} units)`)
                        .join(", ")}
                    </div>
                  )}

                  {/* Labels */}
                  {Array.isArray(order.labels) && order.labels.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {order.labels.map((label) => (
                        <div
                          key={label.id}
                          className="flex items-center gap-2 rounded-lg border border-gray-200 px-3 py-1.5 text-xs"
                        >
                          <span className="font-semibold text-[#173D30]">
                            {label.batch_no || `Label #${label.id}`}
                          </span>
                          <button
                            type="button"
                            onClick={() => handleDownloadPdf(label)}
                            className="font-semibold text-[#245C43] hover:underline"
                          >
                            Download PDF
                          </button>
                          <a
                            href={label.qr_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-orange-700 hover:underline"
                          >
                            QR Page
                          </a>
                          {label.approved_at && (
                            <span className="text-green-700">✓ Approved</span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Actions */}
                  <div className="mt-4 flex flex-wrap gap-3">
                    {order.status === "awaiting_confirm" && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() =>
                          runOrderAction(order.id, "confirm", "Could not confirm order.")
                        }
                        className="rounded-lg bg-[#245C43] px-4 py-2 text-xs font-semibold text-white hover:bg-[#173D30] disabled:bg-gray-400"
                      >
                        {isBusy ? "Working..." : "Confirm & Generate Labels"}
                      </button>
                    )}

                    {order.status === "awaiting_confirm" && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() =>
                          runOrderAction(order.id, "cancel", "Could not cancel order.")
                        }
                        className="rounded-lg border border-red-300 px-4 py-2 text-xs font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                      >
                        Cancel Order
                      </button>
                    )}

                    {order.status === "approved" && (
                      <button
                        type="button"
                        disabled={isBusy}
                        onClick={() =>
                          runOrderAction(order.id, "deliver", "Could not mark as delivered.")
                        }
                        className="rounded-lg bg-[#245C43] px-4 py-2 text-xs font-semibold text-white hover:bg-[#173D30] disabled:bg-gray-400"
                      >
                        Mark as Delivered
                      </button>
                    )}

                    {order.status === "label_pending" && (
                      <>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() =>
                            runOrderAction(order.id, "labels", "Could not regenerate labels.")
                          }
                          className="rounded-lg border border-[#245C43] px-4 py-2 text-xs font-semibold text-[#245C43] hover:bg-green-50 disabled:opacity-50"
                        >
                          Regenerate Labels
                        </button>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() =>
                            runOrderAction(order.id, "approve", "Could not approve labels.")
                          }
                          className="rounded-lg bg-[#173D30] px-4 py-2 text-xs font-semibold text-white hover:bg-[#245C43] disabled:bg-gray-400"
                        >
                          {isBusy ? "Working..." : "Approve Labels"}
                        </button>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() =>
                            runOrderAction(order.id, "redo", "Could not request redo.")
                          }
                          className="rounded-lg border border-red-300 px-4 py-2 text-xs font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                        >
                          Redo Order
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </SellerLayout>
  );
}
