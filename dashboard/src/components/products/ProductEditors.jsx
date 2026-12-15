import { useState } from "react";
import { api } from "../../api";

// Small helpers: the backend keeps money in paise, the form shows rupees.
const toRupees = (paise) => (paise == null ? "" : String(paise / 100));
const toPaise = (rupees) => Math.round(Number(rupees) * 100);
const isNumber = (value) => value !== "" && Number.isFinite(Number(value)) && Number(value) >= 0;
const formatRs = (paise) =>
  paise == null ? "—" : `₹${(paise / 100).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;

const unitWord = (unit) =>
  unit === "pcs" ? "piece" : unit === "l" || unit === "ml" ? "litre" : "kg";

// ---------------------------------------------------------------------------
// Costing: ingredient prices + per-pack costs. The backend does the maths
// (same code the WhatsApp bot uses), so the website never calculates prices.
// ---------------------------------------------------------------------------
export function CostingEditor({ product, onSaved, onClose }) {
  const [prices, setPrices] = useState(() =>
    product.ingredients.map((i) => {
      if (i.cost_per_unit_paise == null) return "";
      // g / ml are priced per kg / litre.
      const perBig = i.unit === "g" || i.unit === "ml" ? i.cost_per_unit_paise * 1000 : i.cost_per_unit_paise;
      return toRupees(perBig);
    })
  );
  const [packs, setPacks] = useState(() =>
    product.pack_sizes.map((pack) => ({
      id: pack.id,
      mrp: toRupees(pack.mrp_paise),
      packaging: toRupees(pack.packaging_paise),
      fuel: toRupees(pack.fuel_paise),
      labour: toRupees(pack.labour_paise),
      margin: String(pack.margin_percent ?? 20),
    }))
  );
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const setPack = (index, field, value) =>
    setPacks((previous) => previous.map((p, i) => (i === index ? { ...p, [field]: value } : p)));

  const handleSave = async () => {
    const pricesOk = prices.every((p) => p === "" || isNumber(p));
    const packsOk = packs.every(
      (p) =>
        isNumber(p.mrp) && Number(p.mrp) > 0 &&
        [p.packaging, p.fuel, p.labour].every((v) => v === "" || isNumber(v)) &&
        isNumber(p.margin)
    );
    if (!pricesOk || !packsOk) {
      setError("Please enter valid amounts (numbers, 0 or more). Every pack needs an MRP.");
      return;
    }
    setSaving(true);
    setError("");
    try {
      const updated = await api(`/api/products/${product.id}`, {
        method: "PATCH",
        body: {
          ingredient_prices: prices
            .map((p, index) => ({ index, value: p }))
            .filter((p) => p.value !== "")
            .map((p) => ({ index: p.index, cost_per_unit_paise: toPaise(p.value) })),
          packs: packs.map((p) => ({
            id: p.id,
            mrp_paise: toPaise(p.mrp),
            packaging_paise: toPaise(p.packaging || 0),
            fuel_paise: toPaise(p.fuel || 0),
            labour_paise: toPaise(p.labour || 0),
            margin_percent: Math.round(Number(p.margin)),
          })),
        },
      });
      onSaved(updated);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const input =
    "w-full rounded-lg border border-gray-300 px-3 py-2 outline-none focus:border-[#245C43]";

  return (
    <section className="rounded-2xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-[#D96B32]">PRODUCT COSTING</p>
          <h2 className="mt-1 text-xl font-bold text-[#173D30]">{product.name}</h2>
          <p className="mt-1 text-sm text-gray-500">
            Enter what you pay. Ruchi-Setu works out the cost of each pack and a
            safe minimum price.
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

      <h3 className="mt-6 font-bold text-[#173D30]">Ingredient prices</h3>
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        {product.ingredients.map((ingredient, index) => (
          <label key={index} className="text-sm text-gray-700">
            <span className="font-medium">{ingredient.name}</span>{" "}
            <span className="text-gray-400">
              ({ingredient.qty_per_batch} {ingredient.unit} per batch)
            </span>
            <div className="relative mt-1">
              <span className="absolute left-3 top-2 text-gray-400">₹</span>
              <input
                type="number"
                min="0"
                step="any"
                value={prices[index]}
                onChange={(e) =>
                  setPrices((previous) => previous.map((p, i) => (i === index ? e.target.value : p)))
                }
                placeholder={`Price per ${unitWord(ingredient.unit)}`}
                className={`${input} pl-7`}
              />
            </div>
          </label>
        ))}
      </div>

      {packs.map((pack, index) => {
        const saved = product.pack_sizes[index];
        const cost = saved.cost && !saved.cost.error ? saved.cost : null;
        return (
          <div key={pack.id} className="mt-6 rounded-xl border border-gray-100 p-4">
            <h3 className="font-bold text-[#173D30]">
              {saved.label}{" "}
              <span className="text-sm font-normal text-gray-500">
                ({saved.units_per_batch} packs per batch)
              </span>
            </h3>
            <div className="mt-3 grid gap-3 sm:grid-cols-5">
              {[
                ["mrp", "MRP (₹)"],
                ["packaging", "Jar / packet + label (₹)"],
                ["fuel", "Gas / fuel (₹)"],
                ["labour", "Your time (₹)"],
                ["margin", "Margin (%)"],
              ].map(([field, label]) => (
                <label key={field} className="text-xs font-medium text-gray-600">
                  {label}
                  <input
                    type="number"
                    min="0"
                    step="any"
                    value={pack[field]}
                    onChange={(e) => setPack(index, field, e.target.value)}
                    className={`${input} mt-1`}
                  />
                </label>
              ))}
            </div>
            <p className="mt-1 text-xs text-gray-400">Costs are per pack.</p>

            {cost ? (
              <div className="mt-4 grid gap-2 rounded-lg bg-[#FFF8E9] p-4 text-sm sm:grid-cols-4">
                <p>Ingredients: <b>{formatRs(cost.ingredients_paise)}</b></p>
                <p>Total cost: <b>{formatRs(cost.total_paise)}</b></p>
                <p>Min. price: <b>{formatRs(cost.suggested_min_price_paise)}</b></p>
                <p className={cost.profit_at_mrp_paise < 0 ? "text-red-600" : "text-green-700"}>
                  Profit at MRP: <b>{formatRs(cost.profit_at_mrp_paise)}</b>
                </p>
              </div>
            ) : (
              <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">
                {saved.cost?.error || "Add ingredient prices to see the cost."}
              </p>
            )}
          </div>
        );
      })}

      {error && <p className="mt-5 rounded-lg bg-red-50 p-3 text-sm text-red-600">{error}</p>}

      <div className="mt-6 flex justify-end">
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="rounded-lg bg-[#173D30] px-6 py-3 font-semibold text-white hover:bg-[#245C43] disabled:bg-gray-400"
        >
          {saving ? "Saving..." : "Save Costing"}
        </button>
      </div>
    </section>
  );
}

// ---------------------------------------------------------------------------
// Nutrition + allergens. Nutrition comes from IFCT 2017 x recipe unless the
// seller has her own lab report. Allergens must be confirmed before labels.
// ---------------------------------------------------------------------------
const NUTRITION_FIELDS = [
  ["energy_kcal", "Energy (kcal)"],
  ["protein_g", "Protein (g)"],
  ["carbohydrate_g", "Carbohydrate (g)"],
  ["total_sugars_g", "Total sugars (g)"],
  ["added_sugars_g", "Added sugars (g)"],
  ["total_fat_g", "Total fat (g)"],
  ["saturated_fat_g", "Saturated fat (g)"],
  ["trans_fat_g", "Trans fat (g)"],
  ["sodium_mg", "Sodium (mg)"],
];

export function FoodInfoEditor({ product, onSaved, onClose }) {
  const [useLab, setUseLab] = useState(product.nutrition_is_estimate === false);
  const [lab, setLab] = useState(() =>
    Object.fromEntries(
      NUTRITION_FIELDS.map(([key]) => [
        key,
        product.nutrition?.[key] == null ? "" : String(Math.round(product.nutrition[key] * 10) / 10),
      ])
    )
  );
  const [allergens, setAllergens] = useState((product.allergens || []).join(", "));
  const [confirmed, setConfirmed] = useState(Boolean(product.allergens_confirmed));
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSave = async () => {
    if (!confirmed) {
      setError("Please confirm that you have reviewed the allergen information.");
      return;
    }
    const body = {
      allergens: allergens.split(",").map((a) => a.trim()).filter(Boolean),
      allergens_confirmed: true,
    };
    if (useLab) {
      const values = Object.values(lab);
      if (values.some((v) => v !== "" && !isNumber(v)) || lab.energy_kcal === "") {
        setError("Lab values must be numbers (0 or more), and energy is required.");
        return;
      }
      body.lab_nutrition = Object.fromEntries(
        Object.entries(lab).map(([k, v]) => [k, v === "" ? null : Number(v)])
      );
    } else if (product.nutrition_is_estimate === false) {
      body.use_ifct_estimate = true; // switch back from lab values
    }
    setSaving(true);
    setError("");
    try {
      onSaved(await api(`/api/products/${product.id}`, { method: "PATCH", body }));
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="rounded-2xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold text-[#D96B32]">PRODUCT INFORMATION</p>
          <h2 className="mt-1 text-xl font-bold text-[#173D30]">{product.name}</h2>
          <p className="mt-1 text-sm text-gray-500">Nutrition and allergens for the label.</p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-600 hover:bg-gray-50"
        >
          Close
        </button>
      </div>

      <h3 className="mt-6 font-bold text-[#173D30]">Nutrition per 100 g</h3>
      <p className="mt-1 text-xs text-gray-500">
        {useLab
          ? "Values from your own lab report."
          : "Worked out from your recipe using IFCT 2017 (ICMR-NIN) food values. Printed as approximate values."}
      </p>

      <div className="mt-4 grid gap-3 sm:grid-cols-3">
        {NUTRITION_FIELDS.map(([key, label]) => (
          <label key={key} className="text-xs font-medium text-gray-600">
            {label}
            <input
              type="number"
              min="0"
              step="any"
              disabled={!useLab}
              value={lab[key]}
              onChange={(e) => setLab((prev) => ({ ...prev, [key]: e.target.value }))}
              placeholder={useLab ? "From lab report" : "Not available"}
              className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 outline-none focus:border-[#245C43] disabled:bg-gray-50 disabled:text-gray-700"
            />
          </label>
        ))}
      </div>

      <label className="mt-4 flex items-center gap-3 text-sm text-gray-700">
        <input
          type="checkbox"
          checked={useLab}
          onChange={(e) => setUseLab(e.target.checked)}
          className="h-4 w-4 accent-[#245C43]"
        />
        I have a lab report and want to use its values instead
      </label>

      <h3 className="mt-8 border-t border-gray-100 pt-6 font-bold text-[#173D30]">Allergens</h3>
      <p className="mt-1 text-xs text-gray-500">
        Separate with commas, e.g. mustard, sesame, peanuts.
      </p>
      <input
        value={allergens}
        onChange={(e) => {
          setAllergens(e.target.value);
          setConfirmed(false);
        }}
        placeholder="e.g. mustard"
        className="mt-3 w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
      />
      <label className="mt-4 flex items-start gap-3 text-sm text-gray-700">
        <input
          type="checkbox"
          checked={confirmed}
          onChange={(e) => setConfirmed(e.target.checked)}
          className="mt-1 h-4 w-4 accent-[#245C43]"
        />
        <span>
          I have checked this list against my recipe and kitchen. It is correct.
        </span>
      </label>

      {error && <p className="mt-5 rounded-lg bg-red-50 p-3 text-sm text-red-600">{error}</p>}

      <div className="mt-6 flex justify-end">
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="rounded-lg bg-[#173D30] px-6 py-3 font-semibold text-white hover:bg-[#245C43] disabled:bg-gray-400"
        >
          {saving ? "Saving..." : "Save Product Information"}
        </button>
      </div>
    </section>
  );
}
