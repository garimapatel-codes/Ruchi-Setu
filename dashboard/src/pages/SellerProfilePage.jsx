
import { Link } from 'react-router-dom';

function SellerProfilePage() {
  return (
    <div className="min-h-screen bg-[#FFF8E9] p-5 md:p-10">
      <div className="mx-auto max-w-4xl">

        <Link
          to="/seller"
          className="text-sm font-medium text-[#245C43] hover:underline"
        >
          ← Back to Dashboard
        </Link>

        <div className="mt-6">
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

          <div className="mt-6 space-y-5">
            <div>
              <label className="text-sm font-medium text-gray-700">
                FSSAI Registration / Licence Number
              </label>
              <input
                type="text"
                placeholder="Enter 14-digit FSSAI number"
                maxLength="14"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />
            </div>

            <div>
              <label className="text-sm font-medium text-gray-700">
                FSSAI Certificate
              </label>
              <input
                type="file"
                accept="image/*,.pdf"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 text-sm"
              />
              <p className="mt-2 text-xs text-gray-500">
                Upload a photo or PDF of your certificate.
              </p>
            </div>
          </div>
        </section>

        {/* Save Button */}
        <div className="mt-6 flex justify-end">
          <button
            type="button"
            className="rounded-lg bg-[#173D30] px-7 py-3 font-semibold text-white transition hover:bg-[#245C43]"
          >
            Save Changes
          </button>
        </div>

      </div>
    </div>
  );
}

export default SellerProfilePage;
