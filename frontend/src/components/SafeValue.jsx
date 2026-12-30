import { renderMixedDirectionText } from "../utils/arabicFormatting";
import {
  displayLabel,
  formatStructuredValue,
  hasDisplayValue,
  isRecord,
} from "../utils/responseFormatting";

function SafeValue({ value, path = "value", fieldKey = "" }) {
  if (Array.isArray(value)) {
    if (value.length === 0) return <span>—</span>;

    return (
      <ul style={{ margin: 0, paddingInlineStart: "22px" }}>
        {value.filter(hasDisplayValue).map((item, index) => (
          <li key={`${path}-${index}`} style={{ marginBottom: "5px" }}>
            <SafeValue value={item} path={`${path}-${index}`} />
          </li>
        ))}
      </ul>
    );
  }

  if (isRecord(value)) {
    const entries = Object.entries(value).filter(([, child]) =>
      hasDisplayValue(child)
    );
    if (entries.length === 0) return <span>—</span>;

    return (
      <div style={{ display: "grid", gap: "7px" }}>
        {entries.map(([key, child]) => (
          <div key={`${path}-${key}`}>
            <strong>{displayLabel(key)}: </strong>
            <SafeValue
              value={child}
              path={`${path}-${key}`}
              fieldKey={key}
            />
          </div>
        ))}
      </div>
    );
  }

  return (
    <span>{renderMixedDirectionText(formatStructuredValue(value, fieldKey))}</span>
  );
}

export default SafeValue;
