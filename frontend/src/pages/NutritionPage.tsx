import React, { useEffect, useState } from "react";
import { Activity } from "lucide-react";
import { apiRequest } from "../api/client";
import type { Recipe } from "../types";

export const NutritionPage: React.FC = () => {
  const [targetDate, setTargetDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [daily, setDaily] = useState<any>(null);
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number>(0);
  const [servings, setServings] = useState(2);
  const [recipeAnalysis, setRecipeAnalysis] = useState<any>(null);

  useEffect(() => {
    apiRequest<Recipe[]>("/recipes", {}, true).then((list) => {
      setRecipes(list);
      if (list.length > 0) setSelectedRecipeId(list[0].id);
    });
  }, []);

  useEffect(() => {
    apiRequest<any>(`/nutrition/daily-summary?target_date=${targetDate}`, {}, true).then(setDaily);
  }, [targetDate]);

  useEffect(() => {
    if (!selectedRecipeId) return;
    apiRequest<any>(`/nutrition/recipes/${selectedRecipeId}?servings=${servings}`, {}, true).then(setRecipeAnalysis);
  }, [selectedRecipeId, servings]);

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Nutrition Intelligence</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Ingredient-level macro &amp; micronutrient estimates per serving and whole recipe. Not a medical diagnostic platform.
        </p>
      </div>

      {daily && (
        <div className="card grid" style={{ gap: 12 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <h3 style={{ fontSize: 19 }}><Activity size={17} style={{ verticalAlign: "middle" }} /> Daily Meal Plan Summary</h3>
            <input type="date" className="input" style={{ width: 170 }} value={targetDate} onChange={(e) => setTargetDate(e.target.value)} />
          </div>
          <div className="grid grid-4">
            <div className="card-ivory" style={{ padding: 12 }}>
              <div className="label">Calories</div>
              <div style={{ fontSize: 22, fontWeight: 700 }}>{daily.totals.calories_kcal} / {daily.calorie_target} kcal</div>
            </div>
            <div className="card-ivory" style={{ padding: 12 }}>
              <div className="label">Protein</div>
              <div style={{ fontSize: 22, fontWeight: 700 }}>{daily.totals.protein_g} / {daily.protein_target_g} g</div>
            </div>
            <div className="card-ivory" style={{ padding: 12 }}>
              <div className="label">Carbohydrates &amp; Fiber</div>
              <div style={{ fontSize: 18, fontWeight: 700 }}>{daily.totals.carbs_g}g / {daily.totals.fiber_g}g fiber</div>
            </div>
            <div className="card-ivory" style={{ padding: 12 }}>
              <div className="label">Fat &amp; Sodium</div>
              <div style={{ fontSize: 18, fontWeight: 700 }}>{daily.totals.fat_g}g / {daily.totals.sodium_mg}mg</div>
            </div>
          </div>
          <div className="alert alert-info">{daily.disclaimer}</div>
        </div>
      )}

      <div className="card grid" style={{ gap: 14 }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "end" }}>
          <div style={{ flex: 1, minWidth: 220 }}>
            <label className="label">Inspect Recipe Breakdown</label>
            <select className="select" value={selectedRecipeId} onChange={(e) => setSelectedRecipeId(Number(e.target.value))}>
              {recipes.map((r) => (
                <option key={r.id} value={r.id}>{r.name}</option>
              ))}
            </select>
          </div>
          <div style={{ width: 120 }}>
            <label className="label">Servings</label>
            <input type="number" className="input" min={1} max={20} value={servings} onChange={(e) => setServings(Math.max(1, Number(e.target.value)))} />
          </div>
        </div>

        {recipeAnalysis && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Ingredient</th><th>Qty</th><th>Est. Grams</th><th>Calories</th><th>Protein</th><th>Carbs</th><th>Fat</th><th>Fiber</th></tr>
              </thead>
              <tbody>
                {recipeAnalysis.ingredient_breakdown.map((b: any, idx: number) => (
                  <tr key={idx}>
                    <td><strong>{b.ingredient_name}</strong></td>
                    <td>{b.quantity} {b.unit}</td>
                    <td>{b.estimated_grams}g</td>
                    <td>{b.calories_kcal}</td>
                    <td>{b.protein_g}g</td>
                    <td>{b.carbs_g}g</td>
                    <td>{b.fat_g}g</td>
                    <td>{b.fiber_g}g</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
