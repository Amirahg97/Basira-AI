import {
  Brain,
  CheckCircle2,
  CircleAlert,
  PackageSearch,
  TrendingUp,
} from "lucide-react";
import { motion } from "framer-motion";

import "./AIResponse.css";
import {
  removeDuplicatedDetails,
  renderMixedDirectionText,
} from "../utils/arabicFormatting";
import {
  collectStrings,
  deduplicateStrings,
  displayLabel,
  formatPriority,
  hasDisplayValue,
  isRecord,
} from "../utils/responseFormatting";
import SafeValue from "./SafeValue";

const CATEGORY_ICONS = {
  orders: CircleAlert,
  sales: TrendingUp,
  inventory: PackageSearch,
};

const PRIORITY_TONES = {
  حرجة: "critical",
  مرتفعة: "high",
  متوسطة: "medium",
  منخفضة: "low",
};

function FindingCard({ label, value }) {
  const priority = hasDisplayValue(value.priority)
    ? formatPriority(value.priority)
    : null;
  const fields = Object.entries(value).filter(
    ([key, fieldValue]) =>
      key !== "title" &&
      key !== "priority" &&
      hasDisplayValue(fieldValue),
  );

  return (
    <article className="ai-response__detail ai-response__finding" dir="rtl">
      <div className="ai-response__finding-header">
        <div className="ai-response__finding-heading">
          <span className="ai-response__finding-number">{label}</span>
          <h3>{renderMixedDirectionText(value.title)}</h3>
        </div>

        {priority && (
          <span
            className={
              "ai-response__priority ai-response__priority--" +
              (PRIORITY_TONES[priority] || "default")
            }
          >
            <span>الأولوية</span>
            <strong>{priority}</strong>
          </span>
        )}
      </div>

      <div className="ai-response__finding-fields">
        {fields.map(([key, fieldValue]) => (
          <div
            key={label + "-" + key}
            className={
              "ai-response__finding-field" +
              (key === "recommended_action"
                ? " ai-response__finding-action"
                : "")
            }
          >
            <strong>{displayLabel(key)}</strong>
            <SafeValue
              value={fieldValue}
              path={label + "-" + key}
              fieldKey={key}
            />
          </div>
        ))}
      </div>
    </article>
  );
}

function AIResponse({ data }) {
  if (!data || typeof data !== "object") return null;

  const riskColors = {
    مرتفع: "#b44b43",
    متوسط: "#9a6c27",
    منخفض: "#3b8065",
  };
  const CategoryIcon = CATEGORY_ICONS[data.category] || Brain;
  const visibleDetails = removeDuplicatedDetails(data.summary, data.details);
  const isManagement = data.category === "management";
  const recommendations = deduplicateStrings(
    data.recommendations,
    collectStrings(visibleDetails),
  );

  return (
    <motion.section
      className="ai-response"
      dir="rtl"
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
    >
      <div className="ai-response__header">
        <div className="ai-response__icon">
          <CategoryIcon size={25} strokeWidth={1.9} />
        </div>

        <div>
          <h2>{data.title}</h2>

          {data.risk_level && (
            <p
              className="ai-response__risk"
              style={{
                color: riskColors[data.risk_level] || "var(--sp-primary)",
              }}
            >
              مستوى الخطورة: {data.risk_level}
            </p>
          )}
        </div>
      </div>

      <div className="ai-response__summary">
        {renderMixedDirectionText(data.summary)}
      </div>

      {visibleDetails &&
        typeof visibleDetails === "object" &&
        Object.keys(visibleDetails).length > 0 && (
          <div
            className={
              "ai-response__details" +
              (isManagement ? " ai-response__details--management" : "")
            }
          >
            {Object.entries(visibleDetails).map(([key, value]) =>
              isRecord(value) && typeof value.title === "string" ? (
                <FindingCard key={key} label={key} value={value} />
              ) : (
                <article key={key} className="ai-response__detail" dir="rtl">
                  <h3 className="ai-response__detail-title">
                    {displayLabel(key)}
                  </h3>
                  <div className="ai-response__detail-content">
                    <SafeValue value={value} path={key} />
                  </div>
                </article>
              ),
            )}
          </div>
        )}

      {recommendations.length > 0 && (
        <div className="ai-response__recommendations">
          <h3>التوصيات</h3>

          <div className="ai-response__recommendation-list">
            {recommendations.map((recommendation, index) => (
              <div
                key={recommendation + "-" + index}
                className="ai-response__recommendation"
              >
                <CheckCircle2 size={19} strokeWidth={2} />
                <SafeValue
                  value={recommendation}
                  path={"recommendation-" + index}
                />
              </div>
            ))}
          </div>
        </div>
      )}
    </motion.section>
  );
}

export default AIResponse;
