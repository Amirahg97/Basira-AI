import { TrendingUp } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import "./AnalyticsCharts.css";
import {
  formatChartCurrency,
  formatChartNumber,
  normalizeChartNumber,
} from "../utils/chartFormatting";

function SalesChart({ result }) {
  const summary = result?.["ملخص المبيعات"];
  if (!summary) return null;

  const metrics = result.dashboard?.metrics || {};
  const sales = normalizeChartNumber(
    typeof metrics.total_sales === "number"
      ? metrics.total_sales
      : summary["إجمالي المبيعات"],
  );
  const average = normalizeChartNumber(
    typeof metrics.average_order_value === "number"
      ? metrics.average_order_value
      : summary["متوسط قيمة الطلب"],
  );
  const data = [
    {
      name: "إجمالي المبيعات",
      value: sales,
      color: "#397f98",
    },
    {
      name: "متوسط قيمة الطلب",
      value: average,
      color: "#c3a77f",
    },
  ];

  return (
    <section className="analytics-chart analytics-chart--sales" dir="rtl">
      <div className="analytics-chart__header">
        <div className="analytics-chart__heading">
          <span className="analytics-chart__icon">
            <TrendingUp size={21} strokeWidth={1.9} />
          </span>

          <div>
            <h3>تحليل المبيعات</h3>
            <p>مقارنة المؤشرات المالية لمتجرك</p>
          </div>
        </div>
      </div>

      <div className="analytics-chart__highlights">
        <div className="analytics-chart__highlight">
          <span>إجمالي المبيعات</span>
          <strong>{formatChartCurrency(sales)}</strong>
        </div>

        <div className="analytics-chart__highlight analytics-chart__highlight--sand">
          <span>متوسط قيمة الطلب</span>
          <strong>{formatChartCurrency(average)}</strong>
        </div>
      </div>

      <div className="analytics-chart__plot" dir="ltr">
        <ResponsiveContainer width="100%" height={250}>
          <BarChart
            data={data}
            margin={{
              top: 24,
              right: 14,
              left: 8,
              bottom: 12,
            }}
          >
            <CartesianGrid
              stroke="#eae4da"
              strokeDasharray="4 6"
              vertical={false}
            />

            <XAxis
              axisLine={false}
              dataKey="name"
              height={48}
              interval={0}
              tick={{ fill: "#697983", fontSize: 11 }}
              tickLine={false}
              tickMargin={12}
            />

            <YAxis
              axisLine={false}
              tick={{ fill: "#697983", fontSize: 11 }}
              tickCount={5}
              tickFormatter={formatChartNumber}
              tickLine={false}
              tickMargin={10}
              width={62}
            />

            <Tooltip
              contentStyle={{
                background: "#fffdfa",
                border: "1px solid #e9dfd1",
                borderRadius: "14px",
                color: "#29424d",
                direction: "rtl",
              }}
              cursor={{ fill: "rgba(57, 127, 152, 0.06)" }}
              formatter={(value) => [formatChartCurrency(value), "القيمة"]}
            />

            <Bar dataKey="value" maxBarSize={76} radius={[9, 9, 0, 0]}>
              {data.map((entry) => (
                <Cell fill={entry.color} key={entry.name} />
              ))}

              <LabelList
                dataKey="value"
                fill="#53646c"
                fontSize={11}
                formatter={formatChartNumber}
                position="top"
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}

export default SalesChart;
