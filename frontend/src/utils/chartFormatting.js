const numberFormatter = new Intl.NumberFormat("en-US", {
  maximumFractionDigits: 2,
});

export function normalizeChartNumber(value) {
  if (typeof value === "number") {
    return Number.isFinite(value) ? value : 0;
  }

  if (typeof value !== "string") return 0;

  const normalized = value.replaceAll(",", "").replace(/[^\d.-]/g, "");
  const number = Number(normalized);

  return normalized && Number.isFinite(number) ? number : 0;
}

export function formatChartNumber(value) {
  return numberFormatter.format(normalizeChartNumber(value));
}

export function formatChartCurrency(value) {
  return formatChartNumber(value) + " ريال";
}
