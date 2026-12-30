import "./Dashboard.css";

import KpiCards from "./KpiCards";
import SalesChart from "./SalesChart";
import OrdersChart from "./OrdersChart";
import AIInsight from "./AIInsight";
import RecommendationList from "./RecommendationList";
import { renderMixedDirectionText } from "../utils/arabicFormatting";

function Dashboard({ data }) {
  if (!data) return null;
  const dashboard = data.dashboard || {};

  return (
    <div className="dashboard">
      <KpiCards result={data} dashboard={dashboard} />

      <AIInsight result={data} dashboard={dashboard} />

      <div className="dashboard-summary-grid">
        {data["ملخص الطلبات"] && (
          <div className="dashboard-card">
            <div className="dashboard-card-header">
              <div className="dashboard-card-icon">📦</div>
              <h3>الطلبات</h3>
            </div>

            <div className="dashboard-metric">
              <span>مستوى الخطورة</span>
              <strong>{data["ملخص الطلبات"]["مستوى الخطورة"]}</strong>
            </div>

            <p className="dashboard-description">
              {renderMixedDirectionText(data["ملخص الطلبات"]["الملخص"])}
            </p>
          </div>
        )}

        {data["ملخص المبيعات"] && (
          <div className="dashboard-card">
            <div className="dashboard-card-header">
              <div className="dashboard-card-icon">💰</div>
              <h3>المبيعات</h3>
            </div>

            <div className="dashboard-metric">
              <span>إجمالي المبيعات</span>
              <strong>{data["ملخص المبيعات"]["إجمالي المبيعات"]}</strong>
            </div>

            <div className="dashboard-metric">
              <span>متوسط قيمة الطلب</span>
              <strong>{data["ملخص المبيعات"]["متوسط قيمة الطلب"]}</strong>
            </div>

            <div className="dashboard-metric">
              <span>أعلى طلب</span>
              <strong>{data["ملخص المبيعات"]["أعلى طلب"]}</strong>
            </div>
          </div>
        )}

        {data["ملخص المخزون"] && (
          <div className="dashboard-card">
            <div className="dashboard-card-header">
              <div className="dashboard-card-icon">📊</div>
              <h3>المخزون</h3>
            </div>

            <div className="dashboard-metric">
              <span>مستوى الخطورة</span>
              <strong>{data["ملخص المخزون"]["مستوى الخطورة"]}</strong>
            </div>

            <p className="dashboard-description">
              {renderMixedDirectionText(data["ملخص المخزون"]["الملخص"])}
            </p>

            <div className="dashboard-metric">
              <span>المنتج الأكثر مبيعًا</span>
              <strong>
                <bdi dir="auto">
                  {data["ملخص المخزون"]["المنتج الأكثر مبيعًا"]}
                </bdi>
              </strong>
            </div>
          </div>
        )}
      </div>

      <RecommendationList
        recommendations={
          dashboard.recommendations || data["أهم التوصيات"]
        }
      />

      <div className="dashboard-charts-grid">
        <SalesChart result={data} />
        <OrdersChart counts={dashboard.order_status_counts} />
      </div>
    </div>
  );
}

export default Dashboard;
