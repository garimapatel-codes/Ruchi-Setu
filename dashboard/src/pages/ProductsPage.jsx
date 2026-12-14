
import { useState, useEffect } from "react";
import SellerLayout from "../components/SellerLayout";
import AddProductForm from "../components/products/AddProductForm";
import { api, rupees } from "../api";

// Turn one product from the backend into the shape this page uses.
function toPageProduct(p) {
  const n = p.nutrition;
  return {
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
    ingredients: d.ingredients.map((item) => ({
      name: item.name.trim(),
      qty_per_batch: item.quantity,
      unit: "g",
      nutrition_key: item.name.trim().toLowerCase().replace(/\s+/g, "_"),
    })),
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

// Nutrition and allergen information form
function ProductFoodInfo({ product, onSave, onClose }) {
  const [nutrition, setNutrition] = useState({
    calories: "",
    protein: "",
    carbohydrates: "",
    fat: "",
    sodium: "",
  });

  const [allergens, setAllergens] = useState("");
  const [allergensConfirmed, setAllergensConfirmed] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    setNutrition({
      calories: product.nutrition?.calories ?? "",
      protein: product.nutrition?.protein ?? "",
      carbohydrates: product.nutrition?.carbohydrates ?? "",
      fat: product.nutrition?.fat ?? "",
      sodium: product.nutrition?.sodium ?? "",
    });

    setAllergens(product.allergenInfo?.allergens ?? "");
    setAllergensConfirmed(product.allergenInfo?.confirmed ?? false);
    setError("");
  }, [product]);

  const fields = [
    ["calories", "Energy (kcal)"],
    ["protein", "Protein (g)"],
    ["carbohydrates", "Carbohydrates (g)"],
    ["fat", "Total Fat (g)"],
    ["sodium", "Sodium (mg)"],
  ];

  const handleNutritionChange = (field, value) => {
    setNutrition((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const handleSave = () => {
    const values = Object.values(nutrition);
    const hasNutrition = values.some((value) => value !== "");

    const validNutrition = values.every(
      (value) =>
        value === "" ||
        (Number.isFinite(Number(value)) && Number(value) >= 0)
    );

    if (!validNutrition) {
      setError("Nutrition values must be valid non-negative numbers.");
      return;
    }

    if (
      hasNutrition &&
      values.some((value) => value === "")
    ) {
      setError("Complete all nutrition fields or leave them all blank.");
      return;
    }

    if (!allergensConfirmed) {
      setError("Please confirm that you have reviewed the allergen information.");
      return;
    }

    onSave({
      nutrition: hasNutrition
        ? {
            ...Object.fromEntries(
              Object.entries(nutrition).map(([key, value]) => [
                key,
                Number(value),
              ])
            ),
            basis: "Per 100 g",
            type: "Approximate estimate",
          }
        : null,
      allergenInfo: {
        allergens: allergens.trim(),
        confirmed: true,
        confirmedAt: new Date().toISOString(),
      },
    });
  };

  return (
    <section className="rounded-2xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-[#D96B32]">
            PRODUCT INFORMATION
          </p>
          <h2 className="mt-1 text-xl font-bold text-[#173D30]">
            {product.name}
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Review nutrition and allergen information.
          </p>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50"
        >
          Close
        </button>
      </div>

      {/* Nutrition Information */}
      <div className="mt-6">
        <h3 className="font-bold text-[#173D30]">
          Nutrition Estimate
        </h3>

        <p className="mt-1 text-xs text-gray-500">
          Enter approximate nutrition values per 100 g. Values should be
          calculated or verified using appropriate nutrition data such as
          IFCT 2017.
        </p>

        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {fields.map(([field, label]) => (
            <div key={field}>
              <label className="text-sm font-medium text-gray-700">
                {label}
              </label>

              <input
                type="number"
                min="0"
                step="0.01"
                value={nutrition[field]}
                onChange={(event) =>
                  handleNutritionChange(field, event.target.value)
                }
                placeholder="Enter estimate"
                className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
              />
            </div>
          ))}
        </div>

        <p className="mt-3 text-xs text-amber-700">
          These are seller-entered estimates, not laboratory-tested values.
        </p>
      </div>

      {/* Allergen Information */}
      <div className="mt-8 border-t border-gray-100 pt-6">
        <h3 className="font-bold text-[#173D30]">
          Allergen Information
        </h3>

        <p className="mt-1 text-xs text-gray-500">
          List allergens present in the product and any relevant
          cross-contact information based on the actual recipe and
          preparation process.
        </p>

        <textarea
          rows={3}
          value={allergens}
          onChange={(event) => {
            setAllergens(event.target.value);
            setAllergensConfirmed(false);
          }}
          placeholder="Example: Mustard. Add other applicable allergens or cross-contact information."
          className="mt-4 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
        />

        <label className="mt-4 flex items-start gap-3 text-sm text-gray-700">
          <input
            type="checkbox"
            checked={allergensConfirmed}
            onChange={(event) =>
              setAllergensConfirmed(event.target.checked)
            }
            className="mt-1 h-4 w-4 accent-[#245C43]"
          />

          <span>
            I have reviewed and confirm that the allergen information
            accurately reflects this product and its preparation.
          </span>
        </label>
      </div>

      {error && (
        <p className="mt-5 rounded-lg bg-red-50 p-3 text-sm text-red-600">
          {error}
        </p>
      )}

      <div className="mt-6 flex justify-end">
        <button
          type="button"
          onClick={handleSave}
          className="rounded-lg bg-[#173D30] px-6 py-3 font-semibold text-white transition hover:bg-[#245C43]"
        >
          Save Product Information
        </button>
      </div>
    </section>
  );
}

function ProductsPage() {
  const [products, setProducts] = useState([]);
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [isLoading, setIsLoading] = useState(true);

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
  const [selectedPackIndex, setSelectedPackIndex] = useState(0);

  const [ingredientCost, setIngredientCost] = useState("");
  const [packagingCost, setPackagingCost] = useState("");
  const [margin, setMargin] = useState("20");

  const [costingError, setCostingError] = useState("");

  // Nutrition and allergen form state
  const [foodInfoProductId, setFoodInfoProductId] = useState(null);

  const foodInfoProduct = products.find(
    (product) => product.id === foodInfoProductId
  );

  const selectedProduct = products.find(
    (product) => product.id === selectedProductId
  );

  const selectedPack =
    selectedProduct?.details?.packSizes?.[selectedPackIndex];

  // Load previously saved costing values for a selected pack.
  const loadPackCosting = (product, packIndex) => {
    const savedCosting =
      product.details?.packSizes?.[packIndex]?.costing;

    if (savedCosting) {
      setIngredientCost(
        String(savedCosting.ingredientCostPerBatch ?? "")
      );
      setPackagingCost(
        String(savedCosting.packagingCostPerPack ?? "")
      );
      setMargin(
        String(savedCosting.marginPercentage ?? "20")
      );
    } else {
      setIngredientCost("");
      setPackagingCost("");
      setMargin("20");
    }
  };

  const unitsPerBatch = Number(selectedPack?.unitsPerBatch || 0);
  const ingredientCostNumber = Number(ingredientCost);
  const packagingCostNumber = Number(packagingCost);
  const marginNumber = Number(margin);

  const costingInputsValid =
    ingredientCost !== "" &&
    packagingCost !== "" &&
    margin !== "" &&
    ingredientCostNumber >= 0 &&
    packagingCostNumber >= 0 &&
    marginNumber >= 0 &&
    unitsPerBatch > 0;

  const ingredientCostPerPack = costingInputsValid
    ? ingredientCostNumber / unitsPerBatch
    : 0;

  const totalCost = costingInputsValid
    ? ingredientCostPerPack + packagingCostNumber
    : 0;

  const suggestedMinimumPrice = costingInputsValid
    ? Math.ceil(totalCost * (1 + marginNumber / 100))
    : 0;

  const profit =
    costingInputsValid && selectedPack?.mrp != null
      ? Number(selectedPack.mrp) - totalCost
      : null;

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

  // Save nutrition and allergen information.
  const handleSaveFoodInfo = (foodInfo) => {
    setProducts((previous) =>
      previous.map((product) =>
        product.id === foodInfoProductId
          ? {
              ...product,
              ...foodInfo,
            }
          : product
      )
    );

    setFoodInfoProductId(null);
  };

  // Open costing and load the first pack's saved values.
  const openCosting = (product) => {
    setSelectedProductId(product.id);
    setSelectedPackIndex(0);
    loadPackCosting(product, 0);
    setCostingError("");
  };

  const closeCosting = () => {
    setSelectedProductId(null);
    setCostingError("");
  };

  // When pack size changes, load that pack's own saved values.
  const handlePackChange = (event) => {
    const newIndex = Number(event.target.value);

    setSelectedPackIndex(newIndex);

    if (selectedProduct) {
      loadPackCosting(selectedProduct, newIndex);
    }

    setCostingError("");
  };

  const handleSaveCosting = () => {
    if (!costingInputsValid) {
      setCostingError(
        "Enter valid costs and make sure units per batch is greater than zero."
      );
      return;
    }

    const costing = {
      ingredientCostPerBatch: ingredientCostNumber,
      ingredientCostPerPack,
      packagingCostPerPack: packagingCostNumber,
      totalCost,
      marginPercentage: marginNumber,
      suggestedMinimumPrice,
      profit,
    };

    setProducts((previous) =>
      previous.map((product) => {
        if (product.id !== selectedProductId) {
          return product;
        }

        const updatedPackSizes = product.details.packSizes.map(
          (pack, index) =>
            index === selectedPackIndex
              ? { ...pack, costing }
              : pack
        );

        const hasLoss = updatedPackSizes.some(
          (pack) =>
            pack.costing &&
            Number(pack.mrp) < pack.costing.totalCost
        );

        const allPacksCosted = updatedPackSizes.every(
          (pack) => Boolean(pack.costing)
        );

        return {
          ...product,
          details: {
            ...product.details,
            packSizes: updatedPackSizes,
          },
          status: hasLoss
            ? "Loss Alert"
            : allPacksCosted
              ? "Profitable"
              : "Costing Pending",
        };
      })
    );

    closeCosting();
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

        {/* Product Costing Form */}
        {selectedProduct && selectedPack && (
          <section className="rounded-2xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-[#D96B32]">
                  PRODUCT COSTING
                </p>
                <h2 className="mt-1 text-xl font-bold text-[#173D30]">
                  {selectedProduct.name}
                </h2>
                <p className="mt-1 text-sm text-gray-500">
                  Enter your costs to calculate the price and profit per pack.
                </p>
              </div>

              <button
                onClick={closeCosting}
                className="rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50"
              >
                Close
              </button>
            </div>

            <div className="mt-6 grid gap-5 md:grid-cols-2">
              <div className="md:col-span-2">
                <label className="text-sm font-medium text-gray-700">
                  Select Pack Size
                </label>
                <select
                  value={selectedPackIndex}
                  onChange={handlePackChange}
                  className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                >
                  {selectedProduct.details.packSizes.map((pack, index) => (
                    <option key={index} value={index}>
                      {pack.label} — MRP ₹{pack.mrp}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="text-sm font-medium text-gray-700">
                  Ingredient Cost per Batch (₹)
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={ingredientCost}
                  onChange={(event) => setIngredientCost(event.target.value)}
                  placeholder="Enter total ingredient cost"
                  className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                />
                <p className="mt-1 text-xs text-gray-500">
                  Total ingredient cost for the complete batch.
                </p>
              </div>

              <div>
                <label className="text-sm font-medium text-gray-700">
                  Packaging Cost per Pack (₹)
                </label>
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  value={packagingCost}
                  onChange={(event) => setPackagingCost(event.target.value)}
                  placeholder="Enter packaging cost"
                  className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                />
              </div>

              <div>
                <label className="text-sm font-medium text-gray-700">
                  Units Produced per Batch
                </label>
                <input
                  type="number"
                  value={unitsPerBatch}
                  readOnly
                  className="mt-2 w-full rounded-lg border border-gray-200 bg-gray-50 px-4 py-3 text-gray-600"
                />
                <p className="mt-1 text-xs text-gray-500">
                  Taken from the product details.
                </p>
              </div>

              <div>
                <label className="text-sm font-medium text-gray-700">
                  Desired Margin (%)
                </label>
                <input
                  type="number"
                  min="0"
                  step="1"
                  value={margin}
                  onChange={(event) => setMargin(event.target.value)}
                  className="mt-2 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                />
              </div>
            </div>

            {/* Costing Results */}
            <div className="mt-6 rounded-xl bg-[#FFF8E9] p-5">
              <h3 className="font-bold text-[#173D30]">
                Costing Summary
              </h3>

              <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <p className="text-xs text-gray-500">
                    Ingredient Cost / Pack
                  </p>
                  <p className="mt-1 text-lg font-bold text-[#173D30]">
                    ₹{costingInputsValid ? ingredientCostPerPack.toFixed(2) : "—"}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">
                    Total Cost / Pack
                  </p>
                  <p className="mt-1 text-lg font-bold text-[#173D30]">
                    ₹{costingInputsValid ? totalCost.toFixed(2) : "—"}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">
                    Suggested Minimum Price
                  </p>
                  <p className="mt-1 text-lg font-bold text-[#173D30]">
                    ₹{costingInputsValid ? suggestedMinimumPrice : "—"}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">
                    Profit / Pack
                  </p>
                  <p
                    className={`mt-1 text-lg font-bold ${
                      profit !== null && profit < 0
                        ? "text-red-600"
                        : "text-green-700"
                    }`}
                  >
                    {profit === null
                      ? "—"
                      : `${profit < 0 ? "-" : ""}₹${Math.abs(profit).toFixed(2)}`}
                  </p>
                </div>
              </div>

              {costingInputsValid && profit !== null && profit < 0 && (
                <p className="mt-4 rounded-lg bg-red-100 p-3 text-sm font-medium text-red-700">
                  Loss Alert: Your MRP is below the total cost per pack.
                </p>
              )}

              {costingInputsValid &&
                profit !== null &&
                profit >= 0 &&
                Number(selectedPack.mrp) < suggestedMinimumPrice && (
                  <p className="mt-4 rounded-lg bg-orange-100 p-3 text-sm font-medium text-orange-800">
                    Your MRP is above cost, but below your suggested minimum price.
                  </p>
                )}
            </div>

            {costingError && (
              <p className="mt-4 text-sm font-medium text-red-600">
                {costingError}
              </p>
            )}

            <div className="mt-6 flex justify-end">
              <button
                onClick={handleSaveCosting}
                className="rounded-lg bg-[#173D30] px-6 py-3 font-semibold text-white transition hover:bg-[#245C43]"
              >
                Save Costing
              </button>
            </div>
          </section>
        )}

        {/* Nutrition and Allergen Form */}
        {foodInfoProduct && (
          <ProductFoodInfo
            product={foodInfoProduct}
            onSave={handleSaveFoodInfo}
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
                            {product.nutrition
                              ? "Nutrition estimate added"
                              : "Nutrition pending"}
                          </p>

                          <p className="text-xs text-gray-600">
                            {product.allergenInfo?.confirmed
                              ? "Allergens reviewed"
                              : "Allergen review pending"}
                          </p>

                          <button
                            type="button"
                            onClick={() =>
                              setFoodInfoProductId(product.id)
                            }
                            className="text-sm font-semibold text-[#245C43] hover:underline"
                          >
                            Review / Edit
                          </button>
                        </div>
                      </td>

                      <td className="px-6 py-4">
                        <button
                          onClick={() => openCosting(product)}
                          disabled={!packSizes.length}
                          title={
                            packSizes.length
                              ? "Set product costing"
                              : "Add a product with pack details to enable costing"
                          }
                          className="rounded-lg bg-[#245C43] px-3 py-2 text-sm font-semibold text-white transition hover:bg-[#173D30] disabled:cursor-not-allowed disabled:bg-gray-300"
                        >
                          Set Costing
                        </button>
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
      </div>
    </SellerLayout>
  );
}

export default ProductsPage;
