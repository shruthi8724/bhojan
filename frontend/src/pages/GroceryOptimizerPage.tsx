import React, { useEffect, useState } from "react";
import { Check, Plus, ShoppingCart, Sparkles } from "lucide-react";
import { apiRequest } from "../api/client";
import type { GroceryList, GroceryPurchase } from "../types";

export const GroceryOptimizerPage: React.FC = () => {
  const [lists, setLists] = useState<GroceryList[]>([]);
  const [purchases, setPurchases] = useState<GroceryPurchase[]>([]);
  const [budget, setBudget] = useState(1000);
  const [title, setTitle] = useState("Weekly Smart Grocery Plan");
  const [newItemName, setNewItemName] = useState("");
  const [newItemQty, setNewItemQty] = useState(500);
  const [newItemUnit, setNewItemUnit] = useState("g");
  const [msg, setMsg] = useState("");

  const loadAll = async () => {
    const [l, p] = await Promise.all([
      apiRequest<GroceryList[]>("/groceries/lists", {}, true),
      apiRequest<GroceryPurchase[]>("/groceries/purchases", {}, true),
    ]);
    setLists(l);
    setPurchases(p);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    await apiRequest(
      "/groceries/lists/generate",
      {
        method: "POST",
        body: JSON.stringify({
          title,
          budget_inr: Number(budget),
          include_low_stock_pantry: true,
          include_upcoming_meal_plans: true,
        }),
      },
      true
    );
    setMsg("Generated smart grocery list compared against your current pantry inventory.");
    await loadAll();
  };

  const handleAddItem = async (listId: number, e: React.FormEvent) => {
    e.preventDefault();
    if (!newItemName.trim()) return;
    await apiRequest(
      `/groceries/lists/${listId}/items`,
      {
        method: "POST",
        body: JSON.stringify({
          item_name: newItemName.trim(),
          required_quantity: Number(newItemQty),
          unit: newItemUnit,
          priority: "essential",
        }),
      },
      true
    );
    setNewItemName("");
    await loadAll();
  };

  const handleMarkPurchased = async (itemId: number, estCost: number) => {
    await apiRequest(
      `/groceries/items/${itemId}/purchase`,
      {
        method: "POST",
        body: JSON.stringify({ actual_cost_inr: estCost, add_to_pantry: true }),
      },
      true
    );
    setMsg("Item marked purchased, expense recorded, and Smart Pantry automatically restocked!");
    await loadAll();
  };

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Smart Grocery Optimizer</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Compares meal plans &amp; low-stock thresholds against your Smart Pantry to prevent duplicate buys. Prices in ₹ INR are catalog reference estimates.
        </p>
      </div>

      {msg && <div className="alert alert-success">{msg}</div>}

      <form onSubmit={handleGenerate} className="card grid grid-3" style={{ alignItems: "end" }}>
        <div>
          <label className="label">List Title</label>
          <input className="input" value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>
        <div>
          <label className="label">Grocery Budget (₹ INR)</label>
          <input type="number" className="input" value={budget} onChange={(e) => setBudget(Number(e.target.value))} />
        </div>
        <button type="submit" className="btn btn-accent">
          <Sparkles size={15} /> Auto-Generate List
        </button>
      </form>

      {lists.length === 0 ? (
        <div className="card">No grocery lists yet. Click Auto-Generate List or select a meal in the Decision Engine.</div>
      ) : (
        lists.map((glist) => (
          <div key={glist.id} className="card grid" style={{ gap: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 10 }}>
              <div>
                <h3 style={{ fontSize: 19 }}>{glist.title}</h3>
                <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                  Est. Total: <strong>₹{glist.total_estimated_cost_inr}</strong> / Budget ₹{glist.budget_inr}
                </div>
              </div>
              <span className={`badge ${glist.within_budget ? "badge-sage" : "badge-danger"}`}>
                {glist.within_budget ? "Within Budget" : "Over Budget"}
              </span>
            </div>

            <form onSubmit={(e) => handleAddItem(glist.id, e)} style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              <input
                className="input"
                style={{ flex: 1, minWidth: 160 }}
                value={newItemName}
                onChange={(e) => setNewItemName(e.target.value)}
                placeholder="Add item (auto-merges duplicates)..."
              />
              <input
                type="number"
                className="input"
                style={{ width: 90 }}
                value={newItemQty}
                onChange={(e) => setNewItemQty(Number(e.target.value))}
              />
              <select className="select" style={{ width: 90 }} value={newItemUnit} onChange={(e) => setNewItemUnit(e.target.value)}>
                <option value="g">g</option>
                <option value="kg">kg</option>
                <option value="ml">ml</option>
                <option value="pcs">pcs</option>
              </select>
              <button type="submit" className="btn btn-outline btn-sm">
                <Plus size={14} /> Add
              </button>
            </form>

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Required / Have</th>
                    <th>Missing</th>
                    <th>Est. Cost</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {glist.items.map((item) => (
                    <tr key={item.id} style={{ opacity: item.is_purchased ? 0.6 : 1 }}>
                      <td>
                        <strong>{item.item_name}</strong>{" "}
                        <span className="badge badge-sage">{item.priority}</span>
                      </td>
                      <td>
                        {item.required_quantity} / {item.pantry_available_quantity} {item.unit}
                      </td>
                      <td>
                        <strong>{item.missing_quantity} {item.unit}</strong>
                      </td>
                      <td>₹{item.estimated_cost_inr}</td>
                      <td>
                        {item.is_purchased ? (
                          <span className="badge badge-sage"><Check size={12} /> Purchased</span>
                        ) : (
                          <button
                            className="btn btn-primary btn-sm"
                            onClick={() => handleMarkPurchased(item.id, item.estimated_cost_inr)}
                          >
                            <ShoppingCart size={13} /> Mark Bought
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ))
      )}

      {purchases.length > 0 && (
        <div className="card">
          <h3 style={{ fontSize: 18, marginBottom: 10 }}>Recent Tracked Grocery Purchases</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Item</th><th>Qty</th><th>Paid (₹)</th><th>Date</th></tr>
              </thead>
              <tbody>
                {purchases.slice(0, 10).map((p) => (
                  <tr key={p.id}>
                    <td>{p.item_name}</td>
                    <td>{p.quantity} {p.unit}</td>
                    <td>₹{p.cost_inr}</td>
                    <td style={{ fontSize: 12 }}>{new Date(p.purchased_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
