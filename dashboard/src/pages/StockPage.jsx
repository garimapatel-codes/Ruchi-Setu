
import { Link } from 'react-router-dom';

function StockPage() {
  const batches = [
    {
      batchNo: 'RS-MP-261201-01',
      product: 'Mango Pickle',
      madeOn: '01 Dec 2026',
      bestBefore: '01 Jun 2027',
      jars: 25,
    },
    {
      batchNo: 'RS-LP-261125-01',
      product: 'Lemon Pickle',
      madeOn: '25 Nov 2026',
      bestBefore: '25 May 2027',
      jars: 12,
    },
    {
      batchNo: 'RS-GP-261110-01',
      product: 'Garlic Pickle',
      madeOn: '10 Nov 2026',
      bestBefore: '10 Feb 2027',
      jars: 5,
    },
  ];

  return (
    <div className="min-h-screen bg-[#FFF8E9] p-5 md:p-10">
      <div className="mx-auto max-w-6xl">

        <Link
          to="/seller"
          className="text-sm font-medium text-[#245C43] hover:underline"
        >
          ← Back to Dashboard
        </Link>

        {/* Header */}
        <div className="mt-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-sm font-semibold text-[#D96B32]">
              SELLER WORKSPACE
            </p>

            <h1 className="mt-2 text-3xl font-bold text-[#173D30]">
              Stock & Batches
            </h1>

            <p className="mt-2 text-sm text-gray-600">
              Track your available stock and batch expiry dates.
            </p>
          </div>

          <button
            type="button"
            className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
          >
            + Add Stock
          </button>
        </div>

        {/* Summary Cards */}
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Total Batches</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              3
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Available Jars</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              42
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Low Stock Batches</p>
            <h2 className="mt-2 text-3xl font-bold text-[#D96B32]">
              1
            </h2>
          </div>
        </div>

        {/* Batch Table */}
        <section className="mt-8 rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#173D30]">
            Batch Inventory
          </h2>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[700px] text-left text-sm">
              <thead>
                <tr className="border-b border-[#EAE4D8] text-gray-500">
                  <th className="pb-3 font-medium">Batch Number</th>
                  <th className="pb-3 font-medium">Product</th>
                  <th className="pb-3 font-medium">Made On</th>
                  <th className="pb-3 font-medium">Best Before</th>
                  <th className="pb-3 font-medium">Jars Left</th>
                </tr>
              </thead>

              <tbody>
                {batches.map((batch) => (
                  <tr
                    key={batch.batchNo}
                    className="border-b border-[#F1ECE3] last:border-0"
                  >
                    <td className="py-4 font-semibold text-[#245C43]">
                      {batch.batchNo}
                    </td>

                    <td className="py-4 text-gray-700">
                      {batch.product}
                    </td>

                    <td className="py-4 text-gray-600">
                      {batch.madeOn}
                    </td>

                    <td className="py-4 text-gray-600">
                      {batch.bestBefore}
                    </td>

                    <td className="py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          batch.jars < 10
                            ? 'bg-orange-100 text-orange-700'
                            : 'bg-green-100 text-green-700'
                        }`}
                      >
                        {batch.jars} jars
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

      </div>
    </div>
  );
}

export default StockPage;
