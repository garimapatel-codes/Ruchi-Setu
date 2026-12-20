
import { useState } from "react";

const emptyForm = {
  name: "",
  category: "",
  foodType: "Veg",
  ingredients: [{ name: "", quantity: "", unit: "g", price: "" }],
  batchYield: "",
  packSizes: [
    { label: "", netQuantity: "", mrp: "" },
  ],
  shelfLife: "",
  storageInstructions: "",
};

function calculateUnitsPerBatch(batchYield, netQuantity) {
  if (
    batchYield === "" ||
    netQuantity === "" ||
    batchYield == null ||
    netQuantity == null
  ) {
    return "";
  }
  const yieldValue = Number(batchYield);
  const netQtyValue = Number(netQuantity);
  if (
    !Number.isFinite(yieldValue) ||
    !Number.isFinite(netQtyValue) ||
    yieldValue <= 0 ||
    netQtyValue <= 0
  ) {
    return "";
  }
  return String(Math.floor(yieldValue / netQtyValue));
}

export default function AddProductForm({ onSave, onClose }) {
  const [formData, setFormData] = useState(emptyForm);
  const [error, setError] = useState("");

  const updateField = (field, value) => {
    setFormData((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const updateIngredient = (index, field, value) => {
    setFormData((previous) => ({
      ...previous,
      ingredients: previous.ingredients.map((item, i) =>
        i === index ? { ...item, [field]: value } : item
      ),
    }));
  };

  const addIngredient = () => {
    setFormData((previous) => ({
      ...previous,
      ingredients: [
        ...previous.ingredients,
        { name: "", quantity: "", unit: "g", price: "" },
      ],
    }));
  };

  const removeIngredient = (index) => {
    setFormData((previous) => ({
      ...previous,
      ingredients: previous.ingredients.filter((_, i) => i !== index),
    }));
  };

  const updatePackSize = (index, field, value) => {
    if (field === "unitsPerBatch") return;
    setFormData((previous) => ({
      ...previous,
      packSizes: previous.packSizes.map((pack, i) =>
        i === index ? { ...pack, [field]: value } : pack
      ),
    }));
  };

  const addPackSize = () => {
    setFormData((previous) => ({
      ...previous,
      packSizes: [
        ...previous.packSizes,
        { label: "", netQuantity: "", mrp: "" },
      ],
    }));
  };

  const removePackSize = (index) => {
    setFormData((previous) => ({
      ...previous,
      packSizes: previous.packSizes.filter((_, i) => i !== index),
    }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    setError("");

    if (
      !formData.name.trim() ||
      !formData.category.trim() ||
      !formData.batchYield ||
      !formData.shelfLife ||
      !formData.storageInstructions.trim()
    ) {
      setError("Please complete all product details.");
      return;
    }

    if (
      !Number.isFinite(Number(formData.batchYield)) ||
      Number(formData.batchYield) <= 0 ||
      !Number.isFinite(Number(formData.shelfLife)) ||
      Number(formData.shelfLife) <= 0
    ) {
      setError("Batch yield and shelf life must be positive numbers.");
      return;
    }

    const validIngredients = formData.ingredients.every(
      (ingredient) =>
        ingredient.name.trim() &&
        Number.isFinite(Number(ingredient.quantity)) &&
        Number(ingredient.quantity) > 0 &&
        (ingredient.price === "" || Number(ingredient.price) >= 0)
    );

    if (!validIngredients) {
      setError(
        "Please enter a name and positive quantity for every ingredient (price can be left empty)."
      );
      return;
    }

    const calculatedPackSizes = formData.packSizes.map((pack) => ({
      ...pack,
      unitsPerBatch: calculateUnitsPerBatch(formData.batchYield, pack.netQuantity),
    }));

    const validPackSizes = calculatedPackSizes.every(
      (pack) =>
        pack.label.trim() &&
        Number.isFinite(Number(pack.netQuantity)) &&
        Number(pack.netQuantity) > 0 &&
        Number.isFinite(Number(pack.mrp)) &&
        Number(pack.mrp) > 0 &&
        pack.unitsPerBatch !== "" &&
        Number.isFinite(Number(pack.unitsPerBatch)) &&
        Number(pack.unitsPerBatch) > 0
    );

    if (!validPackSizes) {
      setError(
        "Please complete every pack size with valid quantity, MRP and units per batch (Total Batch Yield must be at least Net Quantity)."
      );
      return;
    }

    const newProduct = {
      id: Date.now(),
      name: formData.name.trim(),
      category: formData.category.trim(),
      packSize: calculatedPackSizes
        .map((pack) => pack.label)
        .join(", "),
      cost: null,
      mrp: null,
      status: "Costing Pending",
      details: {
        foodType: formData.foodType,
        ingredients: formData.ingredients.map((item) => ({
          ...item,
          quantity: Number(item.quantity),
          price: item.price === "" ? null : Number(item.price),
        })),
        batchYield: Number(formData.batchYield),
        packSizes: calculatedPackSizes.map((pack) => ({
          ...pack,
          netQuantity: Number(pack.netQuantity),
          mrp: Number(pack.mrp),
          unitsPerBatch: Number(pack.unitsPerBatch),
        })),
        shelfLife: Number(formData.shelfLife),
        storageInstructions: formData.storageInstructions.trim(),
      },
    };

    onSave(newProduct);
    setFormData(emptyForm);
    setError("");
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-7 rounded-2xl border border-[#E8E1D3] bg-white p-6 shadow-sm sm:p-8"
    >
      {/* Form heading */}
      <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-[#173D30]">
            Add New Product
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Enter your product and recipe details.
          </p>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="text-sm font-medium text-gray-500 hover:text-red-600"
        >
          Close
        </button>
      </div>

      {/* Basic information */}
      <section className="space-y-4">
        <h3 className="border-b border-gray-100 pb-2 font-semibold text-[#245C43]">
          1. Basic Product Information
        </h3>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">
              Product Name *
            </label>
            <input
              value={formData.name}
              onChange={(e) => updateField("name", e.target.value)}
              placeholder="e.g. Homemade Mango Pickle"
              className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">
              Category *
            </label>
            <input
              value={formData.category}
              onChange={(e) => updateField("category", e.target.value)}
              placeholder="e.g. Pickles"
              className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
            />
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">
              Food Type *
            </label>
            <select
              value={formData.foodType}
              onChange={(e) => updateField("foodType", e.target.value)}
              className="w-full rounded-xl border border-gray-200 bg-white px-4 py-3 outline-none focus:border-[#245C43]"
            >
              <option value="Veg">Vegetarian</option>
              <option value="Non-veg">Non-vegetarian</option>
            </select>
          </div>
        </div>
      </section>

      {/* Ingredients */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-2">
          <h3 className="font-semibold text-[#245C43]">
            2. Ingredients and Quantities
          </h3>
          <p className="w-full text-xs text-gray-500">
            Amounts for one batch. Add what you pay for each ingredient to get
            the cost per pack (you can also add prices later).
          </p>
          <button
            type="button"
            onClick={addIngredient}
            className="text-sm font-semibold text-[#D96B32] hover:underline"
          >
            + Add Ingredient
          </button>
        </div>

        {formData.ingredients.map((ingredient, index) => (
          <div
            key={index}
            className="grid gap-3 sm:grid-cols-[1.3fr_1fr_1fr_auto]"
          >
            <input
              value={ingredient.name}
              onChange={(e) =>
                updateIngredient(index, "name", e.target.value)
              }
              placeholder="e.g. Mango"
              aria-label="Ingredient name"
              className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
            />

            <div className="flex">
              <input
                type="number"
                min="0"
                step="any"
                value={ingredient.quantity}
                onChange={(e) =>
                  updateIngredient(index, "quantity", e.target.value)
                }
                placeholder="e.g. 500"
                aria-label="Quantity per batch"
                className="w-full min-w-0 rounded-l-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
              />
              <select
                value={ingredient.unit}
                onChange={(e) =>
                  updateIngredient(index, "unit", e.target.value)
                }
                aria-label="Unit"
                className="rounded-r-xl border border-l-0 border-gray-200 bg-gray-50 px-2 text-sm"
              >
                <option value="g">g</option>
                <option value="kg">kg</option>
                <option value="ml">ml</option>
                <option value="l">l</option>
                <option value="pcs">pcs</option>
              </select>
            </div>

            <div className="relative">
              <span className="absolute left-4 top-3 text-sm text-gray-400">₹</span>
              <input
                type="number"
                min="0"
                step="any"
                value={ingredient.price}
                onChange={(e) =>
                  updateIngredient(index, "price", e.target.value)
                }
                placeholder={
                  ingredient.unit === "pcs"
                    ? "Price per piece"
                    : ingredient.unit === "ml" || ingredient.unit === "l"
                      ? "Price per litre"
                      : "Price per kg"
                }
                aria-label="Price"
                className="w-full rounded-xl border border-gray-200 py-3 pl-8 pr-3 outline-none focus:border-[#245C43]"
              />
            </div>

            <button
              type="button"
              onClick={() => removeIngredient(index)}
              disabled={formData.ingredients.length === 1}
              className="rounded-xl px-3 text-sm font-medium text-red-500 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-30"
            >
              Remove
            </button>
          </div>
        ))}
      </section>

      {/* Batch yield */}
      <section className="space-y-4">
        <h3 className="border-b border-gray-100 pb-2 font-semibold text-[#245C43]">
          3. Batch Information
        </h3>

        <div className="max-w-md">
          <label className="mb-2 block text-sm font-medium text-gray-700">
            Total Batch Yield (grams) *
          </label>
          <input
            type="number"
            min="1"
            value={formData.batchYield}
            onChange={(e) => updateField("batchYield", e.target.value)}
            placeholder="e.g. 5000"
            className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
          />
          <p className="mt-1 text-xs text-gray-400">
            Total finished product quantity produced in one batch.
          </p>
        </div>
      </section>

      {/* Pack sizes */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-2">
          <h3 className="font-semibold text-[#245C43]">
            4. Pack Sizes and MRP
          </h3>
          <button
            type="button"
            onClick={addPackSize}
            className="text-sm font-semibold text-[#D96B32] hover:underline"
          >
            + Add Pack Size
          </button>
        </div>

        {formData.packSizes.map((pack, index) => {
          const unitsPerBatch = calculateUnitsPerBatch(
            formData.batchYield,
            pack.netQuantity
          );
          return (
            <div key={index} className="rounded-xl bg-[#FFF8E9] p-4">
              <div className="mb-3 flex items-center justify-between">
                <p className="text-sm font-semibold text-[#173D30]">
                  Pack Size {index + 1}
                </p>
                <button
                  type="button"
                  onClick={() => removePackSize(index)}
                  disabled={formData.packSizes.length === 1}
                  className="text-xs font-medium text-red-500 disabled:opacity-30"
                >
                  Remove
                </button>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <label className="mb-1 block text-xs text-gray-600">
                    Pack Label *
                  </label>
                  <input
                    value={pack.label}
                    onChange={(e) =>
                      updatePackSize(index, "label", e.target.value)
                    }
                    placeholder="200 g jar"
                    className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2.5 outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs text-gray-600">
                    Net Quantity (g) *
                  </label>
                  <input
                    type="number"
                    min="1"
                    value={pack.netQuantity}
                    onChange={(e) =>
                      updatePackSize(index, "netQuantity", e.target.value)
                    }
                    placeholder="200"
                    className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2.5 outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs text-gray-600">
                    MRP (₹) *
                  </label>
                  <input
                    type="number"
                    min="0"
                    step="0.01"
                    value={pack.mrp}
                    onChange={(e) =>
                      updatePackSize(index, "mrp", e.target.value)
                    }
                    placeholder="150"
                    className="w-full rounded-lg border border-gray-200 bg-white px-3 py-2.5 outline-none focus:border-[#245C43]"
                  />
                </div>

                <div>
                  <label
                    htmlFor={`units-per-batch-${index}`}
                    className="mb-1 block text-xs text-gray-600"
                  >
                    Units per Batch * <span className="text-gray-400">(auto)</span>
                  </label>
                  <input
                    id={`units-per-batch-${index}`}
                    type="text"
                    inputMode="numeric"
                    readOnly
                    aria-readonly="true"
                    aria-label="Units per Batch"
                    value={unitsPerBatch}
                    onBeforeInput={(e) => e.preventDefault()}
                    onPaste={(e) => e.preventDefault()}
                    onDrop={(e) => e.preventDefault()}
                    placeholder="Auto-calculated"
                    className="w-full cursor-not-allowed rounded-lg border border-gray-200 bg-gray-100 px-3 py-2.5 font-medium text-[#173D30] outline-none"
                  />
                </div>
              </div>
            </div>
          );
        })}
      </section>

      {/* Storage and shelf life */}
      <section className="space-y-4">
        <h3 className="border-b border-gray-100 pb-2 font-semibold text-[#245C43]">
          5. Storage and Shelf Life
        </h3>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">
              Shelf Life (days) *
            </label>
            <input
              type="number"
              min="1"
              value={formData.shelfLife}
              onChange={(e) => updateField("shelfLife", e.target.value)}
              placeholder="e.g. 180"
              className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
            />
            <p className="mt-1 text-xs text-gray-400">
              Enter the shelf life provided or confirmed by you.
            </p>
          </div>

          <div>
            <label className="mb-2 block text-sm font-medium text-gray-700">
              Storage Instructions *
            </label>
            <textarea
              rows="3"
              value={formData.storageInstructions}
              onChange={(e) =>
                updateField("storageInstructions", e.target.value)
              }
              placeholder="e.g. Store in a cool, dry place."
              className="w-full resize-y rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
            />
          </div>
        </div>
      </section>

      {error && (
        <p className="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-600">
          {error}
        </p>
      )}

      {/* Buttons */}
      <div className="flex flex-col-reverse gap-3 border-t border-gray-100 pt-5 sm:flex-row sm:justify-end">
        <button
          type="button"
          onClick={onClose}
          className="rounded-xl border border-gray-200 px-6 py-3 font-medium text-gray-600 hover:bg-gray-50"
        >
          Cancel
        </button>

        <button
          type="submit"
          className="rounded-xl bg-[#173D30] px-6 py-3 font-semibold text-white transition hover:bg-[#245C43]"
        >
          Save Product
        </button>
      </div>
    </form>
  );
}
