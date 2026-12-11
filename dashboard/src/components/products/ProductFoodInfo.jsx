
import { useEffect, useState } from "react";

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
    setAllergensConfirmed(
      product.allergenInfo?.confirmed ?? false
    );
  }, [product]);

  const handleNutritionChange = (field, value) => {
    setNutrition((previous) => ({
      ...previous,
      [field]: value,
    }));
  };

  const handleSave = () => {
    const hasNutrition = Object.values(nutrition).some(
      (value) => value !== ""
    );

    const validNutrition = Object.values(nutrition).every(
      (value) =>
        value === "" ||
        (Number.isFinite(Number(value)) && Number(value) >= 0)
    );

    if (!validNutrition) {
      setError("Nutrition values must be valid non-negative numbers.");
      return;
    }

    if (hasNutrition && Object.values(nutrition).some(
      (value) => value === ""
    )) {
      setError("Complete all nutrition fields or leave them all blank.");
      return;
    }

    if (!allergensConfirmed) {
      setError("Please confirm that you have reviewed the allergen information.");
      return;
    }

    setError("");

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

  const fields = [
    ["calories", "Energy (kcal)"],
    ["protein", "Protein (g)"],
    ["carbohydrates", "Carbohydrates (g)"],
    ["fat", "Total Fat (g)"],
    ["sodium", "Sodium (mg)"],
  ];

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
          className="text-sm font-medium text-gray-500 hover:text-red-600"
        >
          Close
        </button>
      </div>

      {/* Nutrition */}
      <div className="mt-6">
        <h3 className="font-bold text-[#173D30]">
          Nutrition Estimate
        </h3>

        <p className="mt-1 text-xs text-gray-500">
          Enter approximate values per 100 g. These values must be
          calculated or verified using the appropriate nutrition data,
          such as IFCT 2017.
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
          These are seller-entered estimates, not laboratory-tested
          nutritional values.
        </p>
      </div>

      {/* Allergens */}
      <div className="mt-8 border-t border-gray-100 pt-6">
        <h3 className="font-bold text-[#173D30]">
          Allergen Information
        </h3>

        <p className="mt-1 text-xs text-gray-500">
          List all allergens present in the product or relevant to
          cross-contact, based on the actual recipe and preparation process.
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
            above accurately reflects this product and its preparation.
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
          className="rounded-lg bg-[#173D30] px-6 py-3 font-semibold text-white hover:bg-[#245C43]"
        >
          Save Product Information
        </button>
      </div>
    </section>
  );
}

export default ProductFoodInfo;
