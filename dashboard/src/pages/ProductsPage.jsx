
import { useState } from "react";
import SellerLayout from "../components/SellerLayout";
import AddProductForm from "../components/products/AddProductForm";
import CostingBreakdown from "../components/products/CostingBreakdown";

const initialProducts = [
  {
    id: 1,
    name: "Homemade Mango Pickle",
    category: "Pickles",
    packSize: "250 g",
    cost: 95,
    mrp: 150,
    status: "Profitable",
  },
  {
    id: 2,
    name: "Lemon Pickle",
    category: "Pickles",
    packSize: "250 g",
    cost: 110,
    mrp: 160,
    status: "Profitable",
  },
  {
    id: 3,
    name: "Garlic Pickle",
    category: "Pickles",
    packSize: "200 g",
    cost: 140,
    mrp: 120,
    status: "Loss Alert",
  },
];

function ProductsPage() {
  const [products, setProducts] = useState(initialProducts);
  const [isFormOpen, setIsFormOpen] = useState(false);

  const profitableCount = products.filter(
    (product) => product.status === "Profitable"
  ).length;

  const lossCount = products.filter(
    (product) => product.status === "Loss Alert"
  ).length;

  const handleSaveProduct = (newProduct) => {
    setProducts((previous) => [...previous, newProduct]);
    setIsFormOpen(false);
  };

  return (
    <SellerLayout>
      <div className="space-y-8">
        {/* Page Heading */}
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold text-[#173D30]">
              My Products
            </h1>
            <p className="mt-2 text-gray-500">
              Manage your products, pack sizes and pricing.
            </p>
          </div>

          <button
            onClick={() => setIsFormOpen(true)}
            className="rounded-xl bg-[#245C43] px-6 py-3 font-semibold text-white transition hover:bg-[#173D30]"
          >
            + Add Product
          </button>
        </div>

        {/* Product Summary */}
        <div className="grid grid-cols-1 gap-5 sm:grid-cols-3">
          <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
            <p className="text-sm font-medium text-gray-500">
              Total Products
            </p>
            <h2 className="mt-3 text-3xl font-bold text-[#173D30]">
              {products.length}
            </h2>
          </div>

          <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
            <p className="text-sm font-medium text-gray-500">
              Profitable Products
            </p>
            <h2 className="mt-3 text-3xl font-bold text-green-600">
              {profitableCount}
            </h2>
          </div>

          <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
            <p className="text-sm font-medium text-gray-500">
              Loss Alerts
            </p>
            <h2 className="mt-3 text-3xl font-bold text-red-600">
              {lossCount}
            </h2>
          </div>
        </div>

        {/* Separate Add Product Form */}
        {isFormOpen && (
          <AddProductForm
            onSave={handleSaveProduct}
            onClose={() => setIsFormOpen(false)}
          />
        )}

        {/* Product Catalogue */}
        <div className="overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-sm">
          <div className="border-b border-gray-100 p-6">
            <h2 className="text-xl font-bold text-[#173D30]">
              Product Catalogue
            </h2>
            <p className="mt-1 text-sm text-gray-500">
              View all the products you have added.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[700px] text-left">
              <thead className="bg-[#FFF8E9] text-sm text-[#173D30]">
                <tr>
                  <th className="px-6 py-4 font-semibold">Product Name</th>
                  <th className="px-6 py-4 font-semibold">Category</th>
                  <th className="px-6 py-4 font-semibold">Pack Size</th>
                  <th className="px-6 py-4 font-semibold">Cost / Pack</th>
                  <th className="px-6 py-4 font-semibold">MRP</th>
                  <th className="px-6 py-4 font-semibold">Status</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {products.map((product) => (
                  <tr key={product.id} className="transition hover:bg-gray-50">
                    <td className="px-6 py-4 font-semibold text-gray-800">
                      {product.name}
                    </td>

                    <td className="px-6 py-4 text-gray-600">
                      {product.category}
                    </td>

                    <td className="px-6 py-4 text-gray-600">
                      {product.packSize}
                    </td>

                    <td className="px-6 py-4 text-gray-600">
                      {product.cost == null
                        ? "Pending"
                        : `₹${product.cost}`}
                    </td>

                    <td className="px-6 py-4 text-gray-600">
                      {product.mrp == null
                        ? "Pending"
                        : `₹${product.mrp}`}
                    </td>

                    <td className="px-6 py-4">
                      <span
                        className={`inline-block rounded-full px-3 py-1 text-xs font-semibold ${
                          product.status === "Profitable"
                            ? "bg-green-100 text-green-700"
                            : product.status === "Loss Alert"
                              ? "bg-red-100 text-red-700"
                              : "bg-amber-100 text-amber-700"
                        }`}
                      >
                        {product.status}
                      </span>
                    </td>
                  </tr>
                ))}

                {products.length === 0 && (
                  <tr>
                    <td
                      colSpan="6"
                      className="px-6 py-10 text-center text-gray-500"
                    >
                      No products added yet. Click Add Product to get started.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
        {/* Illustrative Costing Breakdown */}
        <CostingBreakdown />
      </div>
    </SellerLayout>
  );
}

export default ProductsPage;
