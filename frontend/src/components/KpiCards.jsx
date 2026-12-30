import { motion } from "framer-motion";
import {
  CircleDollarSign,
  ReceiptText,
  PackageCheck,
  Warehouse,
} from "lucide-react";

import "./KpiCards.css";

function KpiCards({ result, dashboard = {} }) {
  if (!result) return null;

  const orders = result["ملخص الطلبات"];
  const sales = result["ملخص المبيعات"];
  const inventory = result["ملخص المخزون"];
  const metrics = dashboard.metrics || {};
  const formatCurrency = (value, fallback) => {
    if (typeof value !== "number") return fallback || "—";
    return `${new Intl.NumberFormat("en-US", {
      maximumFractionDigits: 2,
    }).format(value)} ريال`;
  };
  const inventoryRiskLabels = {
    High: "مرتفع",
    Low: "منخفض",
    "Not Available": "غير متاح",
  };

  const cards = [
    {
      title: "إجمالي المبيعات",
      value: formatCurrency(
        metrics.total_sales,
        sales?.["إجمالي المبيعات"],
      ),
      icon: CircleDollarSign,
      type: "number",
      className: "sales",
    },
    {
      title: "متوسط قيمة الطلب",
      value: formatCurrency(
        metrics.average_order_value,
        sales?.["متوسط قيمة الطلب"],
      ),
      icon: ReceiptText,
      type: "number",
      className: "average",
    },
    {
      title: "حالة الطلبات",
      value: orders?.["مستوى الخطورة"] || "—",
      icon: PackageCheck,
      type: "status",
      className: "orders",
    },
    {
      title: "حالة المخزون",
      value:
        inventoryRiskLabels[metrics.inventory_risk_level] ||
        inventory?.["مستوى الخطورة"] ||
        "—",
      icon: Warehouse,
      type: "status",
      className: "inventory",
    },
  ];

  const splitValue = (value) => {
    if (typeof value !== "string") {
      return {
        number: value,
        unit: "",
      };
    }

    const parts = value.trim().split(" ");

    return {
      number: parts[0],
      unit: parts.slice(1).join(" "),
    };
  };

  const getStatusClass = (value) => {
    if (value === "مرتفع") return "status-high";
    if (value === "متوسط") return "status-medium";
    if (value === "منخفض") return "status-low";

    return "status-default";
  };

  return (
    <div className="kpi-grid">
      {cards.map((card, index) => {
        const Icon = card.icon;
        const { number, unit } = splitValue(card.value);

        return (
          <motion.div
            key={card.title}
            className={`kpi-card kpi-card-${card.className}`}
            initial={{
              opacity: 0,
              y: 24,
            }}
            animate={{
              opacity: 1,
              y: 0,
            }}
            transition={{
              duration: 0.4,
              delay: index * 0.08,
              ease: "easeOut",
            }}
            whileHover={{
              y: -5,
            }}
          >
            <div className="kpi-card-top">
              <div className="kpi-icon">
                <Icon size={24} strokeWidth={1.9} />
              </div>

              <span className="kpi-label">{card.title}</span>
            </div>

            <div className="kpi-card-content">
              {card.type === "status" ? (
                <div
                  className={`kpi-status ${getStatusClass(card.value)}`}
                >
                  <span className="kpi-status-dot" />
                  <span>{card.value}</span>
                </div>
              ) : (
                <div className="kpi-number-wrapper">
                  <strong className="kpi-number">{number}</strong>

                  {unit && <span className="kpi-unit">{unit}</span>}
                </div>
              )}
            </div>

            <div className="kpi-card-decoration" />
          </motion.div>
        );
      })}
    </div>
  );
}

export default KpiCards;
