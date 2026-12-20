import { useEffect, useMemo, useState } from "react";
import SellerLayout from "../components/SellerLayout";

import { API_URL as API } from "../api";

const LICENCE_NAMES = {
  basic_registration: "Basic Registration",
  state_licence: "State Licence",
  central_licence: "Central Licence",
};

const inputClass =
  "mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]";

function SellerProfilePage() {
  const [form, setForm] = useState({
    name: "",
    business_name: "",
    phone: "",
    address: "",
    annual_turnover: "",
    fssai_number: "",
    fssai_type: "unknown",
    fssai_valid_until: "",
    customer_care: "",
  });

  const [certificate, setCertificate] = useState(null);
  const [fssaiStatus, setFssaiStatus] = useState(null);

  const [loading, setLoading] = useState(Boolean(localStorage.getItem("access_token")));
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState(
    localStorage.getItem("access_token") ? "" : "Please log in to view your business profile."
  );

  const token = localStorage.getItem("access_token");

  function headers() {
    return {
      Authorization: `Bearer ${token}`,
    };
  }

  async function readResponse(response) {
    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        typeof data.detail === "string"
          ? data.detail
          : "Something went wrong. Please try again."
      );
    }

    return data;
  }

  function updateForm(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  async function loadProfile() {
    if (!token) return; // the message is already shown

    try {
      const [profileResponse, statusResponse] = await Promise.all([
        fetch(`${API}/api/seller/me`, {
          headers: headers(),
        }),
        fetch(`${API}/api/seller/fssai`, {
          headers: headers(),
        }),
      ]);

      const profile = await readResponse(profileResponse);
      const status = await readResponse(statusResponse);

      setForm({
        name: profile.name || "",
        business_name: profile.business_name || "",
        phone: profile.phone || "",
        address: profile.address || "",
        annual_turnover:
          profile.annual_turnover_paise != null
            ? String(profile.annual_turnover_paise / 100)
            : "",
        fssai_number: profile.fssai_number || "",
        fssai_type: profile.fssai_type || "unknown",
        fssai_valid_until: profile.fssai_valid_until || "",
        customer_care: profile.customer_care || "",
      });

      setFssaiStatus(status);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  // Load once after the first render.
  useEffect(() => {
    Promise.resolve().then(loadProfile);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  // Preview of the chosen certificate photo (freed when it changes).
  const certificateUrl = useMemo(
    () => (certificate ? URL.createObjectURL(certificate) : null),
    [certificate]
  );
  useEffect(
    () => () => {
      if (certificateUrl) URL.revokeObjectURL(certificateUrl);
    },
    [certificateUrl]
  );

  async function handleSave() {
    setMessage("");
    setError("");

    if (!/^\d{14}$/.test(form.fssai_number)) {
      setError("Please enter a valid 14-digit FSSAI number.");
      return;
    }

    if (!form.fssai_valid_until) {
      setError("Please enter your FSSAI certificate expiry date.");
      return;
    }

    const turnover = Number(form.annual_turnover);

    if (
      form.annual_turnover !== "" &&
      (!Number.isFinite(turnover) || turnover < 0)
    ) {
      setError("Please enter a valid annual turnover.");
      return;
    }

    setSaving(true);

    try {
      const payload = {
        name: form.name,
        business_name: form.business_name,
        address: form.address,
        annual_turnover_paise:
          form.annual_turnover === ""
            ? null
            : Math.round(turnover * 100),
        fssai_number: form.fssai_number,
        fssai_type: form.fssai_type,
        fssai_valid_until: form.fssai_valid_until,
        customer_care: form.customer_care || null,
      };

      const response = await fetch(`${API}/api/seller/me`, {
        method: "PATCH",
        headers: {
          ...headers(),
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      await readResponse(response);

      const statusResponse = await fetch(`${API}/api/seller/fssai`, {
        headers: headers(),
      });

      const status = await readResponse(statusResponse);

      setFssaiStatus(status);
      setMessage("Business profile saved successfully.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  function handleCertificateChange(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!file.type.startsWith("image/")) {
      setError("Please upload a certificate photo in image format.");
      event.target.value = "";
      return;
    }

    if (file.size > 8 * 1024 * 1024) {
      setError("Certificate image must be smaller than 8 MB.");
      event.target.value = "";
      return;
    }

    setError("");
    setMessage("");
    setCertificate(file);
  }


  async function handleCertificateUpload() {
    if (!certificate) {
      setError("Please select a certificate image first.");
      return;
    }

    setUploading(true);
    setError("");
    setMessage("");

    try {
      const formData = new FormData();
      formData.append("photo", certificate);

      const response = await fetch(`${API}/api/seller/certificate`, {
        method: "POST",
        headers: headers(),
        body: formData,
      });

      const result = await readResponse(response);

      // Low-confidence extraction: ask the seller to enter the number manually.
      if (result.manual_number_required) {
        setCertificate(null);

        setForm((previous) => ({
          ...previous,
          fssai_number: "",
        }));

        setMessage(
          result.message ||
            "Please enter your 14-digit FSSAI number manually."
        );

        return;
      }

      const read = result.read;

      setMessage(
        read.missing_fields?.length
          ? `Certificate processed, but some fields need attention: ${read.missing_fields.join(", ")}`
          : "Certificate details extracted successfully."
      );

      setCertificate(null);

      await loadProfile();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  if (loading) {
    return (
      <SellerLayout>
        <div className="p-8 text-center text-gray-600">
          Loading your business profile...
        </div>
      </SellerLayout>
    );
  }

  const statusColor = fssaiStatus?.ok_to_label
    ? "bg-green-100 text-green-800"
    : "bg-red-100 text-red-800";

  return (
    <SellerLayout>
      <div className="mx-auto max-w-4xl">
        <div>
          <p className="text-sm font-semibold text-[#D96B32]">
            SELLER SETTINGS
          </p>

          <h1 className="mt-2 text-3xl font-bold text-[#173D30]">
            Business Profile
          </h1>

          <p className="mt-2 text-gray-600">
            Manage your business information and FSSAI details.
          </p>
        </div>

        {error && (
          <div className="mt-5 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {message && (
          <div className="mt-5 rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
            {message}
          </div>
        )}

        {/* Business Information */}
        <section className="mt-8 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-[#173D30]">
            Business Information
          </h2>

          <div className="mt-6 grid gap-5 md:grid-cols-2">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Full Name
              </label>

              <input
                name="name"
                value={form.name}
                onChange={updateForm}
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                Business Name
              </label>

              <input
                name="business_name"
                value={form.business_name}
                onChange={updateForm}
                className={inputClass}
              />
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                Phone Number
              </label>

              <input
                value={form.phone}
                readOnly
                className={`${inputClass} bg-gray-100`}
              />

              <p className="mt-1 text-xs text-gray-500">
                Registered phone number cannot currently be changed here.
              </p>
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                Annual Business Turnover (₹)
              </label>

              <input
                type="number"
                min="0"
                step="0.01"
                name="annual_turnover"
                value={form.annual_turnover}
                onChange={updateForm}
                className={inputClass}
              />
            </div>

            <div className="md:col-span-2">
              <label className="text-sm font-medium text-gray-700">
                Business Address
              </label>

              <textarea
                rows="3"
                name="address"
                value={form.address}
                onChange={updateForm}
                className={inputClass}
              />
            </div>

            <div className="md:col-span-2">
              <label className="text-sm font-medium text-gray-700">
                Customer Care Number
              </label>

              <input
                name="customer_care"
                value={form.customer_care}
                onChange={updateForm}
                className={inputClass}
              />
            </div>
          </div>
        </section>

        {/* FSSAI Information */}
        <section className="mt-6 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-bold text-[#173D30]">
              FSSAI Information
            </h2>

            {fssaiStatus && (
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${statusColor}`}
              >
                {fssaiStatus.ok_to_label
                  ? "Verified for label generation"
                  : "Not cleared for label generation"}
              </span>
            )}
          </div>

          {/* Actual backend status */}
          {fssaiStatus && (
            <div className="mt-6 rounded-lg border border-[#EAE4D8] bg-[#FFF8E9] p-4">
              <h3 className="font-semibold text-[#173D30]">
                FSSAI Verification Status
              </h3>

              <p className="mt-2 text-sm text-gray-700">
                {fssaiStatus.guidance}
              </p>

              <div className="mt-3 space-y-1 text-sm text-gray-600">
                <p>
                  Number format:{" "}
                  {!form.fssai_number ? "Not set" : fssaiStatus.format_ok ? "Valid" : "Invalid"}
                </p>

                <p>
                  Licence type:{" "}
                  {LICENCE_NAMES[fssaiStatus.type_held] || "Not set"}
                </p>

                <p>
                  Expiry:{" "}
                  {!form.fssai_valid_until
                    ? "Not set"
                    : fssaiStatus.not_expired
                      ? "Not expired"
                      : "Expired"}
                </p>
              </div>

              {fssaiStatus.missing?.length > 0 && (
                <ul className="mt-3 list-disc pl-5 text-sm text-red-700">
                  {fssaiStatus.missing.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <div className="mt-6 space-y-5">
            <div>
              <p>Not Registered?  </p>
              <a
                href="https://foscos.fssai.gov.in"
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex cursor-pointer items-center gap-1.5 rounded-sm text-sm font-semibold text-[#245C43] underline decoration-[#245C43]/60 underline-offset-4 transition-colors duration-150 hover:text-[#173D30] hover:underline hover:decoration-[#173D30] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#245C43] focus-visible:ring-offset-2"
              >
                <span>Apply for FSSAI Registration / Licence</span>
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  aria-hidden="true"
                  className="h-4 w-4 shrink-0 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
                >
                  <path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6" />
                  <polyline points="15 3 21 3 21 9" />
                  <line x1="10" y1="14" x2="21" y2="3" />
                </svg>
              </a>
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                FSSAI Registration / Licence Number
              </label>

              <input
                type="text"
                inputMode="numeric"
                maxLength={14}
                name="fssai_number"
                value={form.fssai_number}
                onChange={(event) =>
                  setForm((previous) => ({
                    ...previous,
                    fssai_number: event.target.value
                      .replace(/\D/g, "")
                      .slice(0, 14),
                  }))
                }
                placeholder="Enter 14-digit FSSAI number"
                className={inputClass}
              />

              <p className="mt-2 text-xs text-gray-500">
                {form.fssai_number.length}/14 digits
              </p>
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                FSSAI Licence Type
              </label>

              <select
                name="fssai_type"
                value={form.fssai_type}
                onChange={updateForm}
                className={inputClass}
              >
                <option value="unknown">Select licence type</option>
                <option value="basic_registration">
                  Basic Registration
                </option>
                <option value="state_licence">
                  State Licence
                </option>
                <option value="central_licence">
                  Central Licence
                </option>
              </select>
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                Certificate Expiry Date
              </label>

              <input
                type="date"
                name="fssai_valid_until"
                value={form.fssai_valid_until}
                onChange={updateForm}
                className={inputClass}
              />
            </div>

            {/* Certificate Upload */}
            <div>
              <label className="text-sm font-medium text-gray-700">
                Upload FSSAI Certificate Photo
              </label>

              <input
                type="file"
                accept="image/*"
                onChange={handleCertificateChange}
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 text-sm"
              />

              <p className="mt-2 text-xs text-gray-500">
                Upload a clear certificate photo. Maximum size: 8 MB.
              </p>
            </div>

            {certificate && (
              <div className="rounded-lg border border-[#EAE4D8] p-4">
                <p className="text-sm font-semibold text-[#173D30]">
                  Selected Certificate
                </p>

                <p className="mt-1 break-all text-xs text-gray-500">
                  {certificate.name}
                </p>

                {certificateUrl && (
                  <img
                    src={certificateUrl}
                    alt="Certificate preview"
                    className="mt-4 max-h-72 rounded-lg border object-contain"
                  />
                )}

                <div className="mt-4 flex gap-3">
                  <button
                    type="button"
                    onClick={() => setCertificate(null)}
                    className="rounded-lg border px-4 py-2 text-sm"
                  >
                    Remove
                  </button>

                  <button
                    type="button"
                    disabled={uploading}
                    onClick={handleCertificateUpload}
                    className="rounded-lg bg-[#245C43] px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
                  >
                    {uploading ? "Reading certificate..." : "Upload Certificate"}
                  </button>
                </div>
              </div>
            )}
          </div>
        </section>

        {/* Save Button */}
        <div className="mt-6 flex justify-end">
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="rounded-lg bg-[#173D30] px-7 py-3 font-semibold text-white transition hover:bg-[#245C43] disabled:opacity-60"
          >
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </div>
    </SellerLayout>
  );
}

export default SellerProfilePage;