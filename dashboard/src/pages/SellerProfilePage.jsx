
import { useEffect, useState } from "react";
import SellerLayout from "../components/SellerLayout";

function SellerProfilePage() {
  const [fssaiNumber, setFssaiNumber] = useState("");
  const [certificate, setCertificate] = useState(null);
  const [expiryDate, setExpiryDate] = useState("");

  const isFssaiValid = /^\d{14}$/.test(fssaiNumber);

  const certificateUrl = certificate
    ? URL.createObjectURL(certificate)
    : null;

  useEffect(() => {
    return () => {
      if (certificateUrl) {
        URL.revokeObjectURL(certificateUrl);
      }
    };
  }, [certificateUrl]);

  const daysUntilExpiry = expiryDate
    ? Math.ceil(
        (new Date(`${expiryDate}T00:00:00`) -
          new Date(new Date().toDateString())) /
          (1000 * 60 * 60 * 24)
      )
    : null;

  const isExpiryWarning =
    daysUntilExpiry !== null &&
    daysUntilExpiry >= 0 &&
    daysUntilExpiry <= 60;

  const isExpired = daysUntilExpiry !== null && daysUntilExpiry < 0;

  const handleCertificateChange = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    const isAllowed =
      file.type === "application/pdf" ||
      file.type.startsWith("image/");

    if (!isAllowed) {
      alert("Please upload a PDF or image file.");
      event.target.value = "";
      return;
    }

    setCertificate(file);
  };

  const handleSave = () => {
    if (!isFssaiValid) {
      alert("Please enter a valid 14-digit FSSAI number.");
      return;
    }

    alert(
      "Frontend validation passed. Your teammate can connect this form to the backend to save the details."
    );
  };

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

        {/* Business Information */}
        <section className="mt-8 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
          <h2 className="text-xl font-bold text-[#173D30]">
            Business Information
          </h2>

          <div className="mt-6 grid gap-5 md:grid-cols-2">
            <div>
              <label className="text-sm font-medium text-gray-700">
                Business Name
              </label>
              <input
                type="text"
                placeholder="Enter business name"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                Phone Number
              </label>
              <input
                type="tel"
                placeholder="Enter phone number"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />
            </div>

            <div className="md:col-span-2">
              <label className="text-sm font-medium text-gray-700">
                Business Address
              </label>
              <textarea
                rows="3"
                placeholder="Enter complete business address"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />
            </div>

            <div className="md:col-span-2">
              <label className="text-sm font-medium text-gray-700">
                Annual Business Turnover (₹)
              </label>
              <input
                type="number"
                min="0"
                placeholder="Enter annual turnover"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />
            </div>
          </div>
        </section>

        {/* FSSAI Information */}
        <section className="mt-6 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-xl font-bold text-[#173D30]">
                FSSAI Information
              </h2>
              <p className="mt-1 text-sm text-gray-500">
                Add your food safety registration details.
              </p>
            </div>

            <span className="rounded-full bg-orange-100 px-3 py-1 text-xs font-semibold text-orange-700">
              Verification pending
            </span>
          </div>

          {/* FSSAI Status Card */}
          <div className="mt-6 rounded-lg border border-[#EAE4D8] bg-[#FFF8E9] p-4">
            <div className="flex items-start gap-3">
              <div className="rounded-full bg-white p-2">
                <span className="text-xl">🛡️</span>
              </div>

              <div>
                <h3 className="font-semibold text-[#173D30]">
                  FSSAI Verification Status
                </h3>
                <p className="mt-1 text-sm text-gray-600">
                  {isFssaiValid
                    ? "Your number has the correct 14-digit format. Official verification is still pending."
                    : "Enter a valid 14-digit FSSAI number to complete the format check."}
                </p>
                <p className="mt-2 text-xs font-medium text-orange-700">
                  Frontend format check only — not official FSSAI verification.
                </p>
              </div>
            </div>
          </div>

          <div className="mt-6 space-y-5">
            <div>
              <label className="text-sm font-medium text-gray-700">
                FSSAI Registration / Licence Number
              </label>

              <input
                type="text"
                inputMode="numeric"
                placeholder="Enter 14-digit FSSAI number"
                value={fssaiNumber}
                maxLength={14}
                onChange={(event) =>
                  setFssaiNumber(
                    event.target.value.replace(/\D/g, "").slice(0, 14)
                  )
                }
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />

              <div className="mt-2 flex justify-between text-xs">
                <span
                  className={
                    fssaiNumber.length === 0
                      ? "text-gray-500"
                      : isFssaiValid
                        ? "text-green-700"
                        : "text-red-600"
                  }
                >
                  {fssaiNumber.length === 0
                    ? "Enter 14 digits"
                    : isFssaiValid
                      ? "14-digit format is valid"
                      : "FSSAI number must contain 14 digits"}
                </span>

                <span className="text-gray-500">
                  {fssaiNumber.length}/14
                </span>
              </div>
            </div>

            {/* Certificate Upload */}
            <div>
              <label className="text-sm font-medium text-gray-700">
                FSSAI Certificate
              </label>

              <input
                type="file"
                accept="image/*,.pdf"
                onChange={handleCertificateChange}
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 text-sm"
              />

              <p className="mt-2 text-xs text-gray-500">
                Upload a photo or PDF of your certificate.
              </p>
            </div>

            {/* Certificate Preview */}
            {certificate && (
              <div className="rounded-lg border border-[#EAE4D8] p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold text-[#173D30]">
                      Uploaded Certificate
                    </p>
                    <p className="mt-1 break-all text-xs text-gray-500">
                      {certificate.name}
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={() => setCertificate(null)}
                    className="text-sm font-semibold text-red-600 hover:text-red-700"
                  >
                    Remove
                  </button>
                </div>

                {certificate.type.startsWith("image/") ? (
                  <img
                    src={certificateUrl}
                    alt="FSSAI certificate preview"
                    className="mt-4 max-h-72 rounded-lg border border-gray-200 object-contain"
                  />
                ) : (
                  <iframe
                    src={certificateUrl}
                    title="FSSAI certificate PDF preview"
                    className="mt-4 h-80 w-full rounded-lg border border-gray-200"
                  />
                )}
              </div>
            )}

            {/* Certificate Expiry */}
            <div>
              <label className="text-sm font-medium text-gray-700">
                Certificate Expiry Date
              </label>

              <input
                type="date"
                value={expiryDate}
                onChange={(event) => setExpiryDate(event.target.value)}
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />

              <p className="mt-2 text-xs text-gray-500">
                Enter the expiry date printed on your certificate.
              </p>
            </div>

            {isExpired && (
              <div className="rounded-lg border border-red-200 bg-red-50 p-4">
                <p className="font-semibold text-red-700">
                  Certificate expired
                </p>
                <p className="mt-1 text-sm text-red-600">
                  The entered expiry date has passed. Please update your certificate details.
                </p>
              </div>
            )}

            {isExpiryWarning && (
              <div className="rounded-lg border border-orange-200 bg-orange-50 p-4">
                <p className="font-semibold text-orange-800">
                  Certificate expiry warning
                </p>
                <p className="mt-1 text-sm text-orange-700">
                  Your certificate expires in {daysUntilExpiry} day(s). Please
                  renew it before the expiry date.
                </p>
              </div>
            )}

            {expiryDate && !isExpired && !isExpiryWarning && (
              <div className="rounded-lg border border-green-200 bg-green-50 p-4">
                <p className="font-semibold text-green-800">
                  No immediate expiry warning
                </p>
                <p className="mt-1 text-sm text-green-700">
                  The entered expiry date is more than 60 days away.
                </p>
              </div>
            )}
          </div>
        </section>

        {/* Save Button */}
        <div className="mt-6 flex justify-end">
          <button
            type="button"
            onClick={handleSave}
            className="rounded-lg bg-[#173D30] px-7 py-3 font-semibold text-white transition hover:bg-[#245C43]"
          >
            Save Changes
          </button>
        </div>
      </div>
    </SellerLayout>
  );
}

export default SellerProfilePage;
