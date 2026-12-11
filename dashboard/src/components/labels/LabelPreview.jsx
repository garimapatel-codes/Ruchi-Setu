
import { useEffect, useState } from "react";
import QRCode from "qrcode";

function LabelPreview({ labelData }) {
  const {
    productName = "Homemade Mango Pickle",
    packSize = "250 g",
    foodType = "Veg",
    ingredients = "Mango, oil, salt, mustard seeds and spices",
    manufacturer = "Lakshmi Home Foods",
    manufacturerAddress = "Business address",
    fssaiNumber = "12345678901234",
    batchNumber = "RS-MP-261211-01",
    manufacturingDate = "11 Dec 2026",
    bestBefore = "11 Jun 2027",
    mrp = 150,
    ingredientNote = "Made with carefully selected ingredients.",
  } = labelData || {};

  const [qrCode, setQrCode] = useState("");
  const [qrError, setQrError] = useState("");

  useEffect(() => {
    let active = true;

    async function generateQR() {
      try {
        setQrError("");

        const batchUrl = `${window.location.origin}/batch/${encodeURIComponent(batchNumber)}`;

        const qr = await QRCode.toDataURL(batchUrl, {
          width: 180,
          margin: 1,
          errorCorrectionLevel: "H",
        });

        if (active) {
          setQrCode(qr);
        }
      } catch (error) {
        if (active) {
          setQrError("Unable to generate QR code.");
        }
      }
    }

    if (batchNumber) {
      generateQR();
    } else {
      setQrCode("");
    }

    return () => {
      active = false;
    };
  }, [batchNumber]);

  return (
    <div className="mx-auto w-full max-w-md rounded-xl border-2 border-gray-300 bg-[#FFF8E9] p-5 text-[#173D30] shadow-sm">
      <div className="border-b border-dashed border-[#173D30]/40 pb-3 text-center">
        <p className="text-xs font-bold tracking-[0.25em]">
          RUCHI SETU
        </p>

        <h2 className="mt-2 text-2xl font-bold">
          {productName}
        </h2>

        <p className="mt-1 text-sm">
          {packSize} | {foodType}
        </p>
      </div>

      <div className="space-y-3 py-4 text-sm">
        <div>
          <p className="font-semibold">Ingredients</p>
          <p>{ingredients}</p>
        </div>

        <div>
          <p className="font-semibold">Manufacturer</p>
          <p>{manufacturer}</p>
          <p>{manufacturerAddress}</p>
        </div>

        <div>
          <p className="font-semibold">
            FSSAI Licence/Registration No.
          </p>
          <p>{fssaiNumber}</p>
        </div>

        <div className="grid grid-cols-2 gap-3 border-y border-dashed border-[#173D30]/40 py-3">
          <div>
            <p className="font-semibold">Batch No.</p>
            <p>{batchNumber}</p>
          </div>

          <div>
            <p className="font-semibold">MRP</p>
            <p>₹{mrp} (Inclusive of all taxes)</p>
          </div>

          <div>
            <p className="font-semibold">Manufacturing Date</p>
            <p>{manufacturingDate}</p>
          </div>

          <div>
            <p className="font-semibold">Best Before</p>
            <p>{bestBefore}</p>
          </div>
        </div>

        <div>
          <p className="font-semibold">Ingredient Note</p>
          <p>{ingredientNote}</p>
        </div>
      </div>

      <div className="border-t border-dashed border-[#173D30]/40 pt-3 text-center">
        <p className="text-xs font-medium">
          Scan QR code for batch information
        </p>

        <div className="mt-2 flex justify-center">
          {qrCode ? (
            <img
              src={qrCode}
              alt={`QR code for batch ${batchNumber}`}
              className="h-28 w-28"
            />
          ) : (
            <div className="flex h-28 w-28 items-center justify-center border border-gray-300 bg-white text-xs text-gray-500">
              {qrError || "Generating QR..."}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default LabelPreview;
