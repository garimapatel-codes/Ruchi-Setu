
import { useState } from "react";
import SellerLayout from "../components/SellerLayout";
import LabelPreview from "../components/labels/LabelPreview";
import jsPDF from "jspdf";
import QRCode from "qrcode";

const sampleBatches = [
  {
    id: "batch-1",
    productName: "Homemade Mango Pickle",
    packSize: "250 g",
    foodType: "Veg",
    ingredients: "Mango, oil, salt, mustard seeds and spices",
    manufacturer: "Lakshmi Home Foods",
    manufacturerAddress: "Business address",
    fssaiNumber: "12345678901234",
    batchNumber: "RS-MP-261211-01",
    manufacturingDate: "11 Dec 2026",
    bestBefore: "11 Jun 2027",
    mrp: 150,
    ingredientNote: "Made with carefully selected ingredients.",
    fssaiStatus: "OK",
  },
];

function LabelGenerationPage() {
  const [selectedBatch, setSelectedBatch] = useState(sampleBatches[0]);
  const [isApproved, setIsApproved] = useState(false);

  const requiredFields = [
    "productName",
    "packSize",
    "foodType",
    "ingredients",
    "manufacturer",
    "manufacturerAddress",
    "fssaiNumber",
    "batchNumber",
    "manufacturingDate",
    "bestBefore",
    "mrp",
  ];

  const missingFields = requiredFields.filter(
    (field) =>
      selectedBatch[field] === undefined ||
      selectedBatch[field] === null ||
      String(selectedBatch[field]).trim() === ""
  );

  const isFssaiValid =
    selectedBatch.fssaiStatus === "OK" &&
    /^\d{14}$/.test(selectedBatch.fssaiNumber);

  const canApprove =
    isFssaiValid && missingFields.length === 0;

  const handleBatchChange = (event) => {
    const batch = sampleBatches.find(
      (item) => item.id === event.target.value
    );

    setSelectedBatch(batch);
    setIsApproved(false);
  };

  const handleDownloadPDF = async () => {
    if (!isApproved || !canApprove) {
      alert("Please complete validation and approve the label first.");
      return;
    }

    try {
      const doc = new jsPDF({
        orientation: "portrait",
        unit: "mm",
        format: [100, 160],
      });

      const qrURL = `${window.location.origin}/batch/${encodeURIComponent(
        selectedBatch.batchNumber
      )}`;

      const qrCode = await QRCode.toDataURL(qrURL, {
        width: 300,
        margin: 1,
      });

      doc.setFillColor(255, 248, 233);
      doc.rect(0, 0, 100, 160, "F");

      doc.setTextColor(23, 61, 48);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(16);
      doc.text("RUCHI SETU", 50, 12, { align: "center" });

      doc.setFontSize(10);
      doc.text("PRODUCT LABEL", 50, 19, { align: "center" });

      doc.setDrawColor(36, 92, 67);
      doc.line(8, 23, 92, 23);

      let y = 31;

      const addDetail = (label, value) => {
        doc.setFont("helvetica", "bold");
        doc.setFontSize(8);
        doc.setTextColor(23, 61, 48);
        doc.text(label, 8, y);

        doc.setFont("helvetica", "normal");
        doc.setTextColor(50, 50, 50);

        const lines = doc.splitTextToSize(String(value), 84);
        doc.text(lines, 8, y + 4);
        y += 5 + lines.length * 3.5;
      };

      addDetail("Product", selectedBatch.productName);
      addDetail("Food Type", selectedBatch.foodType);
      addDetail("Pack Size", selectedBatch.packSize);
      addDetail("Ingredients", selectedBatch.ingredients);
      addDetail("Manufacturer", selectedBatch.manufacturer);
      addDetail("Address", selectedBatch.manufacturerAddress);
      addDetail("FSSAI Number", selectedBatch.fssaiNumber);
      addDetail("Batch Number", selectedBatch.batchNumber);
      addDetail("Manufacturing Date", selectedBatch.manufacturingDate);
      addDetail("Best Before", selectedBatch.bestBefore);
      addDetail("MRP", `Rs. ${selectedBatch.mrp}`);

      if (selectedBatch.ingredientNote) {
        doc.setFont("helvetica", "italic");
        doc.setFontSize(7);
        const noteLines = doc.splitTextToSize(
          selectedBatch.ingredientNote.slice(0, 400),
          84
        );

        if (y + noteLines.length * 3.5 < 116) {
          doc.text(noteLines, 8, y + 2);
        }
      }

      doc.addImage(qrCode, "PNG", 36, 120, 28, 28);

      doc.setFont("helvetica", "normal");
      doc.setFontSize(7);
      doc.setTextColor(23, 61, 48);
      doc.text("Scan to view batch details", 50, 153, {
        align: "center",
      });

      doc.save(`${selectedBatch.batchNumber}-label.pdf`);
    } catch (error) {
      console.error("PDF generation failed:", error);
      alert("Unable to generate the label PDF. Please try again.");
    }
  };

  return (
    <SellerLayout>
      <div className="min-h-screen bg-[#FFF8E9] p-6">
        <div className="mx-auto max-w-7xl">
          <div className="mb-8">
            <p className="text-sm font-medium text-[#D96B32]">
              SELLER WORKSPACE
            </p>
            <h1 className="mt-2 text-3xl font-bold text-[#173D30]">
              Label Generation
            </h1>
            <p className="mt-2 text-gray-600">
              Review, approve and download your product label.
            </p>
          </div>

          <div className="grid gap-8 lg:grid-cols-2">
            <div className="rounded-xl border border-gray-200 bg-white p-6">
              <h2 className="mb-5 text-xl font-semibold text-[#173D30]">
                Select Batch
              </h2>

              <label className="mb-2 block text-sm font-medium text-gray-700">
                Choose a batch
              </label>

              <select
                value={selectedBatch.id}
                onChange={handleBatchChange}
                className="w-full rounded-lg border border-gray-300 bg-white p-3 outline-none focus:border-[#245C43]"
              >
                {sampleBatches.map((batch) => (
                  <option key={batch.id} value={batch.id}>
                    {batch.productName} — {batch.batchNumber}
                  </option>
                ))}
              </select>

              <div className="mt-6 rounded-lg bg-[#FFF8E9] p-4">
                <h3 className="font-semibold text-[#173D30]">
                  Selected Batch
                </h3>
                <p className="mt-2 text-sm text-gray-700">
                  Product: {selectedBatch.productName}
                </p>
                <p className="text-sm text-gray-700">
                  Batch Number: {selectedBatch.batchNumber}
                </p>
                <p className="text-sm text-gray-700">
                  Pack Size: {selectedBatch.packSize}
                </p>
                <p className="text-sm text-gray-700">
                  MRP: ₹{selectedBatch.mrp}
                </p>
              </div>

              <div className="mt-6 rounded-lg border border-gray-200 p-4">
                <h3 className="font-semibold text-[#173D30]">
                  Label Validation
                </h3>

                <p className="mt-3 text-sm">
                  FSSAI Status:{" "}
                  <span className={isFssaiValid ? "font-semibold text-green-700" : "font-semibold text-red-600"}>
                    {isFssaiValid ? "Valid" : "Not valid"}
                  </span>
                </p>

                {missingFields.length > 0 && (
                  <div className="mt-3 text-sm text-red-600">
                    <p className="font-medium">
                      Missing required information:
                    </p>
                    <ul className="mt-1 list-inside list-disc">
                      {missingFields.map((field) => (
                        <li key={field}>{field}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {!isFssaiValid && (
                  <p className="mt-2 text-sm text-red-600">
                    A valid FSSAI status and 14-digit number are required.
                  </p>
                )}

                {canApprove && (
                  <p className="mt-3 text-sm font-medium text-green-700">
                    All frontend validation checks passed.
                  </p>
                )}
              </div>

              <div className="mt-6">
                <label className="flex items-start gap-3 text-sm text-gray-700">
                  <input
                    type="checkbox"
                    checked={isApproved}
                    disabled={!canApprove}
                    onChange={(event) =>
                      setIsApproved(event.target.checked)
                    }
                    className="mt-1 h-4 w-4 accent-[#245C43]"
                  />
                  <span>
                    I have reviewed the label details and approve this label
                    for generation.
                  </span>
                </label>
              </div>

              <button
                type="button"
                onClick={handleDownloadPDF}
                disabled={!canApprove || !isApproved}
                className="mt-6 w-full rounded-lg bg-[#245C43] px-5 py-3 font-semibold text-white transition hover:bg-[#173D30] disabled:cursor-not-allowed disabled:bg-gray-400"
              >
                {isApproved ? "Download Approved Label PDF" : "Approve label to download"}
              </button>

              <p className="mt-4 text-xs text-gray-500">
                Demo validation only. The actual FSSAI status and approval
                must be connected to verified seller data before production.
              </p>
            </div>

            <div>
              <h2 className="mb-5 text-xl font-semibold text-[#173D30]">
                Label Preview
              </h2>
              <LabelPreview labelData={selectedBatch} />
            </div>
          </div>
        </div>
      </div>
    </SellerLayout>
  );
}

export default LabelGenerationPage;
