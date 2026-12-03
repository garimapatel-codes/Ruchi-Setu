
import { useState } from "react";

function CostingBreakdown({
  ingredientCostPerBatch = 1000,
  packsPerBatch = 20,
  packagingCost = 5,
  marginPercent = 20,
  mrp = 90,
}) {
  // Keep input values as strings so users can clear and retype them.
  const [ingredientCost, setIngredientCost] = useState(
    String(ingredientCostPerBatch)
  );
  const [packs, setPacks] = useState(String(packsPerBatch));
  const [packaging, setPackaging] = useState(String(packagingCost));
  const [margin, setMargin] = useState(String(marginPercent));
  const [sellingPrice, setSellingPrice] = useState(String(mrp));

  // Convert values only when calculating.
  const ingredientValue = Number(ingredientCost) || 0;
  const packsValue = Number(packs) || 0;
  const packagingValue = Number(packaging) || 0;
  const marginValue = Number(margin) || 0;
  const sellingValue = Number(sellingPrice) || 0;

  const ingredientCostPerPack =
    packsValue > 0 ? ingredientValue / packsValue : 0;

  const totalCostPerPack =
    ingredientCostPerPack + packagingValue;

  const minimumPrice = Math.ceil(
    totalCostPerPack * (1 + marginValue / 100)
  );

  const profit = sellingValue - totalCostPerPack;

  const formatInput = (value) => {
    if (value === "") return "";
    return value;
  };

  return (
    <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow-sm">
      <div className="mb-6">
        <h2 className="text-xl font-bold text-[#173D30]">
          Product Costing
        </h2>
        <p className="mt-1 text-sm text-gray-500">
          Calculate your cost and suggested selling price per pack.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
        <div>
          <label className="mb-2 block text-sm font-medium text-gray-700">
            Ingredient Cost per Batch (₹)
          </label>
          <input
            type="number"
            min="0"
            value={ingredientCost}
            onChange={(e) => setIngredientCost(formatInput(e.target.value))}
            className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium text-gray-700">
            Number of Packs per Batch
          </label>
          <input
            type="number"
            min="1"
            value={packs}
            onChange={(e) => setPacks(formatInput(e.target.value))}
            className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium text-gray-700">
            Packaging Cost per Pack (₹)
          </label>
          <input
            type="number"
            min="0"
            value={packaging}
            onChange={(e) => setPackaging(formatInput(e.target.value))}
            className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium text-gray-700">
            Desired Profit Margin (%)
          </label>
          <input
            type="number"
            min="0"
            value={margin}
            onChange={(e) => setMargin(formatInput(e.target.value))}
            className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
          />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium text-gray-700">
            Selling Price / MRP (₹)
          </label>
          <input
            type="number"
            min="0"
            value={sellingPrice}
            onChange={(e) => setSellingPrice(formatInput(e.target.value))}
            className="w-full rounded-xl border border-gray-200 px-4 py-3 outline-none focus:border-[#245C43]"
          />
        </div>
      </div>

      <div className="mt-8 rounded-xl bg-[#FFF8E9] p-5">
        <h3 className="mb-4 font-bold text-[#173D30]">
          Cost Breakdown per Pack
        </h3>

        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-600">Ingredients</span>
            <span>₹{ingredientCostPerPack.toFixed(2)}</span>
          </div>

          <div className="flex justify-between">
            <span className="text-gray-600">Packaging</span>
            <span>₹{packagingValue.toFixed(2)}</span>
          </div>

          <div className="flex justify-between border-t border-gray-200 pt-3 font-bold text-[#173D30]">
            <span>Total Cost per Pack</span>
            <span>₹{totalCostPerPack.toFixed(2)}</span>
          </div>

          <div className="flex justify-between">
            <span className="text-gray-600">Suggested Minimum Price</span>
            <span className="font-semibold">₹{minimumPrice}</span>
          </div>

          <div className="flex justify-between">
            <span className="text-gray-600">Selling Price / MRP</span>
            <span>₹{sellingValue.toFixed(2)}</span>
          </div>

          <div className="flex justify-between border-t border-gray-200 pt-3 text-base font-bold">
            <span>Profit per Pack</span>
            <span className={profit >= 0 ? "text-green-700" : "text-red-600"}>
              ₹{profit.toFixed(2)}
            </span>
          </div>
        </div>
      </div>

      {packsValue <= 0 && (
        <div className="mt-5 rounded-xl bg-amber-50 p-4 text-sm text-amber-700">
          Enter at least 1 pack per batch to calculate the cost.
        </div>
      )}

      {sellingValue < totalCostPerPack && (
        <div className="mt-5 rounded-xl bg-red-50 p-4 text-sm font-medium text-red-700">
          Loss Alert: Your selling price is below your production cost.
        </div>
      )}

      {sellingValue >= totalCostPerPack &&
        sellingValue < minimumPrice && (
          <div className="mt-5 rounded-xl bg-amber-50 p-4 text-sm font-medium text-amber-700">
            Your selling price covers the cost but is below your desired profit margin.
          </div>
        )}
    </div>
  );
}

export default CostingBreakdown;
