
import { useState, useEffect, useRef } from "react";
import SellerLayout from "../components/SellerLayout";
import AddProductForm from "../components/products/AddProductForm";
import { CostingEditor, FoodInfoEditor } from "../components/products/ProductEditors";
import { api, rupees } from "../api";

// Turn one product from the backend into the shape this page uses.
function toPageProduct(p) {
  const n = p.nutrition;
  return {
    raw: p,
    id: p.id,
    name: p.name,
    category: p.veg ? "Veg" : "Non-veg",
    status: "Costing Pending",
    details: {
      packSizes: p.pack_sizes.map((pack) => {
        const c = pack.cost;
        const costing =
          c && !c.error
            ? {
                ingredientCostPerBatch:
                  (c.ingredients_paise * (pack.units_per_batch || 0)) / 100,
                ingredientCostPerPack: c.ingredients_paise / 100,
                packagingCostPerPack:
                  (c.packaging_paise + c.fuel_paise + c.labour_paise) / 100,
                totalCost: c.total_paise / 100,
                marginPercentage: 20,
                suggestedMinimumPrice: c.suggested_min_price_paise / 100,
                profit: c.profit_at_mrp_paise / 100,
              }
            : null;
        return {
          label: pack.label,
          netQuantity: pack.net_qty_g,
          mrp: rupees(pack.mrp_paise),
          unitsPerBatch: pack.units_per_batch,
          costing,
        };
      }),
    },
    nutrition: n
      ? {
          calories: n.energy_kcal,
          protein: n.protein_g,
          carbohydrates: n.carbohydrate_g,
          fat: n.total_fat_g,
          sodium: n.sodium_mg,
        }
      : null,
    allergenInfo: {
      allergens: (p.allergens || []).join(", "),
      confirmed: p.allergens_confirmed,
    },
  };
}

// The Add Product form -> what POST /api/products expects.
function toProductIn(form) {
  const d = form.details;
  return {
    name: form.name,
    veg: d.foodType === "Veg",
    // g and ml are sent as kg and l so prices "per kg / per litre" work.
    ingredients: d.ingredients.map((item) => {
      const small = item.unit === "g" || item.unit === "ml";
      return {
        name: item.name.trim(),
        qty_per_batch: small ? item.quantity / 1000 : item.quantity,
        unit: item.unit === "g" ? "kg" : item.unit === "ml" ? "l" : item.unit,
        cost_per_unit_paise:
          item.price == null ? null : Math.round(item.price * 100),
        nutrition_key: item.name.trim().toLowerCase().replace(/\s+/g, "_"),
      };
    }),
    pack_sizes: d.packSizes.map((pack) => ({
      label: pack.label.trim(),
      net_qty_g: Math.round(pack.netQuantity),
      mrp_paise: Math.round(pack.mrp * 100),
      units_per_batch: pack.unitsPerBatch,
    })),
    shelf_life_days: d.shelfLife,
    storage_instructions: d.storageInstructions,
    batch_yield_g: Math.round(d.batchYield),
  };
}

function ProductsPage() {
  const [products, setProducts] = useState([]);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [productToDelete, setProductToDelete] = useState(null);
  const [deletingProductId, setDeletingProductId] = useState(null);
  const [successMessage, setSuccessMessage] = useState("");
  const [deleteError, setDeleteError] = useState(null);
  const deleteInFlightRef = useRef(false);

  const loadProducts = () =>
    api("/api/products")
      .then((data) => {
        setProducts(data.map(toPageProduct));
        setLoadError("");
      })
      .catch((error) => setLoadError(error.message))
      .finally(() => setIsLoading(false));

  useEffect(() => {
    loadProducts();
  }, []);

  const [selectedProductId, setSelectedProductId] = useState(null);
  // Nutrition and allergen form state
  const [foodInfoProductId, setFoodInfoProductId] = useState(null);

  const foodInfoProduct = products.find(
    (product) => product.id === foodInfoProductId
  );

  const selectedProduct = products.find(
    (product) => product.id === selectedProductId
  );

  const profitableCount = products.filter((product) => {
    if (product.details?.packSizes?.length) {
      return product.details.packSizes.some(
        (pack) =>
          pack.costing && Number(pack.mrp) >= pack.costing.totalCost
      );
    }

    return product.status === "Profitable";
  }).length;

  const lossCount = products.filter((product) => {
    if (product.details?.packSizes?.length) {
      return product.details.packSizes.some(
        (pack) =>
          pack.costing && Number(pack.mrp) < pack.costing.totalCost
      );
    }

    return product.status === "Loss Alert";
  }).length;

  // Save to the backend, then reload so costing and nutrition come back filled.
  const handleSaveProduct = async (newProduct) => {
    try {
      await api("/api/products", { method: "POST", body: toProductIn(newProduct) });
      setIsFormOpen(false);
      setLoadError("");
      await loadProducts();
    } catch (error) {
      setLoadError(`Could not save the product: ${error.message}`);
    }
  };

  // An editor saved: swap in the fresh product from the backend.
  const handleEditorSaved = (updated) => {
    setProducts((previous) =>
      previous.map((product) =>
        product.id === updated.id ? toPageProduct(updated) : product
      )
    );
    setSelectedProductId(null);
    setFoodInfoProductId(null);
  };

  const openCosting = (product) => {
    setFoodInfoProductId(null);
    setSelectedProductId(product.id);
  };

  const requestDeleteProduct = (product) => {
    if (deleteInFlightRef.current) return;
    setSuccessMessage("");
    setDeleteError(null);
    setProductToDelete(product);
  };

  const cancelDeleteProduct = () => {
    if (deleteInFlightRef.current) return;
    setProductToDelete(null);
  };

  const confirmDeleteProduct = async () => {
    if (!productToDelete || deleteInFlightRef.current) return;
    const target = productToDelete;
    deleteInFlightRef.current = true;
    setDeletingProductId(target.id);
    setSuccessMessage("");
    setDeleteError(null);

    try {
      await api(`/api/products/${target.id}`, { method: "DELETE" });
      setProductToDelete(null);
      if (selectedProductId === target.id) setSelectedProductId(null);
      if (foodInfoProductId === target.id) setFoodInfoProductId(null);
      setProducts((previous) => previous.filter((p) => p.id !== target.id));
      setSuccessMessage(`${target.name} was permanently deleted.`);
      await loadProducts();
    } catch (error) {
      setProductToDelete(null);
      if (error.status === 409) {
        setDeleteError({
          title: "Cannot Delete Product",
          message:
            "This product cannot be deleted because it is currently being used in one or more batches, orders, stock records or other records. Please ensure that the product is no longer in use before attempting to delete it.",
        });
      } else {
        setDeleteError({
          title: "Could Not Delete Product",
          message:
            error.message || "Something went wrong while deleting the product. Please try again.",
        });
      }
    } finally {
      deleteInFlightRef.current = false;
      setDeletingProductId(null);
    }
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

        {loadError && (
          <p className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {loadError}
          </p>
        )}

        {successMessage && (
          <div
            role="status"
            className="flex items-start justify-between gap-4 rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-800"
          >
            <p>{successMessage}</p>
            <button
              type="button"
              onClick={() => setSuccessMessage("")}
              className="text-xs font-semibold text-green-900 hover:underline"
            >
              Dismiss
            </button>
          </div>
        )}

        {deleteError && (
          <div
            role="alert"
            className="flex items-start justify-between gap-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
          >
            <div>
              <p className="font-semibold">{deleteError.title}</p>
              <p className="mt-1">{deleteError.message}</p>
            </div>
            <button
              type="button"
              onClick={() => setDeleteError(null)}
              className="text-xs font-semibold text-red-900 hover:underline"
            >
              Dismiss
            </button>
          </div>
        )}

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

        {/* Add Product Form */}
        {isFormOpen && (
          <AddProductForm
            onSave={handleSaveProduct}
            onClose={() => setIsFormOpen(false)}
          />
        )}

        {/* Product Costing */}
        {selectedProduct && (
          <CostingEditor
            key={`cost-${selectedProduct.id}`}
            product={selectedProduct.raw}
            onSaved={handleEditorSaved}
            onClose={() => setSelectedProductId(null)}
          />
        )}

        {/* Nutrition and Allergens */}
        {foodInfoProduct && (
          <FoodInfoEditor
            key={`food-${foodInfoProduct.id}`}
            product={foodInfoProduct.raw}
            onSaved={handleEditorSaved}
            onClose={() => setFoodInfoProductId(null)}
          />
        )}

        {/* Product Catalogue */}
        <div className="overflow-hidden rounded-2xl border border-gray-100 bg-white shadow-sm">
          <div className="border-b border-gray-100 p-6">
            <h2 className="text-xl font-bold text-[#173D30]">
              Product Catalogue
            </h2>
            <p className="mt-1 text-sm text-gray-500">
              View products, pack sizes, costing, nutrition and allergen details.
            </p>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[1050px] text-left">
              <thead className="bg-[#FFF8E9] text-sm text-[#173D30]">
                <tr>
                  <th className="px-6 py-4 font-semibold">Product Name</th>
                  <th className="px-6 py-4 font-semibold">Category</th>
                  <th className="px-6 py-4 font-semibold">Pack Size</th>
                  <th className="px-6 py-4 font-semibold">Cost / Pack</th>
                  <th className="px-6 py-4 font-semibold">MRP</th>
                  <th className="px-6 py-4 font-semibold">Status</th>
                  <th className="px-6 py-4 font-semibold">
                    Nutrition & Allergens
                  </th>
                  <th className="px-6 py-4 font-semibold">Action</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {products.map((product) => {
                  const packSizes = product.details?.packSizes || [];
                  const savedCostings = packSizes.filter(
                    (pack) => pack.costing
                  );

                  const hasLoss = savedCostings.some(
                    (pack) =>
                      Number(pack.mrp) < pack.costing.totalCost
                  );

                  const allPacksCosted =
                    packSizes.length > 0 &&
                    savedCostings.length === packSizes.length;

                  const status = packSizes.length
                    ? hasLoss
                      ? "Loss Alert"
                      : allPacksCosted
                        ? "Profitable"
                        : "Costing Pending"
                    : product.status;

                  return (
                    <tr key={product.id} className="transition hover:bg-gray-50">
                      <td className="px-6 py-4 font-semibold text-gray-800">
                        {product.name}
                      </td>

                      <td className="px-6 py-4 text-gray-600">
                        {product.category}
                      </td>

                      <td className="px-6 py-4 text-gray-600">
                        {packSizes.length
                          ? packSizes.map((pack) => pack.label).join(", ")
                          : product.packSize}
                      </td>

                      <td className="px-6 py-4 text-gray-600">
                        {packSizes.length ? (
                          <div className="space-y-1">
                            {packSizes.map((pack, index) => (
                              <p key={index}>
                                {pack.label}:{" "}
                                {pack.costing
                                  ? `₹${Number(pack.costing.totalCost).toFixed(2)}`
                                  : "Pending"}
                              </p>
                            ))}
                          </div>
                        ) : (
                          product.cost == null
                            ? "Pending"
                            : `₹${product.cost}`
                        )}
                      </td>

                      <td className="px-6 py-4 text-gray-600">
                        {packSizes.length ? (
                          <div className="space-y-1">
                            {packSizes.map((pack, index) => (
                              <p key={index}>
                                {pack.label}: ₹{pack.mrp}
                              </p>
                            ))}
                          </div>
                        ) : (
                          product.mrp == null
                            ? "Pending"
                            : `₹${product.mrp}`
                        )}
                      </td>

                      <td className="px-6 py-4">
                        <span
                          className={`inline-block rounded-full px-3 py-1 text-xs font-semibold ${
                            status === "Profitable"
                              ? "bg-green-100 text-green-700"
                              : status === "Loss Alert"
                                ? "bg-red-100 text-red-700"
                                : "bg-amber-100 text-amber-700"
                          }`}
                        >
                          {status}
                        </span>
                      </td>

                      {/* Nutrition and Allergen Status */}
                      <td className="px-6 py-4">
                        <div className="space-y-2">
                          <p className="text-xs text-gray-600">
                            {!product.nutrition
                              ? "Nutrition pending"
                              : product.raw.nutrition_is_estimate
                                ? "Nutrition: IFCT estimate"
                                : "Nutrition: lab report"}
                          </p>

                          <p className="text-xs text-gray-600">
                            {product.allergenInfo?.confirmed
                              ? "Allergens reviewed"
                              : "Allergen review pending"}
                          </p>

                          <button
                            type="button"
                            onClick={() => {
                              setSelectedProductId(null);
                              setFoodInfoProductId(product.id);
                            }}
                            className="text-sm font-semibold text-[#245C43] hover:underline"
                          >
                            Review / Edit
                          </button>
                        </div>
                      </td>

                      <td className="px-6 py-4">
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            onClick={() => openCosting(product)}
                            disabled={!packSizes.length}
                            title={
                              packSizes.length
                                ? "Set product costing"
                                : "Add a product with pack details to enable costing"
                            }
                            className="whitespace-nowrap rounded-lg bg-[#245C43] px-3 py-2 text-sm font-semibold text-white transition hover:bg-[#173D30] disabled:cursor-not-allowed disabled:bg-gray-300"
                          >
                            Set Costing
                          </button>

                          <button
                            type="button"
                            onClick={() => requestDeleteProduct(product)}
                            disabled={deletingProductId !== null}
                            className="whitespace-nowrap rounded-lg border border-red-300 px-3 py-2 text-sm font-semibold text-red-700 transition hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            {deletingProductId === product.id
                              ? "Deleting..."
                              : "Delete Product"}
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}

                {products.length === 0 && (
                  <tr>
                    <td
                      colSpan="8"
                      className="px-6 py-10 text-center text-gray-500"
                    >
                      {isLoading
                        ? "Loading your products..."
                        : "No products added yet. Click Add Product to get started."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Delete Product Confirmation Dialog */}
        {productToDelete && (
          <div
            role="dialog"
            aria-modal="true"
            aria-labelledby="delete-product-title"
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          >
            <div className="w-full max-w-md rounded-2xl border border-[#EAE4D8] bg-white p-6 shadow-xl">
              <h2
                id="delete-product-title"
                className="text-xl font-bold text-[#173D30]"
              >
                Delete Product?
              </h2>
              <p className="mt-3 text-sm text-gray-700">
                Are you sure you want to permanently delete{" "}
                <span className="font-semibold text-[#173D30]">
                  {productToDelete.name}
                </span>
                ?
              </p>
              <p className="mt-2 text-xs text-gray-500">
                This action cannot be undone. Deletion may be unavailable if the
                product has associated batches, stock records, orders, or labels.
              </p>

              <div className="mt-6 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={cancelDeleteProduct}
                  disabled={deletingProductId !== null}
                  className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-semibold text-gray-700 hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={confirmDeleteProduct}
                  disabled={deletingProductId !== null}
                  className="rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 disabled:cursor-not-allowed disabled:bg-red-400"
                >
                  {deletingProductId === productToDelete.id
                    ? "Deleting..."
                    : "Delete Product"}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </SellerLayout>
  );
}

export default ProductsPage;
