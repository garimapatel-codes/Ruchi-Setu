
import { useState } from "react";
import SellerLayout from "../components/SellerLayout";

// Temporary product data for frontend testing.
const products = [
  {
    id: 1,
    name: "Homemade Mango Pickle",
    code: "MP",
    shelfLife: 180,
  },
  {
    id: 2,
    name: "Lemon Pickle",
    code: "LP",
    shelfLife: 180,
  },
  {
    id: 3,
    name: "Garlic Pickle",
    code: "GP",
    shelfLife: 90,
  },
];

const initialBatches = [
  {
    batchNo: "RS-MP-261201-01",
    product: "Homemade Mango Pickle",
    productId: 1,
    madeOn: "01 Dec 2026",
    madeOnDate: "2026-12-01",
    bestBefore: "01 Jun 2027",
    bestBeforeDate: "2027-06-01",
    jars: 25,
  },
  {
    batchNo: "RS-LP-261125-01",
    product: "Lemon Pickle",
    productId: 2,
    madeOn: "25 Nov 2026",
    madeOnDate: "2026-11-25",
    bestBefore: "25 May 2027",
    bestBeforeDate: "2027-05-25",
    jars: 12,
  },
  {
    batchNo: "RS-GP-261110-01",
    product: "Garlic Pickle",
    productId: 3,
    madeOn: "10 Nov 2026",
    madeOnDate: "2026-11-10",
    bestBefore: "10 Feb 2027",
    bestBeforeDate: "2027-02-10",
    jars: 5,
  },
];

function parseLocalDate(dateString) {
  const [year, month, day] = dateString.split("-").map(Number);
  return new Date(year, month - 1, day);
}

function formatDate(date) {
  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

function getDaysUntilExpiry(dateString) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);

  const expiryDate = parseLocalDate(dateString);

  return Math.ceil(
    (expiryDate - today) / (1000 * 60 * 60 * 24)
  );
}

// FIFO allocation: oldest eligible batch is used first.
function allocateFifoStock(batches, productId, requestedJars) {
  const today = new Date();
  const todayString = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  const eligibleBatches = batches
    .filter(
      (batch) =>
        batch.productId === Number(productId) &&
        batch.jars > 0 &&
        batch.bestBeforeDate >= todayString
    )
    .sort(
      (a, b) =>
        a.madeOnDate.localeCompare(b.madeOnDate) ||
        a.bestBeforeDate.localeCompare(b.bestBeforeDate) ||
        a.batchNo.localeCompare(b.batchNo)
    );

  let remaining = requestedJars;

  const allocations = eligibleBatches
    .map((batch) => {
      const allocated = Math.min(batch.jars, remaining);
      remaining -= allocated;

      return {
        batchNo: batch.batchNo,
        madeOn: batch.madeOn,
        available: batch.jars,
        allocated,
      };
    })
    .filter((batch) => batch.allocated > 0);

  return {
    allocations,
    requested: requestedJars,
    allocated: requestedJars - remaining,
    shortfall: remaining,
  };
}

function StockPage() {
  const [batches, setBatches] = useState(initialBatches);

  // Stock movement history
  const [stockHistory, setStockHistory] = useState([
    {
      id: 1,
      batchNo: "RS-MP-261201-01",
      product: "Homemade Mango Pickle",
      type: "Stock Added",
      previous: 0,
      updated: 25,
      change: 25,
      date: "01 Dec 2026",
    },
    {
      id: 2,
      batchNo: "RS-LP-261125-01",
      product: "Lemon Pickle",
      type: "Stock Added",
      previous: 0,
      updated: 12,
      change: 12,
      date: "25 Nov 2026",
    },
    {
      id: 3,
      batchNo: "RS-GP-261110-01",
      product: "Garlic Pickle",
      type: "Stock Added",
      previous: 0,
      updated: 5,
      change: 5,
      date: "10 Nov 2026",
    },
  ]);

  // Add Stock form state
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [selectedProductId, setSelectedProductId] = useState("");
  const [madeOnDate, setMadeOnDate] = useState(
    new Date().toLocaleDateString("en-CA")
  );
  const [jars, setJars] = useState("");
  const [error, setError] = useState("");

  // Update Stock form state
  const [isUpdateOpen, setIsUpdateOpen] = useState(false);
  const [selectedBatchNo, setSelectedBatchNo] = useState("");
  const [updatedJars, setUpdatedJars] = useState("");
  const [updateError, setUpdateError] = useState("");

  // FIFO preview state
  const [fifoProductId, setFifoProductId] = useState("");
  const [fifoRequestedJars, setFifoRequestedJars] = useState("");
  const [fifoResult, setFifoResult] = useState(null);
  const [fifoError, setFifoError] = useState("");

  const selectedProduct = products.find(
    (product) => product.id === Number(selectedProductId)
  );

  const bestBeforeDate =
    selectedProduct && madeOnDate
      ? (() => {
          const date = parseLocalDate(madeOnDate);
          date.setDate(date.getDate() + selectedProduct.shelfLife);
          return date;
        })()
      : null;

  // Inventory display sorted oldest first.
  const sortedBatches = [...batches].sort(
    (a, b) =>
      a.madeOnDate.localeCompare(b.madeOnDate) ||
      a.batchNo.localeCompare(b.batchNo)
  );

  const totalBatches = batches.length;

  const availableJars = batches.reduce(
    (total, batch) => total + batch.jars,
    0
  );

  const lowStockBatches = batches.filter(
    (batch) => batch.jars < 10
  ).length;

  // Add Stock functions
  const openAddStock = () => {
    setIsFormOpen(true);
    setIsUpdateOpen(false);
    setError("");
  };

  const closeAddStock = () => {
    setIsFormOpen(false);
    setSelectedProductId("");
    setJars("");
    setMadeOnDate(new Date().toLocaleDateString("en-CA"));
    setError("");
  };

  const handleAddStock = (event) => {
    event.preventDefault();
    setError("");

    if (!selectedProduct) {
      setError("Please select a product.");
      return;
    }

    if (!selectedProduct.shelfLife || selectedProduct.shelfLife <= 0) {
      setError("This product does not have a valid shelf life.");
      return;
    }

    if (
      !madeOnDate ||
      madeOnDate > new Date().toLocaleDateString("en-CA")
    ) {
      setError("Please enter a valid manufacturing date.");
      return;
    }

    const jarCount = Number(jars);

    if (!Number.isInteger(jarCount) || jarCount <= 0) {
      setError("Please enter a valid number of jars.");
      return;
    }

    // Generate the next batch number.
    const dateCode = madeOnDate.slice(2).replaceAll("-", "");

    const existingNumbers = batches
      .filter((batch) =>
        batch.batchNo.startsWith(
          `RS-${selectedProduct.code}-${dateCode}-`
        )
      )
      .map((batch) => Number(batch.batchNo.split("-").pop()));

    const nextNumber =
      existingNumbers.length > 0
        ? Math.max(...existingNumbers) + 1
        : 1;

    const batchNumber =
      `RS-${selectedProduct.code}-${dateCode}-${String(nextNumber).padStart(2, "0")}`;

    const madeDate = parseLocalDate(madeOnDate);

    const bestBefore = new Date(madeDate);
    bestBefore.setDate(
      bestBefore.getDate() + selectedProduct.shelfLife
    );

    const newBatch = {
      batchNo: batchNumber,
      product: selectedProduct.name,
      productId: selectedProduct.id,
      madeOn: formatDate(madeDate),
      madeOnDate,
      bestBefore: formatDate(bestBefore),
      bestBeforeDate: [
        bestBefore.getFullYear(),
        String(bestBefore.getMonth() + 1).padStart(2, "0"),
        String(bestBefore.getDate()).padStart(2, "0"),
      ].join("-"),
      jars: jarCount,
    };

    setBatches((previous) => [...previous, newBatch]);

    // Record stock addition in history.
    setStockHistory((previous) => [
      {
        id: Date.now(),
        batchNo: batchNumber,
        product: selectedProduct.name,
        type: "Stock Added",
        previous: 0,
        updated: jarCount,
        change: jarCount,
        date: formatDate(new Date()),
      },
      ...previous,
    ]);

    setFifoResult(null);
    closeAddStock();
  };

  // Update Stock functions
  const openUpdateStock = (batch) => {
    setIsUpdateOpen(true);
    setIsFormOpen(false);
    setSelectedBatchNo(batch.batchNo);
    setUpdatedJars(String(batch.jars));
    setUpdateError("");
  };

  const closeUpdateStock = () => {
    setIsUpdateOpen(false);
    setSelectedBatchNo("");
    setUpdatedJars("");
    setUpdateError("");
  };

  const handleUpdateStock = (event) => {
    event.preventDefault();
    setUpdateError("");

    const quantity = Number(updatedJars);

    if (!Number.isInteger(quantity) || quantity < 0) {
      setUpdateError(
        "Please enter a valid quantity of zero or more jars."
      );
      return;
    }

    const currentBatch = batches.find(
      (batch) => batch.batchNo === selectedBatchNo
    );

    if (!currentBatch) {
      setUpdateError("Selected batch was not found.");
      return;
    }

    const difference = quantity - currentBatch.jars;

    setBatches((previous) =>
      previous.map((batch) =>
        batch.batchNo === selectedBatchNo
          ? { ...batch, jars: quantity }
          : batch
      )
    );

    // Record stock adjustment in history.
    setStockHistory((previous) => [
      {
        id: Date.now(),
        batchNo: currentBatch.batchNo,
        product: currentBatch.product,
        type: "Stock Adjusted",
        previous: currentBatch.jars,
        updated: quantity,
        change: difference,
        date: formatDate(new Date()),
      },
      ...previous,
    ]);

    setFifoResult(null);
    closeUpdateStock();
  };

  // FIFO allocation preview. Does not change actual stock.
  const handleFifoPreview = (event) => {
    event.preventDefault();
    setFifoError("");
    setFifoResult(null);

    const quantity = Number(fifoRequestedJars);

    if (!fifoProductId) {
      setFifoError("Please select a product.");
      return;
    }

    if (!Number.isInteger(quantity) || quantity <= 0) {
      setFifoError("Enter a valid number of jars.");
      return;
    }

    const result = allocateFifoStock(
      batches,
      fifoProductId,
      quantity
    );

    setFifoResult(result);
  };

  return (
    <SellerLayout>
      <div className="mx-auto max-w-6xl space-y-8">

        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4">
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
            onClick={openAddStock}
            className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
          >
            + Add Stock
          </button>
        </div>

        {/* Temporary data notice */}
        <p className="rounded-lg bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Demo mode: Product shelf-life values and inventory are temporary test data.
        </p>

        {/* Add Stock Form */}
        {isFormOpen && (
          <form
            onSubmit={handleAddStock}
            className="space-y-5 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm"
          >
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-xl font-bold text-[#173D30]">
                  Add New Stock Batch
                </h2>
                <p className="mt-1 text-sm text-gray-500">
                  Enter the details of your newly produced stock.
                </p>
              </div>

              <button
                type="button"
                onClick={closeAddStock}
                className="text-sm font-medium text-gray-500 hover:text-red-600"
              >
                Close
              </button>
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Select Product *
                </label>

                <select
                  value={selectedProductId}
                  onChange={(event) =>
                    setSelectedProductId(event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3 outline-none focus:border-[#245C43]"
                  required
                >
                  <option value="">Choose a product</option>

                  {products.map((product) => (
                    <option key={product.id} value={product.id}>
                      {product.name}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Manufacturing Date *
                </label>

                <input
                  type="date"
                  value={madeOnDate}
                  max={new Date().toLocaleDateString("en-CA")}
                  onChange={(event) =>
                    setMadeOnDate(event.target.value)
                  }
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Number of Jars Produced *
                </label>

                <input
                  type="number"
                  min="1"
                  step="1"
                  value={jars}
                  onChange={(event) => setJars(event.target.value)}
                  placeholder="e.g. 50"
                  className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium text-gray-700">
                  Shelf Life
                </label>

                <input
                  type="text"
                  readOnly
                  value={
                    selectedProduct
                      ? `${selectedProduct.shelfLife} days`
                      : "Select a product first"
                  }
                  className="w-full rounded-lg border border-gray-200 bg-gray-50 px-4 py-3 text-gray-600"
                />
              </div>
            </div>

            {/* Automatic Preview */}
            {selectedProduct && madeOnDate && bestBeforeDate && (
              <div className="rounded-xl bg-[#FFF8E9] p-5">
                <h3 className="font-semibold text-[#173D30]">
                  Batch Preview
                </h3>

                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  <div>
                    <p className="text-xs text-gray-500">
                      Best Before
                    </p>
                    <p className="mt-1 font-semibold text-[#173D30]">
                      {formatDate(bestBeforeDate)}
                    </p>
                  </div>

                  <div>
                    <p className="text-xs text-gray-500">
                      Quantity
                    </p>
                    <p className="mt-1 font-semibold text-[#173D30]">
                      {jars || "0"} jars
                    </p>
                  </div>
                </div>
              </div>
            )}

            {error && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                {error}
              </p>
            )}

            <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
              <button
                type="button"
                onClick={closeAddStock}
                className="rounded-lg border border-gray-200 px-5 py-3 text-sm font-semibold text-gray-600 hover:bg-gray-50"
              >
                Cancel
              </button>

              <button
                type="submit"
                className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
              >
                Confirm & Add Batch
              </button>
            </div>
          </form>
        )}

        {/* Update Stock Form */}
        {isUpdateOpen && (
          <form
            onSubmit={handleUpdateStock}
            className="space-y-5 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm"
          >
            <div>
              <h2 className="text-xl font-bold text-[#173D30]">
                Update Batch Stock
              </h2>
              <p className="mt-1 text-sm text-gray-500">
                Enter the current number of jars remaining in this batch.
              </p>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-gray-700">
                Select Batch
              </label>

              <select
                value={selectedBatchNo}
                onChange={(event) => {
                  const batch = batches.find(
                    (item) => item.batchNo === event.target.value
                  );

                  setSelectedBatchNo(event.target.value);
                  setUpdatedJars(batch ? String(batch.jars) : "");
                }}
                className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3 outline-none focus:border-[#245C43]"
                required
              >
                {batches.map((batch) => (
                  <option key={batch.batchNo} value={batch.batchNo}>
                    {batch.batchNo} — {batch.product}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-gray-700">
                Updated Jars Left
              </label>

              <input
                type="number"
                min="0"
                step="1"
                value={updatedJars}
                onChange={(event) =>
                  setUpdatedJars(event.target.value)
                }
                placeholder="Enter current quantity"
                className="w-full rounded-lg border border-gray-300 px-4 py-3 outline-none focus:border-[#245C43]"
                required
              />
            </div>

            {updateError && (
              <p className="rounded-lg bg-red-50 p-3 text-sm text-red-600">
                {updateError}
              </p>
            )}

            <div className="flex flex-col-reverse justify-end gap-3 sm:flex-row">
              <button
                type="button"
                onClick={closeUpdateStock}
                className="rounded-lg border border-gray-200 px-5 py-3 text-sm font-semibold text-gray-600 hover:bg-gray-50"
              >
                Cancel
              </button>

              <button
                type="submit"
                className="rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
              >
                Save Stock Update
              </button>
            </div>
          </form>
        )}

        {/* Summary Cards */}
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Total Batches</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              {totalBatches}
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Available Jars</p>
            <h2 className="mt-2 text-3xl font-bold text-[#173D30]">
              {availableJars}
            </h2>
          </div>

          <div className="rounded-xl border border-[#EAE4D8] bg-white p-5">
            <p className="text-sm text-gray-500">Low Stock Batches</p>
            <h2 className="mt-2 text-3xl font-bold text-[#D96B32]">
              {lowStockBatches}
            </h2>
          </div>
        </div>

        {/* FIFO Allocation Preview */}
        <section className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#173D30]">
            FIFO Allocation Test
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Preview how an order would use the oldest eligible batches first.
          </p>

          <form
            onSubmit={handleFifoPreview}
            className="mt-5 grid gap-4 sm:grid-cols-3"
          >
            <div>
              <label className="mb-2 block text-sm font-medium text-gray-700">
                Select Product
              </label>

              <select
                value={fifoProductId}
                onChange={(event) => {
                  setFifoProductId(event.target.value);
                  setFifoResult(null);
                }}
                className="w-full rounded-lg border border-gray-300 bg-white px-4 py-3"
                required
              >
                <option value="">Choose a product</option>
                {products.map((product) => (
                  <option key={product.id} value={product.id}>
                    {product.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-gray-700">
                Jars Required
              </label>

              <input
                type="number"
                min="1"
                step="1"
                value={fifoRequestedJars}
                onChange={(event) => {
                  setFifoRequestedJars(event.target.value);
                  setFifoResult(null);
                }}
                placeholder="e.g. 30"
                className="w-full rounded-lg border border-gray-300 px-4 py-3"
                required
              />
            </div>

            <div className="flex items-end">
              <button
                type="submit"
                className="w-full rounded-lg bg-[#173D30] px-5 py-3 text-sm font-semibold text-white hover:bg-[#245C43]"
              >
                Preview Allocation
              </button>
            </div>
          </form>

          {fifoError && (
            <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-600">
              {fifoError}
            </p>
          )}

          {fifoResult && (
            <div className="mt-5 rounded-xl bg-[#FFF8E9] p-5">
              <h3 className="font-semibold text-[#173D30]">
                FIFO Allocation Result
              </h3>

              <div className="mt-3 grid gap-3 sm:grid-cols-3">
                <div>
                  <p className="text-xs text-gray-500">Requested</p>
                  <p className="text-xl font-bold text-[#173D30]">
                    {fifoResult.requested}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Can Allocate</p>
                  <p className="text-xl font-bold text-green-700">
                    {fifoResult.allocated}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Shortfall</p>
                  <p className="text-xl font-bold text-red-600">
                    {fifoResult.shortfall}
                  </p>
                </div>
              </div>

              <div className="mt-4 overflow-x-auto">
                <table className="w-full min-w-[500px] text-left text-sm">
                  <thead>
                    <tr className="border-b border-[#EAE4D8] text-gray-500">
                      <th className="py-2">Batch</th>
                      <th className="py-2">Made On</th>
                      <th className="py-2">Available</th>
                      <th className="py-2">Allocated</th>
                    </tr>
                  </thead>

                  <tbody>
                    {fifoResult.allocations.map((batch) => (
                      <tr
                        key={batch.batchNo}
                        className="border-b border-[#EAE4D8] last:border-0"
                      >
                        <td className="py-3 font-semibold text-[#245C43]">
                          {batch.batchNo}
                        </td>
                        <td className="py-3">{batch.madeOn}</td>
                        <td className="py-3">{batch.available}</td>
                        <td className="py-3 font-bold text-green-700">
                          {batch.allocated}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {fifoResult.shortfall > 0 && (
                <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  Insufficient eligible stock. You are short by{" "}
                  {fifoResult.shortfall} jars.
                </p>
              )}

              {fifoResult.shortfall === 0 && (
                <p className="mt-4 rounded-lg bg-green-50 p-3 text-sm text-green-700">
                  Enough eligible stock is available for this order.
                </p>
              )}

              <p className="mt-3 text-xs text-gray-500">
                Preview only: stock quantities have not been changed.
              </p>
            </div>
          )}
        </section>

        {/* Batch Inventory Table */}
        <section className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <h2 className="text-lg font-bold text-[#173D30]">
            Batch Inventory
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Batches are displayed in oldest-first order.
          </p>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[1050px] text-left text-sm">
              <thead>
                <tr className="border-b border-[#EAE4D8] text-gray-500">
                  <th className="pb-3 font-medium">Batch Number</th>
                  <th className="pb-3 font-medium">Product</th>
                  <th className="pb-3 font-medium">Made On</th>
                  <th className="pb-3 font-medium">Best Before</th>
                  <th className="pb-3 font-medium">Jars Left</th>
                  <th className="pb-3 font-medium">Expiry Status</th>
                  <th className="pb-3 font-medium">Action</th>
                </tr>
              </thead>

              <tbody>
                {sortedBatches.map((batch) => {
                  const daysLeft = getDaysUntilExpiry(
                    batch.bestBeforeDate
                  );

                  const isExpired = daysLeft < 0;
                  const expiringSoon =
                    daysLeft >= 0 && daysLeft < 15;

                  return (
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
                              ? "bg-orange-100 text-orange-700"
                              : "bg-green-100 text-green-700"
                          }`}
                        >
                          {batch.jars} jars
                        </span>
                      </td>

                      <td className="py-4">
                        {isExpired ? (
                          <span className="rounded-full bg-red-100 px-3 py-1 text-xs font-semibold text-red-700">
                            Expired
                          </span>
                        ) : expiringSoon ? (
                          <span className="rounded-full bg-orange-100 px-3 py-1 text-xs font-semibold text-orange-700">
                            Expires in {daysLeft} days
                          </span>
                        ) : (
                          <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-semibold text-green-700">
                            Good
                          </span>
                        )}
                      </td>

                      <td className="py-4">
                        <button
                          type="button"
                          onClick={() => openUpdateStock(batch)}
                          className="font-semibold text-[#245C43] hover:underline"
                        >
                          Update
                        </button>
                      </td>
                    </tr>
                  );
                })}

                {sortedBatches.length === 0 && (
                  <tr>
                    <td
                      colSpan="7"
                      className="py-10 text-center text-gray-500"
                    >
                      No stock batches available yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Stock Movement History */}
        <section className="rounded-xl border border-[#EAE4D8] bg-white p-5 shadow-sm">
          <div>
            <h2 className="text-lg font-bold text-[#173D30]">
              Stock Movement History
            </h2>

            <p className="mt-1 text-sm text-gray-500">
              A record of stock additions and quantity adjustments.
            </p>
          </div>

          <div className="mt-5 overflow-x-auto">
            <table className="w-full min-w-[850px] text-left text-sm">
              <thead>
                <tr className="border-b border-[#EAE4D8] text-gray-500">
                  <th className="pb-3 font-medium">Date</th>
                  <th className="pb-3 font-medium">Batch Number</th>
                  <th className="pb-3 font-medium">Product</th>
                  <th className="pb-3 font-medium">Activity</th>
                  <th className="pb-3 font-medium">Previous</th>
                  <th className="pb-3 font-medium">Updated</th>
                  <th className="pb-3 font-medium">Change</th>
                </tr>
              </thead>

              <tbody>
                {stockHistory.map((movement) => (
                  <tr
                    key={movement.id}
                    className="border-b border-[#F1ECE3] last:border-0"
                  >
                    <td className="py-4 text-gray-600">
                      {movement.date}
                    </td>

                    <td className="py-4 font-semibold text-[#245C43]">
                      {movement.batchNo}
                    </td>

                    <td className="py-4 text-gray-700">
                      {movement.product}
                    </td>

                    <td className="py-4">
                      <span
                        className={`rounded-full px-3 py-1 text-xs font-semibold ${
                          movement.type === "Stock Added"
                            ? "bg-green-100 text-green-700"
                            : "bg-blue-100 text-blue-700"
                        }`}
                      >
                        {movement.type}
                      </span>
                    </td>

                    <td className="py-4 text-gray-600">
                      {movement.previous} jars
                    </td>

                    <td className="py-4 font-medium text-gray-700">
                      {movement.updated} jars
                    </td>

                    <td className="py-4">
                      <span
                        className={`font-semibold ${
                          movement.change > 0
                            ? "text-green-700"
                            : movement.change < 0
                              ? "text-red-600"
                              : "text-gray-500"
                        }`}
                      >
                        {movement.change > 0 ? "+" : ""}
                        {movement.change} jars
                      </span>
                    </td>
                  </tr>
                ))}

                {stockHistory.length === 0 && (
                  <tr>
                    <td
                      colSpan="7"
                      className="py-10 text-center text-gray-500"
                    >
                      No stock movement history available yet.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </SellerLayout>
  );
}

export default StockPage;
