import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertTriangle, ArrowRight, Cpu, Leaf, Package, ShoppingCart, Sparkles } from "lucide-react";
import { apiRequest } from "../api/client";
import { AmmuAvatar } from "../components/Brand";
import { useAuth } from "../context/AuthContext";
import type { AnalyticsOverview, DecisionResponse } from "../types";

export const DashboardPage: React.FC = () => {
  const { activeHousehold } = useAuth();
  const navigate = useNavigate();
  const [twin, setTwin] = useState<any>(null);
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [decision, setDecision] = useState<DecisionResponse | null>(null);
  const [ammuPrompt, setAmmuPrompt] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!activeHousehold) return;
    let mounted = true;
    setLoading(true);
    setError("");

    Promise.all([
      apiRequest<any>(`/households/${activeHousehold.id}/kitchen-twin`),
      apiRequest<AnalyticsOverview>("/analytics/overview", {}, true),
      apiRequest<DecisionResponse>(
        "/decision/recommend",
        {
          method: "POST",
          body: JSON.stringify({
            servings: activeHousehold.default_servings,
            budget_inr: activeHousehold.daily_budget_inr,
            max_cooking_time_mins: 35,
            prioritize_expiring: true,
          }),
        },
        true
      ),
    ])
      .then(([twinData, analyticsData, decisionData]) => {
        if (!mounted) return;
        setTwin(twinData);
        setAnalytics(analyticsData);
        setDecision(decisionData);
      })
      .catch((err) => {
        if (!mounted) return;
        setError(err.message || "Could not load dashboard from backend.");
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });

    return () => {
      mounted = false;
    };
  }, [activeHousehold?.id]);

  const handleQuickAmmu = (e: React.FormEvent) => {
    e.preventDefault();
    if (!ammuPrompt.trim()) return;
    navigate(`/ammu?q=${encodeURIComponent(ammuPrompt.trim())}`);
  };

  if (loading) {
    return <div className="card">Loading live Household Digital Kitchen Twin...</div>;
  }

  if (error) {
    return (
      <div className="alert alert-danger">
        <AlertTriangle size={18} />
        <span>{error}</span>
      </div>
    );
  }

  const topRec = decision?.primary_recommendation;
  const expiringCount = twin?.expiring_soon?.length || 0;
  const lowStockCount = twin?.low_stock_items?.length || 0;
  const spendPct = analytics?.monthly_grocery_spend.budget_utilization_pct || 0;

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <div>
          <h1 style={{ fontSize: 28 }}>Kitchen Command Center</h1>
          <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
            Live snapshot of <strong>{activeHousehold?.name}</strong> — all figures computed from your real database records.
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <Link to="/pantry" className="btn btn-outline btn-sm">
            + Add Pantry Stock
          </Link>
          <Link to="/decision" className="btn btn-primary btn-sm">
            <Cpu size={14} /> Run Decision Engine
          </Link>
        </div>
      </div>

      {/* AMMU Quick Bar */}
      <form
        onSubmit={handleQuickAmmu}
        className="card"
        style={{
          background: "var(--forest-900)",
          color: "#FAF7F0",
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          gap: 14,
        }}
      >
        <AmmuAvatar size={40} />
        <div style={{ flex: 1, minWidth: 220 }}>
          <div style={{ fontSize: 13, fontWeight: 700, marginBottom: 4 }}>
            Ask AMMU anything about your kitchen
          </div>
          <input
            className="input"
            style={{ background: "rgba(255,255,255,0.95)" }}
            value={ammuPrompt}
            onChange={(e) => setAmmuPrompt(e.target.value)}
            placeholder="e.g., Hey Ammu, what can I cook today under ₹150?"
          />
        </div>
        <button type="submit" className="btn btn-accent">
          <Sparkles size={15} /> Ask Ammu
        </button>
      </form>

      {/* KPI Cards (live backend data) */}
      <div className="grid grid-4">
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: 12.5, fontWeight: 600 }}>
            <span>PANTRY ITEMS</span>
            <Package size={16} color="#1f513b" />
          </div>
          <div style={{ fontSize: 28, fontWeight: 700, marginTop: 6 }}>{twin?.pantry_count ?? 0}</div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            Est. value: ₹{twin?.estimated_pantry_value_inr ?? 0} · {lowStockCount} low stock
          </div>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: 12.5, fontWeight: 600 }}>
            <span>EXPIRY ALERTS</span>
            <AlertTriangle size={16} color="#c85a32" />
          </div>
          <div style={{ fontSize: 28, fontWeight: 700, marginTop: 6, color: expiringCount > 0 ? "var(--terracotta-600)" : "inherit" }}>
            {expiringCount}
          </div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            Items approaching recorded expiry
          </div>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: 12.5, fontWeight: 600 }}>
            <span>MONTHLY SPEND</span>
            <ShoppingCart size={16} color="#1f513b" />
          </div>
          <div style={{ fontSize: 28, fontWeight: 700, marginTop: 6 }}>
            ₹{analytics?.monthly_grocery_spend.tracked_spend_inr ?? 0}
          </div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            {spendPct}% of ₹{analytics?.monthly_grocery_spend.monthly_budget_inr ?? 0} budget
          </div>
        </div>

        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)", fontSize: 12.5, fontWeight: 600 }}>
            <span>WASTE THIS MONTH</span>
            <Leaf size={16} color="#5b7c65" />
          </div>
          <div style={{ fontSize: 28, fontWeight: 700, marginTop: 6 }}>
            {analytics?.food_waste_summary.measured_discard_events_this_month ?? 0}
          </div>
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>
            Est. loss: ₹{analytics?.food_waste_summary.estimated_waste_loss_inr_this_month ?? 0}
          </div>
        </div>
      </div>

      <div className="grid grid-2">
        {/* Top Decision Engine Recommendation */}
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h3 style={{ fontSize: 19 }}>Top Meal Recommendation</h3>
            <span className="badge badge-sage">{decision?.ai_used ? "AI Enhanced" : "Deterministic Engine"}</span>
          </div>
          {topRec ? (
            <div>
              <div style={{ fontSize: 18, fontWeight: 700, color: "var(--forest-900)" }}>{topRec.recipe_name}</div>
              <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 10 }}>
                {topRec.region} · {topRec.total_time_mins} mins · {topRec.pantry_coverage_pct}% in pantry · Extra cost: ₹{topRec.estimated_missing_cost_inr}
              </div>
              <p style={{ fontSize: 13.5, margin: "0 0 14px" }}>{topRec.reason_for_recommendation}</p>
              <div style={{ display: "flex", gap: 10 }}>
                <Link to={`/recipes/${topRec.recipe_id}`} className="btn btn-primary btn-sm">
                  View Recipe <ArrowRight size={14} />
                </Link>
                <Link to="/decision" className="btn btn-outline btn-sm">
                  Compare Alternatives
                </Link>
              </div>
            </div>
          ) : (
            <p style={{ fontSize: 13.5, color: "var(--text-muted)" }}>
              Add pantry items or relax constraints in the Kitchen Decision Engine to generate ranked recommendations.
            </p>
          )}
        </div>

        {/* Household & Expiring Items */}
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h3 style={{ fontSize: 19 }}>Attention Needed</h3>
            <Link to="/waste" style={{ fontSize: 12.5, color: "var(--terracotta-600)", fontWeight: 600 }}>
              Open Waste Engine →
            </Link>
          </div>
          {expiringCount === 0 && lowStockCount === 0 ? (
            <p style={{ fontSize: 13.5, color: "var(--text-muted)" }}>
              No urgent expiry or low-stock alerts right now. Add expiry dates in Smart Pantry to track perishables.
            </p>
          ) : (
            <div className="grid" style={{ gap: 8 }}>
              {twin?.expiring_soon?.slice(0, 4).map((item: any) => (
                <div
                  key={item.id}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    padding: "8px 10px",
                    borderRadius: 8,
                    background: "var(--terracotta-100)",
                    fontSize: 13,
                  }}
                >
                  <span>
                    <strong>{item.name}</strong> ({item.quantity} {item.unit})
                  </span>
                  <span style={{ fontWeight: 600, color: "var(--terracotta-700)" }}>
                    {item.days_until_actual_expiry}d left
                  </span>
                </div>
              ))}
              {twin?.low_stock_items?.slice(0, 3).map((item: any) => (
                <div
                  key={`low-${item.id}`}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    padding: "8px 10px",
                    borderRadius: 8,
                    background: "var(--amber-100)",
                    fontSize: 13,
                  }}
                >
                  <span>
                    Low stock: <strong>{item.name}</strong>
                  </span>
                  <span style={{ fontWeight: 600 }}>
                    {item.quantity} {item.unit}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
