import React, { useEffect, useState } from "react";
import { BarChart3 } from "lucide-react";
import { apiRequest } from "../api/client";
import type { AnalyticsOverview } from "../types";

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<AnalyticsOverview | null>(null);

  useEffect(() => {
    apiRequest<AnalyticsOverview>("/analytics/overview", {}, true).then(setData);
  }, []);

  if (!data) return <div className="card">Loading Kitchen Analytics...</div>;

  const catEntries = Object.entries(data.pantry_overview.by_category);
  const maxCat = Math.max(1, ...catEntries.map(([, v]) => v));

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Kitchen Analytics</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Real tracked household pantry, grocery spend, meal history, and waste metrics.
        </p>
      </div>

      <div className="alert alert-info">
        <BarChart3 size={16} />
        <span>{data.data_transparency_note}</span>
      </div>

      <div className="grid grid-4">
        <div className="card">
          <div className="label">Pantry Valuation (Est.)</div>
          <div style={{ fontSize: 24, fontWeight: 700 }}>₹{data.pantry_overview.estimated_inventory_value_inr}</div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>{data.pantry_overview.total_items} items tracked</div>
        </div>
        <div className="card">
          <div className="label">Monthly Grocery Spend</div>
          <div style={{ fontSize: 24, fontWeight: 700 }}>₹{data.monthly_grocery_spend.tracked_spend_inr}</div>
          <div className="progress-track" style={{ marginTop: 8 }}>
            <div className="progress-fill" style={{ width: `${Math.min(100, data.monthly_grocery_spend.budget_utilization_pct)}%` }} />
          </div>
        </div>
        <div className="card">
          <div className="label">Est. Home Cooking Savings</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "var(--forest-700)" }}>
            ₹{data.estimated_savings.estimated_home_cooking_savings_inr}
          </div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            {data.estimated_savings.cooked_meals_counted} cooked meal(s) (estimate)
          </div>
        </div>
        <div className="card">
          <div className="label">Avg Meal Nutrition (Est.)</div>
          <div style={{ fontSize: 24, fontWeight: 700 }}>{data.nutrition_summary.avg_calories_per_serving} kcal</div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            {data.nutrition_summary.avg_protein_g_per_serving}g protein / serving
          </div>
        </div>
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ fontSize: 18, marginBottom: 12 }}>Pantry Breakdown by Category</h3>
          {catEntries.length === 0 ? (
            <p style={{ color: "var(--text-muted)" }}>No pantry items yet.</p>
          ) : (
            <div className="grid" style={{ gap: 10 }}>
              {catEntries.map(([cat, count]) => (
                <div key={cat}>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 4 }}>
                    <span>{cat.replace("_", " ")}</span>
                    <strong>{count}</strong>
                  </div>
                  <div className="progress-track">
                    <div className="progress-fill" style={{ width: `${(count / maxCat) * 100}%` }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <h3 style={{ fontSize: 18, marginBottom: 12 }}>Frequently Used Ingredients</h3>
          {data.frequently_used_ingredients.length === 0 ? (
            <p style={{ color: "var(--text-muted)" }}>Consume ingredients while cooking to see usage trends.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6, fontSize: 13.5 }}>
              {data.frequently_used_ingredients.map((item) => (
                <li key={item.item_name}>
                  <strong>{item.item_name}</strong> — {item.consume_events} cooking use(s)
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
};
