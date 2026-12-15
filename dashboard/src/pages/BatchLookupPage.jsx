import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { API_URL as API_BASE } from "../api";

export default function BatchLookupPage() {
  const { batchNo } = useParams();
  const [batch, setBatch] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function loadBatch() {
      const token = localStorage.getItem("access_token");
      if (!token) {
        if (active) {
          setLoading(false);
        }
        return;
      }
      try {
        const res = await fetch(
          `${API_BASE}/api/batches/${encodeURIComponent(batchNo || "")}`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        if (res.status === 401) {
          localStorage.removeItem("access_token");
          throw new Error("Session expired. Please log in again.");
        }
        if (!res.ok) {
          const data = await res.json().catch(() => null);
          throw new Error(data?.detail || "Batch not found.");
        }
        const data = await res.json();
        if (active) setBatch(data);
      } catch (err) {
        if (active) setError(err.message || "Unable to load batch.");
      } finally {
        if (active) setLoading(false);
      }
    }
    loadBatch();
    return () => {
      active = false;
    };
  }, [batchNo]);

  const publicQrUrl = `${API_BASE}/p/${encodeURIComponent(batchNo || "")}`;

  return (
    <div className="min-h-screen bg-[#FFF8E9] px-4 py-10">
      <div className="mx-auto max-w-3xl">
        <div className="mb-8 text-center">
          <p className="mb-2 text-sm font-semibold uppercase tracking-widest text-[#D96B32]">
            Ruchi Setu · Batch Traceability
          </p>
          <h1 className="text-3xl font-bold text-[#173D30] sm:text-4xl">Batch Information</h1>
          <p className="mt-3 text-gray-600">
            Traceability for batch <strong>{batchNo}</strong>.{" "}
            <a href={publicQrUrl} target="_blank" rel="noreferrer" className="text-[#245C43] underline">
              Open Public QR Page
            </a>
          </p>
        </div>

        {loading ? (
          <div className="rounded-2xl bg-white p-8 text-center text-gray-600 shadow">
            Loading batch details...
          </div>
        ) : error ? (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-center text-red-800">
            <p className="font-semibold">{error}</p>
            <Link to="/login" className="mt-4 inline-block text-sm font-semibold text-[#245C43] underline">
              Go to Login
            </Link>
          </div>
        ) : !batch ? (
          <div className="rounded-2xl bg-white p-8 text-center shadow">
            <p className="text-gray-700">
              Log in as the seller to view full order traceability, or open the public QR page directly.
            </p>
            <div className="mt-4 flex justify-center gap-4">
              <Link
                to="/login"
                className="rounded-lg bg-[#245C43] px-4 py-2 text-sm font-semibold text-white"
              >
                Login
              </Link>
              <a
                href={publicQrUrl}
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-[#245C43] px-4 py-2 text-sm font-semibold text-[#245C43]"
              >
                View Public QR Page
              </a>
            </div>
          </div>
        ) : (
          <div className="overflow-hidden rounded-2xl bg-white shadow-lg">
            <div className="bg-[#173D30] px-6 py-6 text-white">
              <p className="text-sm text-green-100">Batch Number</p>
              <h2 className="mt-1 text-2xl font-bold">{batch.batch_no}</h2>
            </div>

            <div className="space-y-6 p-6 sm:p-8">
              <section>
                <p className="text-sm font-medium text-gray-500">Product &amp; Pack</p>
                <h3 className="mt-1 text-2xl font-bold text-[#173D30]">
                  {batch.product} ({batch.pack})
                </h3>
              </section>

              <section className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-gray-200 p-4">
                  <p className="text-sm text-gray-500">Manufactured On</p>
                  <p className="mt-1 font-semibold text-gray-800">{batch.made_on}</p>
                </div>
                <div className="rounded-xl border border-gray-200 p-4">
                  <p className="text-sm text-gray-500">Best Before</p>
                  <p className="mt-1 font-semibold text-gray-800">{batch.best_before}</p>
                </div>
                <div className="rounded-xl border border-gray-200 p-4">
                  <p className="text-sm text-gray-500">Quantity Made</p>
                  <p className="mt-1 font-semibold text-gray-800">{batch.qty_made}</p>
                </div>
                <div className="rounded-xl border border-gray-200 p-4">
                  <p className="text-sm text-gray-500">Quantity Left</p>
                  <p className="mt-1 font-semibold text-gray-800">{batch.qty_left}</p>
                </div>
              </section>

              <section>
                <h3 className="mb-3 text-lg font-semibold text-[#173D30]">
                  Orders Fulfilled From This Batch
                </h3>
                {!batch.orders || batch.orders.length === 0 ? (
                  <p className="text-sm text-gray-500">No orders allocated to this batch yet.</p>
                ) : (
                  <div className="space-y-2">
                    {batch.orders.map((o) => (
                      <div
                        key={o.order_id}
                        className="flex flex-wrap justify-between rounded-lg bg-[#FFF8E9] px-4 py-3 text-sm"
                      >
                        <span>
                          Order #{o.order_id} — {o.buyer_name || "Buyer"} ({o.delivery_date})
                        </span>
                        <span className="font-semibold">
                          {o.qty} units ({o.status})
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
