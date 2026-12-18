import React, { useEffect, useState } from "react";
import { Calendar, Check, Plus, Trash2 } from "lucide-react";
import { apiRequest } from "../api/client";
import type { MealPlan, Recipe } from "../types";

export const MealPlannerPage: React.FC = () => {
  const [plans, setPlans] = useState<MealPlan[]>([]);
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number>(0);
  const [plannedDate, setPlannedDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [mealType, setMealType] = useState("dinner");
  const [servings, setServings] = useState(2);

  const loadData = async () => {
    const [p, r] = await Promise.all([
      apiRequest<MealPlan[]>("/meal-plans", {}, true),
      apiRequest<Recipe[]>("/recipes", {}, true),
    ]);
    setPlans(p);
    setRecipes(r);
    if (r.length > 0 && !selectedRecipeId) setSelectedRecipeId(r[0].id);
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const rec = recipes.find((r) => r.id === Number(selectedRecipeId));
    if (!rec) return;
    await apiRequest(
      "/meal-plans",
      {
        method: "POST",
        body: JSON.stringify({
          recipe_id: rec.id,
          meal_name: rec.name,
          planned_date: plannedDate,
          meal_type: mealType,
          servings: Number(servings),
          estimated_cost_inr: 75,
        }),
      },
      true
    );
    await loadData();
  };

  const updateStatus = async (id: number, status: string) => {
    await apiRequest(`/meal-plans/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }, true);
    await loadData();
  };

  const deletePlan = async (id: number) => {
    await apiRequest(`/meal-plans/${id}`, { method: "DELETE" }, true);
    await loadData();
  };

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Meal Planner</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Schedule household meals; upcoming planned meals automatically feed into Grocery Optimizer &amp; Nutrition Daily Summary.
        </p>
      </div>

      <form onSubmit={handleCreate} className="card grid grid-4" style={{ alignItems: "end" }}>
        <div>
          <label className="label">Recipe</label>
          <select className="select" value={selectedRecipeId} onChange={(e) => setSelectedRecipeId(Number(e.target.value))}>
            {recipes.map((r) => (
              <option key={r.id} value={r.id}>{r.name}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="label">Date</label>
          <input type="date" className="input" value={plannedDate} onChange={(e) => setPlannedDate(e.target.value)} />
        </div>
        <div>
          <label className="label">Meal &amp; Servings</label>
          <div style={{ display: "flex", gap: 6 }}>
            <select className="select" value={mealType} onChange={(e) => setMealType(e.target.value)}>
              <option value="breakfast">Breakfast</option>
              <option value="lunch">Lunch</option>
              <option value="dinner">Dinner</option>
              <option value="snack">Snack</option>
            </select>
            <input type="number" className="input" style={{ width: 70 }} min={1} value={servings} onChange={(e) => setServings(Number(e.target.value))} />
          </div>
        </div>
        <button type="submit" className="btn btn-primary">
          <Plus size={15} /> Schedule Meal
        </button>
      </form>

      <div className="card table-wrap">
        {plans.length === 0 ? (
          <p style={{ color: "var(--text-muted)" }}>No meals planned yet.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Date</th><th>Meal</th><th>Slot</th><th>Servings</th><th>Status</th><th>Actions</th></tr>
            </thead>
            <tbody>
              {plans.map((mp) => (
                <tr key={mp.id}>
                  <td><Calendar size={13} style={{ verticalAlign: "middle", marginRight: 5 }} />{mp.planned_date}</td>
                  <td><strong>{mp.meal_name}</strong></td>
                  <td>{mp.meal_type}</td>
                  <td>{mp.servings}</td>
                  <td>
                    <span className={`badge ${mp.status === "cooked" ? "badge-sage" : "badge-amber"}`}>
                      {mp.status}
                    </span>
                  </td>
                  <td>
                    <div style={{ display: "flex", gap: 6 }}>
                      {mp.status !== "cooked" && (
                        <button className="btn btn-outline btn-sm" onClick={() => updateStatus(mp.id, "cooked")}>
                          <Check size={13} /> Mark Cooked
                        </button>
                      )}
                      <button className="btn btn-danger btn-sm" onClick={() => deletePlan(mp.id)}>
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
    </div>
  );
};
