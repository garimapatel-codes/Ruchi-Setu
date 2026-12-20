import { addDaysIso, validateDateRange } from "../utils/deliveryDateFilter";

export default function DeliveryDateFilter({
  dateFrom,
  dateTo,
  notice,
  onChange,
  onClear,
  idPrefix = "delivery",
}) {
  const validation = validateDateRange(dateFrom, dateTo);
  const minDateTo = dateFrom ? addDaysIso(dateFrom, 1) : "";
  const fromId = `${idPrefix}-date-from`;
  const toId = `${idPrefix}-date-to`;

  return (
    <div className="rounded-xl border border-[#EAE4D8] bg-white p-4">
      <h2 className="text-sm font-semibold text-[#173D30]">
        Filter order by date
      </h2>

      <div className="mt-3 flex flex-wrap items-end gap-4">
        <div>
          <label
            htmlFor={fromId}
            className="block text-xs font-medium text-gray-600"
          >
            Delivery from
          </label>
          <input
            id={fromId}
            type="date"
            value={dateFrom}
            onChange={(e) =>
              onChange({ nextFrom: e.target.value, source: "from" })
            }
            className="mt-1 rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
          />
        </div>

        <div>
          <label
            htmlFor={toId}
            className="block text-xs font-medium text-gray-600"
          >
            Delivery to
          </label>
          <input
            id={toId}
            type="date"
            value={dateTo}
            min={minDateTo || undefined}
            onChange={(e) =>
              onChange({ nextTo: e.target.value, source: "to" })
            }
            aria-invalid={!validation.valid}
            className="mt-1 rounded-lg border border-gray-300 px-3 py-2 text-sm outline-none focus:border-[#245C43]"
          />
        </div>

        <button
          type="button"
          onClick={onClear}
          className="rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700 hover:bg-gray-50"
        >
          Clear
        </button>
      </div>

      {!validation.valid && (
        <p role="alert" className="mt-2 text-xs font-medium text-red-700">
          {validation.error}
        </p>
      )}

      {validation.valid && notice && (
        <p role="status" className="mt-2 text-xs font-medium text-amber-700">
          {notice}
        </p>
      )}
    </div>
  );
}
