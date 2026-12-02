
import { Link } from 'react-router-dom';

function ProductsPage() {
  const products = [
    {
      id: 1,
      name: 'Homemade Mango Pickle',
      category: 'Pickles',
      packSize: '250 g',
      cost: 95,
      mrp: 150,
      status: 'Profitable',
    },
    {
      id: 2,
      name: 'Lemon Pickle',
      category: 'Pickles',
      packSize: '250 g',
      cost: 110,
      mrp: 160,
      status: 'Profitable',
    },
    {
      id: 3,
      name: 'Garlic Pickle',
      category: 'Pickles',
      packSize: '200 g',
      cost: 140,
      mrp: 120,
      status: 'Loss Alert',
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
              My Products
            </h1>
            <p className="mt-2 text-sm text-gray-600">
              Manage your products, pack sizes and pricing.
            </p>
          </div>

          <button
            type="button"
            className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
          >
            + Add Product
          </button>
        </div>

        {/* Summary */}
        <div className="mt-8 grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Total Products</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              3
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Profitable Products</p>
            <h2 className="mt-2 text-3xl font-bold text-green-700">
              2
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Products Needing Attention</p>
            <h2 className="mt-2 text-3xl font-bold text-[#D96B32]">
              1
            </h2>
          </div>
        </div>

        {/* Product Table */}
        <section className="mt-8 rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#173D30]">
            Product Catalogue
          </h2>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[650px] text-left text-sm">
              <thead>
                <tr className="border-b border-[#EAE4D8] text-gray-500">
                  <th className="pb-3 font-medium">Product</th>
                  <th className="pb-3 font-medium">Pack Size</th>
                  <th className="pb-3 font-medium">Cost / Jar</th>
                  <th className="pb-3 font-medium">MRP</th>
                  <th className="pb-3 font-medium">Status</th>
                </tr>
              </thead>

              <tbody>
                {products.map((product) => (
                  <tr
                    key={product.id}
                    className="border-b border-[#F1ECE3] last:border-0"
                  >
                    <td className="py-4">
                      <p className="font-semibold text-[#173D30]">
                        {product.name}
                      </p>
                      <p className="mt-1 text-xs text-gray-500">
                        {product.category}
                      </p>
                    </td>

                    <td className="py-4 text-gray-600">
                      {product.packSize}
                    </td>

                    <td className="py-4 text-gray-600">
                      ₹{product.cost}
                    </td>

                    <td className="py-4 text-gray-600">
                      ₹{product.mrp}
                    </td>

                    <td className="py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          product.status === 'Profitable'
                            ? 'bg-green-100 text-green-700'
                            : 'bg-red-100 text-red-700'
                        }`}
                      >
                        {product.status}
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

export default ProductsPage;
