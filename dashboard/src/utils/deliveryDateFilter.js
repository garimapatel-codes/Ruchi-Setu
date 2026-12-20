const ISO_DATE_RE = /^(\d{4})-(\d{2})-(\d{2})$/;

export function isValidIsoDate(value) {
  if (typeof value !== "string") return false;
  const match = ISO_DATE_RE.exec(value);
  if (!match) return false;
  const year = Number(match[1]);
  const month = Number(match[2]);
  const day = Number(match[3]);
  const utc = new Date(Date.UTC(year, month - 1, day));
  return (
    utc.getUTCFullYear() === year &&
    utc.getUTCMonth() === month - 1 &&
    utc.getUTCDate() === day
  );
}

export function addDaysIso(isoDate, days) {
  if (!isValidIsoDate(isoDate)) return "";
  const [year, month, day] = isoDate.split("-").map(Number);
  const utc = new Date(Date.UTC(year, month - 1, day + days));
  const y = String(utc.getUTCFullYear()).padStart(4, "0");
  const m = String(utc.getUTCMonth() + 1).padStart(2, "0");
  const d = String(utc.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function validateDateRange(dateFrom, dateTo) {
  if (dateFrom && !isValidIsoDate(dateFrom)) {
    return { valid: false, error: "Please enter a valid Delivery from date." };
  }
  if (dateTo && !isValidIsoDate(dateTo)) {
    return { valid: false, error: "Please enter a valid Delivery to date." };
  }
  if (dateFrom && dateTo && dateTo <= dateFrom) {
    return {
      valid: false,
      error: "Delivery to must be later than Delivery from.",
    };
  }
  return { valid: true, error: "" };
}

export function resolveDeliveryDateChange({
  currentFrom,
  currentTo,
  nextFrom,
  nextTo,
  source,
}) {
  if (source === "from") {
    const dateFrom = nextFrom ?? "";
    if (
      dateFrom &&
      currentTo &&
      (!isValidIsoDate(dateFrom) || currentTo <= dateFrom)
    ) {
      return {
        dateFrom,
        dateTo: "",
        notice:
          "Delivery to was cleared because it must be later than Delivery from. Please select a new Delivery to date.",
      };
    }
    return {
      dateFrom,
      dateTo: currentTo,
      notice: "",
    };
  }

  return {
    dateFrom: currentFrom,
    dateTo: nextTo ?? "",
    notice: "",
  };
}

export function buildDateRangeQuery(dateFrom, dateTo) {
  const params = new URLSearchParams();
  if (dateFrom) params.set("from", dateFrom);
  if (dateTo) params.set("to", dateTo);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}
