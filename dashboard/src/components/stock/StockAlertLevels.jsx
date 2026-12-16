import { useEffect, useState } from "react";
import { api } from "../../api";

// Low-stock levels per pack. The bot warns the seller (on Telegram / WhatsApp)
// once when a pack's sellable stock falls below its level.
export default function StockAlertLevels({ refreshKey, alert }) {
  const [rows, setRows] = useState([]);
  const [drafts, setDrafts] = useState({});
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    api("/api/stock/levels")
      .then((list) => {
        setRows(list);
        setDrafts(Object.fromEntries(list.map((r) => [r.pack_size_id, String(r.alert_below)])));
      })
      .catch((err) => setError(err.message));

  useEffect(() => {
    load();
  }, [refreshKey]);

  const save = (row) => {
    const value = Number(drafts[row.pack_size_id]);
    if (!Number.isInteger(value) || value < 0) {
      setError("Enter a whole number of 0 or more.");
      return;
    }
    setError("");
    api(`/api/stock/levels/${row.pack_size_id}`, {
      method: "PUT",
      body: { alert_below: value },
    })
      .then((res) => {
        setMessage(
          res.low_stock_alert ||
            `Saved: you'll be warned when ${row.product} ${row.pack} goes below ${value}.`
        );
        return load();
      })
      .catch((err) => setError(err.message));
  };

  const shown = alert || message;
  const lowCount = rows.filter((r) => r.low).length;

  return (
    <section className="mt-8 rounded-xl border border-[#EAE4D8] bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-xl font-bold text-[#173D30]">Low-Stock Alerts</h2>
        <p className="text-sm text-gray-500">
          {lowCount
            ? `${lowCount} pack${lowCount === 1 ? "" : "s"} below the alert level`
            : "Every pack is above its alert level"}
        </p>
      </div>
      <p className="mt-1 text-sm text-gray-500">
        The assistant warns you on Telegram / WhatsApp when a pack drops below its level. Only
        stock before its best-before date counts.
      </p>

      {shown && (
        <p className="mt-4 whitespace-pre-line rounded-lg bg-orange-50 px-4 py-3 text-sm text-[#7A3A12]">
          {shown}
        </p>
      )}
      {error && <p className="mt-4 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

      <div className="mt-5 overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-gray-500">
            <tr>
              <th className="py-2 pr-4 font-medium">Product &amp; Pack</th>
              <th className="py-2 pr-4 font-medium">Sellable</th>
              <th className="py-2 pr-4 font-medium">Alert Below</th>
              <th className="py-2 font-medium"></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.pack_size_id} className="border-t border-[#F1ECE3]">
                <td className="py-3 pr-4 font-medium text-[#173D30]">
                  {row.product} · {row.pack}
                </td>
                <td className={`py-3 pr-4 font-semibold ${row.low ? "text-[#D96B32]" : "text-[#245C43]"}`}>
                  {row.sellable}
                  {row.low ? " ⚠️ low" : ""}
                  {row.expired ? (
                    <span className="ml-2 text-xs font-normal text-gray-500">
                      (+{row.expired} past best-before)
                    </span>
                  ) : null}
                </td>
                <td className="py-3 pr-4">
                  <input
                    type="number"
                    min="0"
                    aria-label={`Alert level for ${row.product} ${row.pack}`}
                    value={drafts[row.pack_size_id] ?? ""}
                    onChange={(e) => setDrafts({ ...drafts, [row.pack_size_id]: e.target.value })}
                    className="w-24 rounded-lg border border-gray-300 px-3 py-2"
                  />
                </td>
                <td className="py-3">
                  <button
                    type="button"
                    onClick={() => save(row)}
                    className="rounded-lg bg-[#245C43] px-4 py-2 font-semibold text-white hover:bg-[#1B4835]"
                  >
                    Save
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
