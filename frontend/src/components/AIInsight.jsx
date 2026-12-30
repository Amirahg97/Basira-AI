import {
  Brain,
  CircleAlert,
  PackageSearch,
  TrendingUp,
  Sparkles,
  CheckCircle2,
} from "lucide-react";
import { motion } from "framer-motion";
import "./AIInsight.css";
import { BRAND_NAME } from "../branding";
import { renderMixedDirectionText } from "../utils/arabicFormatting";

function AIInsight({ result, dashboard = {} }) {
  if (!result) return null;

  const orders = result["ملخص الطلبات"];
  const inventory = result["ملخص المخزون"];
  const sales = result["ملخص المبيعات"];
  const metrics = dashboard.metrics || {};
  const inventoryData = dashboard.inventory || {};
  const statusCounts = dashboard.order_status_counts || {};
  const recommendations = dashboard.recommendations || [];

  const ordersSummary =
    orders?.["الملخص"] ||
    orders?.["التوصية"] ||
    "لا توجد ملاحظات مهمة على الطلبات حاليًا.";

  const legacyBestProduct =
    inventory?.["المنتج الأكثر مبيعًا"] ||
    inventory?.["المنتج الأعلى مبيعًا"];
  const bestProduct =
    metrics.best_selling_product?.name || legacyBestProduct;

  const inventorySummary =
    inventoryData.available === false
      ? "لا توجد بيانات منتجات كافية لتحليل أداء المخزون حاليًا."
      : inventory?.["الملخص"] ||
        (bestProduct
          ? `${bestProduct} هو المنتج الأفضل أداءً.`
          : "لا توجد بيانات منتجات كافية لتحليل أداء المخزون حاليًا.");

  const formatCurrency = (value) =>
    `${new Intl.NumberFormat("en-US", {
      maximumFractionDigits: 2,
    }).format(value)} ريال`;
  const totalSales =
    typeof metrics.total_sales === "number"
      ? formatCurrency(metrics.total_sales)
      : sales?.["إجمالي المبيعات"];
  const averageOrder =
    typeof metrics.average_order_value === "number"
      ? formatCurrency(metrics.average_order_value)
      : sales?.["متوسط قيمة الطلب"];

  const salesSummary =
    totalSales && averageOrder
      ? `بلغ إجمالي المبيعات ${totalSales}، بينما بلغ متوسط قيمة الطلب ${averageOrder}.`
      : totalSales
        ? `بلغ إجمالي المبيعات الحالي ${totalSales}.`
        : "لا تتوفر بيانات مبيعات كافية لإجراء التحليل.";

  const points = [
    {
      id: "orders",
      icon: CircleAlert,
      title: "الطلبات",
      text: ordersSummary,
      className: "ai-insight-item--orders",
    },
    {
      id: "inventory",
      icon: PackageSearch,
      title: "المخزون",
      text: inventorySummary,
      className: "ai-insight-item--inventory",
    },
    {
      id: "sales",
      icon: TrendingUp,
      title: "المبيعات",
      text: salesSummary,
      className: "ai-insight-item--sales",
    },
  ];

  const delayedCount = Number(statusCounts.delayed) || 0;
  const topRecommendation = recommendations[0];
  const priorityText =
    topRecommendation?.description ||
    (delayedCount > 0
      ? "متابعة الطلبات المتأخرة والتواصل مع العملاء لتحديث حالة الشحن."
      : inventoryData.available === false
        ? "متابعة مؤشرات الطلبات والمبيعات، وإضافة بيانات المنتجات لتحليل المخزون."
        : bestProduct
          ? `متابعة مخزون ${bestProduct} والمحافظة على توفره لتلبية الطلب المتوقع.`
          : "متابعة مؤشرات المبيعات والطلبات بصورة دورية.");

  return (
    <motion.section
      className="ai-insight"
      initial={{ opacity: 0, y: 22 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      dir="rtl"
    >
      <div className="ai-insight-header">
        <div className="ai-insight-heading">
          <div className="ai-insight-main-icon">
            <Brain size={27} strokeWidth={1.9} />
          </div>

          <div className="ai-insight-heading-text">
            <h2>{"نظرة " + BRAND_NAME}</h2>
            <p>تحليل سريع لأهم مؤشرات متجرك اليوم</p>
          </div>
        </div>

        <div className="ai-insight-badge">
          <Sparkles size={16} strokeWidth={2} />
          <span>تحليل ذكي</span>
        </div>
      </div>

      <div className="ai-insight-list">
        {points.map((point, index) => {
          const Icon = point.icon;

          return (
            <motion.article
              key={point.id}
              className={`ai-insight-item ${point.className}`}
              initial={{ opacity: 0, x: 18 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{
                duration: 0.35,
                delay: index * 0.1,
              }}
            >
              <div className="ai-insight-item-icon">
                <Icon size={22} strokeWidth={1.9} />
              </div>

              <div className="ai-insight-item-content">
                <h3>{point.title}</h3>
                <p>{renderMixedDirectionText(point.text)}</p>
              </div>
            </motion.article>
          );
        })}
      </div>

      <motion.div
        className="ai-insight-priority"
        initial={{ opacity: 0, scale: 0.98 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{
          duration: 0.35,
          delay: 0.3,
        }}
      >
        <div className="ai-insight-priority-icon">
          <Sparkles size={23} strokeWidth={2} />
        </div>

        <div className="ai-insight-priority-content">
          <div className="ai-insight-priority-title">
            <h3>الأولوية اليوم</h3>

            <span>
              <CheckCircle2 size={14} />
              إجراء مقترح
            </span>
          </div>

          <p>{renderMixedDirectionText(priorityText)}</p>
        </div>
      </motion.div>
    </motion.section>
  );
}

export default AIInsight;
