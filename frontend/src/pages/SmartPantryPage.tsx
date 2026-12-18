import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, History, Plus, Search, Trash2 } from "lucide-react";
import { apiRequest } from "../api/client";
import type { InventoryTransaction, PantryItem } from "../types";

const CATEGORIES = [
  "all",
  "vegetables",
  "grains",
  "lentils",
  "flours",
  "dairy",
  "spices_condiments",
  "oils_fats",
  "herbs",
  "nuts_seeds",
  "protein",
  "pantry",
];

export const SmartPantryPage: React.FC = () => {
  const [items, setItems] = useState<PantryItem[]>([]);
  const [history, setHistory] = useState<InventoryTransaction[]>([]);
  const [tab, setTab] = useState<"inventory" | "history">("inventory");
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("all");
  const [alertOnly, setAlertOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<{ type: string; text: string } | null>(null);

  // Add / Edit modal form state
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [itemName, setItemName] = useState("");
  const [formCat, setFormCat] = useState("vegetables");
  const [qty, setQty] = useState(500);
  const [unit, setUnit] = useState("g");
  const [minStock, setMinStock] = useState(100);
  const [expiryDate, setExpiryDate] = useState("");
  const [priceInr, setPriceInr] = useState("");

  const loadData = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (q.trim()) params.set("q", q.trim());
      if (category !== "all") params.set("category", category);
      if (alertOnly) params.set("alert_only", "true");
      const [pantryData, histData] = await Promise.all([
        apiRequest<PantryItem[]>(`/pantry?${params.toString()}`, {}, true),
        apiRequest<InventoryTransaction[]>("/pantry/history/transactions?limit=40", {}, true),
      ]);
      setItems(pantryData);
      setHistory(histData);
    } catch (err: any) {
      setNotice({ type: "danger", text: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [category, alertOnly]);

  const resetForm = () => {
    setEditingId(null);
    setItemName("");
    setFormCat("vegetables");
    setQty(500);
    setUnit("g");
    setMinStock(100);
    setExpiryDate("");
    setPriceInr("");
    setShowForm(false);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setNotice(null);
    try {
      const payload: any = {
        item_name: itemName.trim(),
        category: formCat,
        quantity: Number(qty),
        unit,
        min_stock_threshold: Number(minStock),
        actual_expiry_date: expiryDate || null,
        purchase_price_inr: priceInr ? Number(priceInr) : null,
      };
      if (editingId) {
        await apiRequest(`/pantry/${editingId}`, { method: "PATCH", body: JSON.stringify(payload) }, true);
        setNotice({ type: "success", text: `Updated ${itemName} in Smart Pantry.` });
      } else {
        await apiRequest("/pantry", { method: "POST", body: JSON.stringify(payload) }, true);
        setNotice({ type: "success", text: `Added ${itemName} to Smart Pantry.` });
      }
      resetForm();
      await loadData();
    } catch (err: any) {
      setNotice({ type: "danger", text: err.message });
    }
  };

  const handleAction = async (item: PantryItem, action: "consume" | "discard") => {
    const defaultAmt = Math.min(item.quantity, item.unit === "kg" || item.unit === "l" ? 0.25 : 100);
    const val = window.prompt(
      `Enter ${action} quantity in ${item.unit} for ${item.item_name}:`,
      String(defaultAmt)
    );
    if (!val) return;
    const amount = Number(val);
    if (isNaN(amount) || amount <= 0) return;

    try {
      await apiRequest(
        `/pantry/${item.id}/${action}`,
        {
          method: "POST",
          body: JSON.stringify({
            quantity: amount,
            reason: action === "consume" ? "Used in kitchen" : "Discarded from pantry",
            waste_reason: "expired",
          }),
        },
        true
      );
      setNotice({
        type: "success",
        text: `${action === "consume" ? "Consumed" : "Recorded discard of"} ${amount} ${item.unit} of ${item.item_name}.`,
      });
      await loadData();
    } catch (err: any) {
      setNotice({ type: "danger", text: err.message });
    }
  };

  const handleDelete = async (item: PantryItem) => {
    if (!window.confirm(`Remove ${item.item_name} from Smart Pantry?`)) return;
    try {
      await apiRequest(`/pantry/${item.id}`, { method: "DELETE" }, true);
      setNotice({ type: "success", text: `Removed ${item.item_name}.` });
      await loadData();
    } catch (err: any) {
      setNotice({ type: "danger", text: err.message });
    }
  };

  return (
    <div className="grid" style={{ gap: 18 }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <div>
          <h1 style={{ fontSize: 28 }}>Smart Pantry</h1>
          <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
            Track quantities, recorded expiry dates, estimated freshness, consumption, and low-stock alerts.
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            className={`btn btn-sm ${tab === "inventory" ? "btn-primary" : "btn-outline"}`}
            onClick={() => setTab("inventory")}
          >
            Inventory ({items.length})
          </button>
          <button
            className={`btn btn-sm ${tab === "history" ? "btn-primary" : "btn-outline"}`}
            onClick={() => setTab("history")}
          >
            <History size={14} /> History ({history.length})
          </button>
          <button
            className="btn btn-accent btn-sm"
            onClick={() => {
              resetForm();
              setShowForm(true);
            }}
          >
            <Plus size={15} /> Add Ingredient
          </button>
        </div>
      </div>

      <div className="alert alert-info">
        <AlertTriangle size={16} />
        <span>
          <strong>Food Safety Notice:</strong> BHOJAN distinguishes <em>actual recorded expiry dates</em> from{" "}
          <em>estimated freshness scores</em>. Never rely solely on estimated freshness to determine if food is safe to eat.
        </span>
      </div>

      {notice && (
        <div className={`alert alert-${notice.type}`}>
          <CheckCircle2 size={16} />
          <span>{notice.text}</span>
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSave} className="card grid" style={{ gap: 14 }}>
          <h3 style={{ fontSize: 18 }}>{editingId ? "Edit Pantry Item" : "Add Pantry Ingredient"}</h3>
          <div className="grid grid-3">
            <div>
              <label className="label">Ingredient Name</label>
              <input
                className="input"
                value={itemName}
                onChange={(e) => setItemName(e.target.value)}
                placeholder="e.g., Potato, Tomato, Toor Dal"
                required
              />
            </div>
            <div>
              <label className="label">Category</label>
              <select className="select" value={formCat} onChange={(e) => setFormCat(e.target.value)}>
                {CATEGORIES.filter((c) => c !== "all").map((c) => (
                  <option key={c} value={c}>
                    {c.replace("_", " ")}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Actual Expiry Date (Optional)</label>
              <input
                type="date"
                className="input"
                value={expiryDate}
                onChange={(e) => setExpiryDate(e.target.value)}
              />
            </div>
          </div>

          <div className="grid grid-4">
            <div>
              <label className="label">Quantity</label>
              <input
                type="number"
                step="0.01"
                min="0"
                className="input"
                value={qty}
                onChange={(e) => setQty(Number(e.target.value))}
                required
              />
            </div>
            <div>
              <label className="label">Unit</label>
              <select className="select" value={unit} onChange={(e) => setUnit(e.target.value)}>
                {["g", "kg", "ml", "l", "pcs", "bunch", "sprig", "packet"].map((u) => (
                  <option key={u} value={u}>
                    {u}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Low-Stock Threshold</label>
              <input
                type="number"
                step="0.01"
                min="0"
                className="input"
                value={minStock}
                onChange={(e) => setMinStock(Number(e.target.value))}
              />
            </div>
            <div>
              <label className="label">Purchase Price (₹ INR)</label>
              <input
                type="number"
                step="0.5"
                min="0"
                className="input"
                value={priceInr}
                onChange={(e) => setPriceInr(e.target.value)}
                placeholder="Optional"
              />
            </div>
          </div>

          <div style={{ display: "flex", gap: 10 }}>
            <button type="submit" className="btn btn-primary">
              {editingId ? "Save Changes" : "Add to Pantry"}
            </button>
            <button type="button" className="btn btn-outline" onClick={resetForm}>
              Cancel
            </button>
          </div>
        </form>
      )}

      {tab === "inventory" ? (
        <>
          <div className="card" style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
            <div style={{ flex: 1, minWidth: 200, display: "flex", gap: 8 }}>
              <input
                className="input"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search pantry ingredients..."
              />
              <button className="btn btn-outline" onClick={loadData}>
                <Search size={15} />
              </button>
            </div>
            <select
              className="select"
              style={{ width: 180 }}
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c === "all" ? "All Categories" : c.replace("_", " ")}
                </option>
              ))}
            </select>
            <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13 }}>
              <input
                type="checkbox"
                checked={alertOnly}
                onChange={(e) => setAlertOnly(e.target.checked)}
              />
              Alerts only (low stock / expiring)
            </label>
          </div>

          <div className="card table-wrap">
            {loading ? (
              <p>Loading pantry inventory...</p>
            ) : items.length === 0 ? (
              <p style={{ color: "var(--text-muted)" }}>
                No pantry items match your filter. Click <strong>Add Ingredient</strong> to stock your digital kitchen.
              </p>
            ) : (
              <table>
                <thead>
                  <tr>
                    <th>Ingredient</th>
                    <th>Stock</th>
                    <th>Actual Expiry</th>
                    <th>Est. Freshness</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        <div style={{ fontWeight: 600 }}>{item.item_name}</div>
                        <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                          {item.category.replace("_", " ")}
                          {item.is_low_stock && (
                            <span className="badge badge-amber" style={{ marginLeft: 6 }}>
                              Low stock
                            </span>
                          )}
                        </div>
                      </td>
                      <td>
                        <strong>{item.quantity}</strong> {item.unit}
                      </td>
                      <td>
                        {item.actual_expiry_date ? (
                          <span
                            className={`badge ${
                              item.expiry_alert_level === "expired" || item.expiry_alert_level === "critical"
                                ? "badge-danger"
                                : item.expiry_alert_level === "warning"
                                ? "badge-amber"
                                : "badge-sage"
                            }`}
                          >
                            {item.actual_expiry_date} ({item.days_until_actual_expiry}d)
                          </span>
                        ) : (
                          <span style={{ fontSize: 12, color: "var(--text-muted)" }}>Not recorded</span>
                        )}
                      </td>
                      <td>
                        <div style={{ fontSize: 12.5 }}>{item.estimated_freshness_score}% (est.)</div>
                      </td>
                      <td>
                        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                          <button
                            className="btn btn-outline btn-sm"
                            onClick={() => handleAction(item, "consume")}
                          >
                            Use
                          </button>
                          <button
                            className="btn btn-outline btn-sm"
                            onClick={() => handleAction(item, "discard")}
                          >
                            Discard
                          </button>
                          <button
                            className="btn btn-outline btn-sm"
                            onClick={() => {
                              setEditingId(item.id);
                              setItemName(item.item_name);
                              setFormCat(item.category);
                              setQty(item.quantity);
                              setUnit(item.unit);
                              setMinStock(item.min_stock_threshold);
                              setExpiryDate(item.actual_expiry_date || "");
                              setPriceInr(item.purchase_price_inr ? String(item.purchase_price_inr) : "");
                              setShowForm(true);
                            }}
                          >
                            Edit
                          </button>
                          <button className="btn btn-danger btn-sm" onClick={() => handleDelete(item)}>
                            <Trash2 size={13} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </>
      ) : (
        <div className="card table-wrap">
          <table>
            <thead>
              <tr>
                <th>Date</th>
                <th>Item</th>
                <th>Type</th>
                <th>Delta</th>
                <th>Reason</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h) => (
                <tr key={h.id}>
                  <td style={{ fontSize: 12 }}>{new Date(h.created_at).toLocaleString()}</td>
                  <td><strong>{h.item_name}</strong></td>
                  <td><span className="badge badge-sage">{h.transaction_type}</span></td>
                  <td>{h.quantity_delta > 0 ? `+${h.quantity_delta}` : h.quantity_delta} {h.unit}</td>
                  <td style={{ fontSize: 12.5, color: "var(--text-muted)" }}>{h.reason || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
