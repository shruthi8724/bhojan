import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, Leaf, Plus } from "lucide-react";
import { apiRequest } from "../api/client";
import type { WasteReport } from "../types";

export const FoodWastePage: React.FC = () => {
  const [report, setReport] = useState<WasteReport | null>(null);
  const [records, setRecords] = useState<any[]>([]);
  const [itemName, setItemName] = useState("");
  const [qty, setQty] = useState(100);
  const [unit, setUnit] = useState("g");
  const [reason, setReason] = useState("expired");
  const [msg, setMsg] = useState("");

  const loadData = async () => {
    const [rep, recs] = await Promise.all([
      apiRequest<WasteReport>("/waste/report", {}, true),
      apiRequest<any[]>("/waste/records", {}, true),
    ]);
    setReport(rep);
    setRecords(recs);
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleLogWaste = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!itemName.trim()) return;
    await apiRequest(
      "/waste/records",
      {
        method: "POST",
        body: JSON.stringify({
          item_name: itemName.trim(),
          quantity_wasted: Number(qty),
          unit,
          reason,
        }),
      },
      true
    );
    setItemName("");
    setMsg("Recorded food waste event.");
    await loadData();
  };

  if (!report) return <div className="card">Loading Food Waste Prevention Engine...</div>;

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Food Waste Prevention Engine</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Rescue expiring ingredients before spoilage and analyze real discard records vs estimated INR losses.
        </p>
      </div>

      <div className="alert alert-info">
        <Leaf size={16} />
        <span>{report.measurement_transparency_note}</span>
      </div>

      {msg && <div className="alert alert-success">{msg}</div>}

      <div className="grid grid-3">
        <div className="card">
          <div className="label">Measured Discards (This Month)</div>
          <div style={{ fontSize: 28, fontWeight: 700 }}>{report.monthly_waste_stats.measured_discard_events_this_month}</div>
        </div>
        <div className="card">
          <div className="label">Estimated Monthly Loss</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: "var(--terracotta-600)" }}>
            ₹{report.monthly_waste_stats.estimated_monthly_loss_inr}
          </div>
        </div>
        <div className="card">
          <div className="label">Expiring Items Needing Rescue</div>
          <div style={{ fontSize: 28, fontWeight: 700 }}>{report.expiring_soon_items.length}</div>
        </div>
      </div>

      <div className="card">
        <h3 style={{ fontSize: 19, marginBottom: 12 }}>Smart Purchasing &amp; Habit Recommendations</h3>
        <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6, fontSize: 14 }}>
          {report.purchasing_recommendations.map((rec, i) => (
            <li key={i}>{rec}</li>
          ))}
        </ul>
      </div>

      <div className="card">
        <h3 style={{ fontSize: 19, marginBottom: 12 }}>Expiring Ingredients &amp; Safe Rescue Recipes</h3>
        {report.expiring_soon_items.length === 0 ? (
          <p style={{ color: "var(--text-muted)" }}>No expiring items right now.</p>
        ) : (
          <div className="grid grid-2">
            {report.expiring_soon_items.map((item) => (
              <div key={item.pantry_item_id} className="card-ivory" style={{ padding: 14 }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                  <strong>{item.item_name} ({item.quantity} {item.unit})</strong>
                  <span className="badge badge-danger">
                    <AlertTriangle size={11} /> {item.days_remaining !== null && item.days_remaining !== undefined ? `${item.days_remaining}d left` : `${item.estimated_freshness_score}% fresh (est.)`}
                  </span>
                </div>
                <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 8 }}>Rescue recipes:</div>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {item.suggested_recipes.map((r) => (
                    <Link key={r.recipe_id} to={`/recipes/${r.recipe_id}`} className="btn btn-outline btn-sm">
                      {r.recipe_name} ({r.total_time_mins}m)
                    </Link>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <form onSubmit={handleLogWaste} className="card grid grid-4" style={{ alignItems: "end" }}>
        <div>
          <label className="label">Log Discarded Item</label>
          <input className="input" value={itemName} onChange={(e) => setItemName(e.target.value)} placeholder="e.g., Coriander Leaves" required />
        </div>
        <div>
          <label className="label">Quantity &amp; Unit</label>
          <div style={{ display: "flex", gap: 6 }}>
            <input type="number" className="input" value={qty} onChange={(e) => setQty(Number(e.target.value))} />
            <select className="select" value={unit} onChange={(e) => setUnit(e.target.value)}>
              <option value="g">g</option>
              <option value="ml">ml</option>
              <option value="pcs">pcs</option>
              <option value="bunch">bunch</option>
            </select>
          </div>
        </div>
        <div>
          <label className="label">Reason</label>
          <select className="select" value={reason} onChange={(e) => setReason(e.target.value)}>
            <option value="expired">Expired</option>
            <option value="spoiled">Spoiled</option>
            <option value="leftover_unused">Leftover Unused</option>
            <option value="over_purchased">Over Purchased</option>
          </select>
        </div>
        <button type="submit" className="btn btn-primary"><Plus size={14} /> Log Waste</button>
      </form>

      {records.length > 0 && (
        <div className="card table-wrap">
          <h3 style={{ fontSize: 18, marginBottom: 10 }}>Discard History</h3>
          <table>
            <thead>
              <tr><th>Date</th><th>Item</th><th>Wasted</th><th>Reason</th><th>Est. Loss</th></tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td style={{ fontSize: 12 }}>{new Date(r.recorded_at).toLocaleDateString()}</td>
                  <td><strong>{r.item_name}</strong></td>
                  <td>{r.quantity_wasted} {r.unit}</td>
                  <td>{r.reason}</td>
                  <td>₹{r.estimated_loss_inr}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
