import { CheckCircle2, Lightbulb } from "lucide-react";
import { motion } from "framer-motion";
import { renderMixedDirectionText } from "../utils/arabicFormatting";

function RecommendationList({ recommendations }) {
  if (!Array.isArray(recommendations) || recommendations.length === 0) {
    return null;
  }

  return (
    <section
      dir="rtl"
      style={{
        marginTop: "24px",
        padding: "24px",
        borderRadius: "20px",
        background: "var(--sp-surface)",
        border: "1px solid var(--sp-sand-border)",
        boxShadow: "0 10px 28px var(--sp-shadow)",
        textAlign: "right",
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "12px",
          marginBottom: "18px",
        }}
      >
        <div
          style={{
            width: "44px",
            height: "44px",
            display: "grid",
            placeItems: "center",
            borderRadius: "14px",
            background: "var(--sp-primary-soft)",
            color: "var(--sp-primary)",
            flexShrink: 0,
          }}
        >
          <Lightbulb size={23} strokeWidth={1.9} />
        </div>

        <div style={{ minWidth: 0 }}>
          <h3
            style={{
              margin: 0,
              color: "var(--sp-text)",
              fontSize: "21px",
            }}
          >
            أهم التوصيات
          </h3>

          <p
            style={{
              margin: "5px 0 0",
              color: "var(--sp-muted)",
              fontSize: "14px",
            }}
          >
            خطوات مقترحة لتحسين أداء المتجر
          </p>
        </div>
      </div>

      <div
        style={{
          display: "grid",
          gap: "12px",
        }}
      >
        {recommendations.map((recommendation, index) => {
          const isText = typeof recommendation === "string";
          const title = isText ? "" : recommendation?.title;
          const description = isText
            ? recommendation
            : recommendation?.description;

          return (
            <motion.div
              key={`${title || description || "recommendation"}-${index}`}
              initial={{
                opacity: 0,
                y: 14,
              }}
              animate={{
                opacity: 1,
                y: 0,
              }}
              transition={{
                duration: 0.4,
                delay: index * 0.08,
              }}
              style={{
                display: "flex",
                alignItems: "flex-start",
                gap: "12px",
                padding: "14px 16px",
                borderRadius: "14px",
                background: "var(--sp-sand-soft)",
                border: "1px solid var(--sp-sand-border)",
                textAlign: "right",
              }}
            >
              <CheckCircle2
                size={20}
                strokeWidth={2}
                style={{
                  color: "var(--sp-primary)",
                  marginTop: "2px",
                  flexShrink: 0,
                }}
              />

              <div
                style={{
                  minWidth: 0,
                  flex: 1,
                  color: "var(--sp-muted)",
                  lineHeight: "1.9",
                  fontSize: "15px",
                  overflowWrap: "anywhere",
                }}
              >
                {title && (
                  <strong
                    style={{
                      display: "block",
                      marginBottom: description ? "3px" : 0,
                      color: "var(--sp-text)",
                    }}
                  >
                    {renderMixedDirectionText(title)}
                  </strong>
                )}

                {description && (
                  <p
                    style={{
                      margin: 0,
                      direction: "rtl",
                      unicodeBidi: "plaintext",
                    }}
                  >
                    {renderMixedDirectionText(description)}
                  </p>
                )}
              </div>
            </motion.div>
          );
        })}
      </div>
    </section>
  );
}

export default RecommendationList;
