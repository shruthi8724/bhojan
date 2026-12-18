import React, { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle2, Clock, Cpu, ShieldAlert, Sparkles, Wallet } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { DecisionResponse, MealRecommendation } from "../types";

export const DecisionEnginePage: React.FC = () => {
  const { activeHousehold } = useAuth();
  const [servings, setServings] = useState(activeHousehold?.default_servings || 2);
  const [budgetInr, setBudgetInr] = useState(activeHousehold?.daily_budget_inr || 150);
  const [maxTime, setMaxTime] = useState(25);
  const [mealType, setMealType] = useState("all");
  const [nutritionGoal, setNutritionGoal] = useState("balanced");
  const [selectedIngredients, setSelectedIngredients] = useState("");
  const [prioritizeExpiring, setPrioritizeExpiring] = useState(true);

  const [result, setResult] = useState<DecisionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [actionMsg, setActionMsg] = useState("");

  const runEngine = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    setError("");
    setActionMsg("");
    try {
      const data = await apiRequest<DecisionResponse>(
        "/decision/recommend",
        {
          method: "POST",
          body: JSON.stringify({
            servings: Number(servings),
            budget_inr: Number(budgetInr),
            max_cooking_time_mins: Number(maxTime),
            meal_type: mealType === "all" ? null : mealType,
            nutrition_goal: nutritionGoal,
            prioritize_expiring: prioritizeExpiring,
            selected_ingredients: selectedIngredients
              .split(",")
              .map((s) => s.trim())
              .filter(Boolean),
          }),
        },
        true
      );
      setResult(data);
    } catch (err: any) {
      setError(err.message || "Decision engine request failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectMeal = async (rec: MealRecommendation, deductPantry: boolean) => {
    setActionMsg("");
    try {
      const res = await apiRequest<any>(
        "/decision/select-meal",
        {
          method: "POST",
          body: JSON.stringify({
            recipe_id: rec.recipe_id,
            servings: rec.servings,
            meal_type: rec.meal_type,
            deduct_pantry: deductPantry,
            add_missing_to_grocery_list: true,
            decision_reason: rec.reason_for_recommendation,
          }),
        },
        true
      );
      setActionMsg(
        deductPantry
          ? `Marked ${rec.recipe_name} as cooked and deducted ${res.deducted_pantry_items.length} pantry item(s).`
          : `Planned ${rec.recipe_name} in your Meal Planner${
              res.created_grocery_list_id ? " and added missing items to Grocery Optimizer." : "."
            }`
      );
    } catch (err: any) {
      setError(err.message);
    }
  };

  const renderCard = (rec: MealRecommendation, isPrimary: boolean) => (
    <div
      key={rec.recipe_id}
      className="card"
      style={{
        borderColor: isPrimary ? "var(--forest-700)" : "var(--border-subtle)",
        borderWidth: isPrimary ? 2 : 1,
      }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 10, marginBottom: 10 }}>
        <div>
          {isPrimary && (
            <span className="badge badge-terracotta" style={{ marginBottom: 6 }}>
              #1 Best Match · Score {rec.score_breakdown.total_score}/100
            </span>
          )}
          <h3 style={{ fontSize: isPrimary ? 22 : 18 }}>{rec.recipe_name}</h3>
          <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
            {rec.region} · {rec.meal_type} · {rec.is_vegetarian ? "Vegetarian" : "Non-Veg / Egg"}
          </div>
        </div>
        <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <span className="badge badge-sage">
            <Clock size={12} /> {rec.total_time_mins} mins
          </span>
          <span className="badge badge-amber">
            <Wallet size={12} /> Extra ₹{rec.estimated_missing_cost_inr}
          </span>
          <span className="badge badge-sage">{rec.pantry_coverage_pct}% in pantry</span>
        </div>
      </div>

      <p style={{ fontSize: 14, background: "var(--bg-ivory)", padding: 12, borderRadius: 8, margin: "8px 0 14px" }}>
        <strong>Why BHOJAN chose this:</strong> {rec.reason_for_recommendation}
      </p>

      <div className="grid grid-2" style={{ marginBottom: 14 }}>
        <div>
          <div style={{ fontSize: 12.5, fontWeight: 700, marginBottom: 6 }}>
            Available in Pantry ({rec.ingredients_available.length})
          </div>
          <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
            {rec.ingredients_available.map((i) => (
              <li key={i.ingredient_name}>
                {i.ingredient_name}: {i.available_quantity}/{i.required_quantity} {i.required_unit}
                {i.is_expiring_soon && (
                  <span className="badge badge-terracotta" style={{ marginLeft: 6 }}>
                    Rescues expiring
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <div style={{ fontSize: 12.5, fontWeight: 700, marginBottom: 6 }}>
            Missing / To Buy ({rec.missing_ingredients.length})
          </div>
          {rec.missing_ingredients.length === 0 ? (
            <div style={{ fontSize: 13, color: "var(--forest-700)", fontWeight: 600 }}>
              Nothing missing! Ready to cook right now.
            </div>
          ) : (
            <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
              {rec.missing_ingredients.map((i) => (
                <li key={i.ingredient_name}>
                  {i.ingredient_name}: {i.missing_quantity} {i.required_unit} (~₹{i.estimated_missing_cost_inr})
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {rec.nutrition_per_serving && (
        <div style={{ fontSize: 12.5, color: "var(--text-muted)", marginBottom: 14 }}>
          <strong>Est. Nutrition / serving:</strong> {rec.nutrition_per_serving.calories_kcal} kcal ·{" "}
          {rec.nutrition_per_serving.protein_g}g protein · {rec.nutrition_per_serving.carbs_g}g carbs ·{" "}
          {rec.nutrition_per_serving.fat_g}g fat
        </div>
      )}

      <div style={{ display: "flex", flexWrap: "wrap", gap: 10 }}>
        <button className="btn btn-primary btn-sm" onClick={() => handleSelectMeal(rec, true)}>
          <CheckCircle2 size={14} /> Cook Now &amp; Deduct Pantry
        </button>
        <button className="btn btn-accent btn-sm" onClick={() => handleSelectMeal(rec, false)}>
          Plan Meal &amp; Add Missing to Grocery
        </button>
        <Link to={`/recipes/${rec.recipe_id}`} className="btn btn-outline btn-sm">
          Full Steps &amp; Nutrition
        </Link>
      </div>
    </div>
  );

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Kitchen Decision Engine</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Evaluates your live Digital Kitchen Twin: inventory quantities, INR budget, time, allergies, and expiring ingredients.
        </p>
      </div>

      <form onSubmit={runEngine} className="card grid" style={{ gap: 14 }}>
        <div className="grid grid-4">
          <div>
            <label className="label">Household Servings</label>
            <input
              type="number"
              className="input"
              min={1}
              max={20}
              value={servings}
              onChange={(e) => setServings(Number(e.target.value))}
            />
          </div>
          <div>
            <label className="label">Max Extra Budget (₹ INR)</label>
            <input
              type="number"
              className="input"
              min={0}
              value={budgetInr}
              onChange={(e) => setBudgetInr(Number(e.target.value))}
            />
          </div>
          <div>
            <label className="label">Max Cooking Time (mins)</label>
            <input
              type="number"
              className="input"
              min={5}
              max={240}
              value={maxTime}
              onChange={(e) => setMaxTime(Number(e.target.value))}
            />
          </div>
          <div>
            <label className="label">Meal Type</label>
            <select className="select" value={mealType} onChange={(e) => setMealType(e.target.value)}>
              <option value="all">Any Meal</option>
              <option value="breakfast">Breakfast</option>
              <option value="lunch">Lunch</option>
              <option value="dinner">Dinner</option>
              <option value="snack">Snack</option>
            </select>
          </div>
        </div>

        <div className="grid grid-3">
          <div>
            <label className="label">Nutrition Goal</label>
            <select
              className="select"
              value={nutritionGoal}
              onChange={(e) => setNutritionGoal(e.target.value)}
            >
              <option value="balanced">Balanced Meal</option>
              <option value="high_protein">High Protein</option>
              <option value="high_fiber">High Fiber</option>
              <option value="light">Light / Low Calorie</option>
            </select>
          </div>
          <div>
            <label className="label">Focus Ingredients (comma-separated, optional)</label>
            <input
              className="input"
              value={selectedIngredients}
              onChange={(e) => setSelectedIngredients(e.target.value)}
              placeholder="e.g., potato, tomato, rice"
            />
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", justifyContent: "space-between", gap: 10 }}>
            <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13 }}>
              <input
                type="checkbox"
                checked={prioritizeExpiring}
                onChange={(e) => setPrioritizeExpiring(e.target.checked)}
              />
              Prioritize expiring items
            </label>
            <button type="submit" className="btn btn-primary" disabled={loading}>
              <Cpu size={15} /> {loading ? "Evaluating..." : "Recommend"}
            </button>
          </div>
        </div>
      </form>

      {error && <div className="alert alert-danger">{error}</div>}
      {actionMsg && <div className="alert alert-success">{actionMsg}</div>}

      {result && (
        <div className="grid" style={{ gap: 16 }}>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
            <span className="badge badge-sage">
              <Sparkles size={12} /> Explanation: {result.explanation_source}
            </span>
            {result.blocked_for_safety_count > 0 && (
              <span className="badge badge-danger">
                <ShieldAlert size={12} /> {result.blocked_for_safety_count} recipe(s) blocked for family allergies/diet
              </span>
            )}
          </div>

          {result.primary_recommendation ? (
            renderCard(result.primary_recommendation, true)
          ) : (
            <div className="card">No recipes matched your current filters.</div>
          )}

          {result.alternatives.length > 0 && (
            <>
              <h3 style={{ fontSize: 19, marginTop: 8 }}>Alternative Recommendations</h3>
              <div className="grid" style={{ gap: 14 }}>
                {result.alternatives.map((alt) => renderCard(alt, false))}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
