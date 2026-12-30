import { Fragment } from "react";

// Keep multi-word Latin names (for example "Wireless Mouse" or
// "StorePilot AI") in one directional isolate so they do not appear reversed
// inside Arabic RTL sentences.
const LATIN_SEGMENT_PATTERN =
  /([A-Za-z][A-Za-z0-9._'’&+/#-]*(?:\s+(?:[A-Za-z][A-Za-z0-9._'’&+/#-]*|\d+(?:[.,]\d+)?))*)/g;
const LATIN_ONLY_PATTERN =
  /^[A-Za-z][A-Za-z0-9._'’&+/#-]*(?:\s+(?:[A-Za-z][A-Za-z0-9._'’&+/#-]*|\d+(?:[.,]\d+)?))*$/;

export function normalizeArabicPunctuation(value) {
  if (typeof value !== "string") return value;

  return value
    .replace(/\s+([،؛:.!?؟])/g, "$1")
    .replace(/([،؛:!?؟]|\.(?!\d))(?=[^\s])/g, "$1 ")
    .replace(/\s{2,}/g, " ")
    .trim();
}

export function renderMixedDirectionText(value) {
  const normalized = normalizeArabicPunctuation(value);

  if (typeof normalized !== "string") return normalized;

  return normalized
    .split(LATIN_SEGMENT_PATTERN)
    .filter(Boolean)
    .map((segment, index) =>
      LATIN_ONLY_PATTERN.test(segment) ? (
        <bdi key={`${segment}-${index}`} dir="ltr">
          {segment}
        </bdi>
      ) : (
        <Fragment key={`${segment}-${index}`}>
          {segment}
        </Fragment>
      ),
    );
}

function comparableText(value) {
  if (Array.isArray(value)) {
    return value.map(comparableText).join(" ");
  }

  if (value && typeof value === "object") {
    return Object.values(value).map(comparableText).join(" ");
  }

  return normalizeArabicPunctuation(String(value ?? ""));
}

export function removeDuplicatedDetails(summary, details = {}) {
  const normalizedSummary = comparableText(summary);
  const safeDetails =
    details && typeof details === "object" && !Array.isArray(details)
      ? details
      : {};

  return Object.fromEntries(
    Object.entries(safeDetails).filter(([, value]) => {
      const normalizedValue = comparableText(value);

      return normalizedValue && normalizedValue !== normalizedSummary;
    }),
  );
}
