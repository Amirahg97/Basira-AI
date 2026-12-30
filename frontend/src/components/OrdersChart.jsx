import { ShoppingBag } from "lucide-react";
import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";

import "./AnalyticsCharts.css";
import {
  formatChartNumber,
  normalizeChartNumber,
} from "../utils/chartFormatting";

const ORDER_STATUSES = [
  { key: "completed", name: "مكتمل", color: "#548c78" },
  { key: "pending", name: "قيد الانتظار", color: "#c3a77f" },
  { key: "processing", name: "قيد المعالجة", color: "#8e78b3" },
  { key: "delayed", name: "متأخر", color: "#c57467" },
  { key: "cancelled", name: "ملغي", color: "#87969d" },
  { key: "returned", name: "مرتجع", color: "#77a6b3" },
  { key: "other", name: "أخرى", color: "#b6a7a0" },
];

function OrdersChart({ counts = {} }) {
  const data = ORDER_STATUSES.map((status) => ({
    ...status,
    value: Math.max(0, normalizeChartNumber(counts[status.key])),
  })).filter((status) => status.value > 0);
  const totalOrders = data.reduce((total, status) => total + status.value, 0);

  return (
    <section className="analytics-chart analytics-chart--orders" dir="rtl">
      <div className="analytics-chart__header">
        <div className="analytics-chart__heading">
          <span className="analytics-chart__icon analytics-chart__icon--sand">
            <ShoppingBag size={21} strokeWidth={1.9} />
          </span>

          <div>
            <h3>حالة الطلبات</h3>
            <p>توزيع الطلبات حسب حالتها الحالية</p>
          </div>
        </div>
      </div>

      {totalOrders > 0 ? (
        <>
          <div className="analytics-chart__donut" dir="ltr">
            <ResponsiveContainer width="100%" height={232}>
              <PieChart>
                <Pie
                  cornerRadius={7}
                  cx="50%"
                  cy="50%"
                  data={data}
                  dataKey="value"
                  innerRadius={64}
                  nameKey="name"
                  outerRadius={91}
                  paddingAngle={data.length > 1 ? 3 : 0}
                  stroke="#fffdfa"
                  strokeWidth={3}
                >
                  {data.map((status) => (
                    <Cell fill={status.color} key={status.key} />
                  ))}
                </Pie>

                <Tooltip
                  contentStyle={{
                    background: "#fffdfa",
                    border: "1px solid #e9dfd1",
                    borderRadius: "14px",
                    color: "#29424d",
                    direction: "rtl",
                  }}
                  formatter={(value) => [
                    formatChartNumber(value) + " طلب",
                    "العدد",
                  ]}
                />
              </PieChart>
            </ResponsiveContainer>

            <div className="analytics-chart__donut-center" dir="rtl">
              <strong>{formatChartNumber(totalOrders)}</strong>
              <span>إجمالي الطلبات</span>
            </div>
          </div>

          <div className="analytics-chart__legend">
            {data.map((status) => (
              <div className="analytics-chart__legend-item" key={status.key}>
                <span
                  className="analytics-chart__legend-dot"
                  style={{ background: status.color }}
                />
                <span>{status.name}</span>
                <strong>{formatChartNumber(status.value)}</strong>
              </div>
            ))}
          </div>
        </>
      ) : (
        <div className="analytics-chart__empty">
          لا توجد طلبات مسجلة حتى الآن.
        </div>
      )}
    </section>
  );
}

export default OrdersChart;
