import React, { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Clock, Flame } from "lucide-react";
import { apiRequest } from "../api/client";
import type { Recipe } from "../types";

export const RecipeDetailPage: React.FC = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [recipe, setRecipe] = useState<Recipe | null>(null);
  const [nutrition, setNutrition] = useState<any>(null);
  const [servings, setServings] = useState(2);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    Promise.all([
      apiRequest<Recipe>(`/recipes/${id}?servings=${servings}`, {}, true),
      apiRequest<any>(`/nutrition/recipes/${id}?servings=${servings}`, {}, true),
    ])
      .then(([r, n]) => {
        setRecipe(r);
        setNutrition(n);
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, [id, servings]);

  const startCopilot = async () => {
    if (!recipe) return;
    const session = await apiRequest<any>(
      "/copilot/sessions",
      { method: "POST", body: JSON.stringify({ recipe_id: recipe.id, servings }) },
      true
    );
    navigate(`/copilot?session=${session.id}`);
  };

  if (loading) return <div className="card">Loading recipe details...</div>;
  if (error || !recipe) return <div className="alert alert-danger">{error || "Recipe not found."}</div>;

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: 12 }}>
        <button className="btn btn-outline btn-sm" onClick={() => navigate(-1)}>
          <ArrowLeft size={14} /> Back
        </button>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <label className="label" style={{ margin: 0 }}>Servings:</label>
          <input
            type="number"
            className="input"
            style={{ width: 80 }}
            min={1}
            max={20}
            value={servings}
            onChange={(e) => setServings(Math.max(1, Number(e.target.value)))}
          />
          <button className="btn btn-accent btn-sm" onClick={startCopilot}>
            <Flame size={14} /> Launch Cooking Copilot
          </button>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 8 }}>
          <span className="badge badge-sage">{recipe.region}</span>
          <span className="badge badge-amber"><Clock size={12} /> {recipe.total_time_mins} mins</span>
          <span className="badge badge-sage">{recipe.is_vegetarian ? "Vegetarian" : "Egg / Non-Veg"}</span>
        </div>
        <h1 style={{ fontSize: 30, marginBottom: 8 }}>{recipe.name}</h1>
        <p style={{ color: "var(--text-muted)", margin: 0 }}>{recipe.description}</p>
        {recipe.culinary_notes && (
          <div className="alert alert-info" style={{ marginTop: 14 }}>
            <strong>Culinary Note:</strong> {recipe.culinary_notes}
          </div>
        )}
      </div>

      <div className="grid grid-2">
        <div className="card">
          <h3 style={{ fontSize: 19, marginBottom: 12 }}>Ingredients ({servings} servings)</h3>
          <ul style={{ paddingLeft: 18, margin: 0, display: "grid", gap: 8, fontSize: 14 }}>
            {recipe.ingredients.map((ing) => (
              <li key={ing.id}>
                <strong>{ing.quantity} {ing.unit}</strong> {ing.ingredient_name}
                {ing.preparation_note && <span style={{ color: "var(--text-muted)" }}> ({ing.preparation_note})</span>}
                {ing.substitute_suggestions?.length > 0 && (
                  <div style={{ fontSize: 12, color: "var(--sage-600)" }}>
                    Substitutes: {ing.substitute_suggestions.join(", ")}
                  </div>
                )}
              </li>
            ))}
          </ul>
        </div>

        <div className="card">
          <h3 style={{ fontSize: 19, marginBottom: 12 }}>Estimated Nutrition</h3>
          {nutrition && (
            <>
              <div className="grid grid-2" style={{ gap: 10, marginBottom: 12 }}>
                <div className="card-ivory" style={{ padding: 12 }}>
                  <div style={{ fontSize: 11.5, fontWeight: 700, color: "var(--text-muted)" }}>PER SERVING</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{nutrition.per_serving.calories_kcal} kcal</div>
                  <div style={{ fontSize: 12.5 }}>
                    P: {nutrition.per_serving.protein_g}g · C: {nutrition.per_serving.carbs_g}g · F: {nutrition.per_serving.fat_g}g · Fiber: {nutrition.per_serving.fiber_g}g
                  </div>
                </div>
                <div className="card-ivory" style={{ padding: 12 }}>
                  <div style={{ fontSize: 11.5, fontWeight: 700, color: "var(--text-muted)" }}>WHOLE RECIPE ({servings})</div>
                  <div style={{ fontSize: 22, fontWeight: 700 }}>{nutrition.whole_recipe.calories_kcal} kcal</div>
                  <div style={{ fontSize: 12.5 }}>
                    Sugar: {nutrition.whole_recipe.sugar_g}g · Sodium: {nutrition.whole_recipe.sodium_mg}mg
                  </div>
                </div>
              </div>
              <p style={{ fontSize: 11.5, color: "var(--text-muted)", margin: 0 }}>
                {nutrition.disclaimer}
              </p>
            </>
          )}
        </div>
      </div>

      <div className="card">
        <h3 style={{ fontSize: 19, marginBottom: 12 }}>Step-by-Step Instructions</h3>
        <div className="grid" style={{ gap: 12 }}>
          {recipe.instructions.map((s) => (
            <div key={s.id} style={{ padding: 12, borderRadius: 10, background: "var(--bg-ivory)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                <strong>Step {s.step_number}</strong>
                {s.duration_minutes && <span className="badge badge-amber">{s.duration_minutes} mins</span>}
              </div>
              <div style={{ fontSize: 14 }}>{s.instruction_text}</div>
              {s.copilot_tip && (
                <div style={{ fontSize: 12.5, color: "var(--forest-700)", marginTop: 6 }}>
                  Tip: {s.copilot_tip}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
