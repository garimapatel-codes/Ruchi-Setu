
import { useParams } from "react-router-dom";

export default function BatchLookupPage() {
  const { batchNo } = useParams();

  // Temporary sample data — this will come from the backend later.
  const batch = {
    product: "Homemade Mango Pickle",
    manufacturer: "Lakshmi Home Foods",
    fssaiNumber: "12345678901234",
    ingredients: [
      "Raw mango",
      "Mustard oil",
      "Salt",
      "Red chilli powder",
      "Fenugreek",
      "Other spices",
    ],
    manufacturedOn: "10 November 2026",
    bestBefore: "10 May 2027",
    ingredientNote:
      "Prepared in small batches using carefully selected ingredients.",
  };

  return (
    <div className="min-h-screen bg-[#FFF8E9] px-4 py-10">
      <div className="mx-auto max-w-3xl">

        {/* Header */}
        <div className="mb-8 text-center">
          <p className="mb-2 text-sm font-semibold uppercase tracking-widest text-[#D96B32]">
            Ruchi Setu · Product Transparency
          </p>

          <h1 className="text-3xl font-bold text-[#173D30] sm:text-4xl">
            Batch Information
          </h1>

          <p className="mt-3 text-gray-600">
            Know more about the product you are enjoying.
          </p>
        </div>

        {/* Batch Card */}
        <div className="overflow-hidden rounded-2xl bg-white shadow-lg">

          <div className="bg-[#173D30] px-6 py-6 text-white">
            <p className="text-sm text-green-100">Batch Number</p>
            <h2 className="mt-1 text-2xl font-bold">{batchNo}</h2>
          </div>

          <div className="space-y-7 p-6 sm:p-8">

            {/* Product */}
            <section>
              <p className="text-sm font-medium text-gray-500">
                Product Name
              </p>
              <h3 className="mt-1 text-2xl font-bold text-[#173D30]">
                {batch.product}
              </h3>
            </section>

            {/* Manufacturer */}
            <section>
              <h3 className="mb-3 text-lg font-semibold text-[#173D30]">
                Manufacturer Details
              </h3>

              <div className="rounded-xl bg-[#FFF8E9] p-4">
                <p className="font-semibold text-gray-800">
                  {batch.manufacturer}
                </p>
                <p className="mt-2 text-sm text-gray-600">
                  FSSAI License Number: {batch.fssaiNumber}
                </p>
              </div>
            </section>

            {/* Ingredients */}
            <section>
              <h3 className="mb-3 text-lg font-semibold text-[#173D30]">
                Ingredients
              </h3>

              <div className="flex flex-wrap gap-2">
                {batch.ingredients.map((ingredient) => (
                  <span
                    key={ingredient}
                    className="rounded-full bg-green-50 px-3 py-2 text-sm text-[#245C43]"
                  >
                    {ingredient}
                  </span>
                ))}
              </div>
            </section>

            {/* Dates */}
            <section>
              <h3 className="mb-3 text-lg font-semibold text-[#173D30]">
                Batch Dates
              </h3>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-xl border border-gray-200 p-4">
                  <p className="text-sm text-gray-500">Manufactured On</p>
                  <p className="mt-1 font-semibold text-gray-800">
                    {batch.manufacturedOn}
                  </p>
                </div>

                <div className="rounded-xl border border-gray-200 p-4">
                  <p className="text-sm text-gray-500">Best Before</p>
                  <p className="mt-1 font-semibold text-gray-800">
                    {batch.bestBefore}
                  </p>
                </div>
              </div>
            </section>

            {/* Ingredient Note */}
            <section>
              <h3 className="mb-3 text-lg font-semibold text-[#173D30]">
                A Note About This Product
              </h3>

              <p className="rounded-xl bg-[#FFF8E9] p-4 leading-relaxed text-gray-700">
                {batch.ingredientNote}
              </p>
            </section>

          </div>
        </div>

        <p className="mt-6 text-center text-sm text-gray-500">
          Product information provided by the manufacturer.
        </p>
      </div>
    </div>
  );
}
