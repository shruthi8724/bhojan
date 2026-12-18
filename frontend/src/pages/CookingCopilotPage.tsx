import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, Flame, Play, Timer } from "lucide-react";
import { apiRequest } from "../api/client";
import type { CookingSession, Recipe } from "../types";

export const CookingCopilotPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [selectedRecipeId, setSelectedRecipeId] = useState<number>(0);
  const [session, setSession] = useState<CookingSession | null>(null);
  const [activeRecipe, setActiveRecipe] = useState<Recipe | null>(null);
  const [question, setQuestion] = useState("");
  const [copilotReply, setCopilotReply] = useState<string>("");
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);

  useEffect(() => {
    apiRequest<Recipe[]>("/recipes", {}, true).then((list) => {
      setRecipes(list);
      if (list.length > 0) setSelectedRecipeId(list[0].id);
    });
    const sessionParam = searchParams.get("session");
    if (sessionParam) {
      apiRequest<CookingSession[]>("/copilot/sessions", {}, true).then((sessions) => {
        const found = sessions.find((s) => s.id === Number(sessionParam));
        if (found) {
          setSession(found);
          apiRequest<Recipe>(`/recipes/${found.recipe_id}?servings=${found.servings}`, {}, true).then(setActiveRecipe);
        }
      });
    }
  }, []);

  useEffect(() => {
    if (secondsLeft === null || secondsLeft <= 0) return;
    const t = setInterval(() => setSecondsLeft((s) => (s && s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(t);
  }, [secondsLeft]);

  const startSession = async () => {
    const s = await apiRequest<CookingSession>(
      "/copilot/sessions",
      { method: "POST", body: JSON.stringify({ recipe_id: selectedRecipeId, servings: 2 }) },
      true
    );
    setSession(s);
    const rec = await apiRequest<Recipe>(`/recipes/${s.recipe_id}?servings=${s.servings}`, {}, true);
    setActiveRecipe(rec);
    setCopilotReply("");
  };

  const changeStep = async (nextStep: number, status?: string) => {
    if (!session) return;
    const updated = await apiRequest<CookingSession>(
      `/copilot/sessions/${session.id}/step`,
      { method: "PATCH", body: JSON.stringify({ current_step: nextStep, status }) },
      true
    );
    setSession(updated);
  };

  const askCopilot = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!session || !question.trim()) return;
    const res = await apiRequest<any>(
      `/copilot/sessions/${session.id}/ask`,
      { method: "POST", body: JSON.stringify({ question: question.trim(), current_step: session.current_step }) },
      true
    );
    setCopilotReply(res.answer);
    setQuestion("");
  };

  const currentStepObj = activeRecipe?.instructions.find((i) => i.step_number === session?.current_step);

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Intelligent Cooking Copilot</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Step-by-step guided cooking with built-in timers, substitution help, and live troubleshooting from Ammu.
        </p>
      </div>

      {!session || !activeRecipe ? (
        <div className="card" style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "end" }}>
          <div style={{ flex: 1, minWidth: 240 }}>
            <label className="label">Choose a Recipe to Cook</label>
            <select className="select" value={selectedRecipeId} onChange={(e) => setSelectedRecipeId(Number(e.target.value))}>
              {recipes.map((r) => (
                <option key={r.id} value={r.id}>{r.name} ({r.total_time_mins} mins)</option>
              ))}
            </select>
          </div>
          <button className="btn btn-accent" onClick={startSession}>
            <Flame size={15} /> Start Guided Session
          </button>
        </div>
      ) : (
        <div className="grid grid-2">
          <div className="card grid" style={{ gap: 14 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3 style={{ fontSize: 20 }}>{activeRecipe.name}</h3>
              <span className="badge badge-sage">{session.status}</span>
            </div>

            {currentStepObj && (
              <div className="card-ivory" style={{ padding: 16 }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: "var(--terracotta-600)", marginBottom: 6 }}>
                  STEP {currentStepObj.step_number} OF {activeRecipe.instructions.length}
                </div>
                <div style={{ fontSize: 16, fontWeight: 600, marginBottom: 10 }}>{currentStepObj.instruction_text}</div>
                {currentStepObj.copilot_tip && (
                  <div style={{ fontSize: 13, color: "var(--forest-700)", marginBottom: 10 }}>
                    <strong>Ammu&apos;s Tip:</strong> {currentStepObj.copilot_tip}
                  </div>
                )}
                {currentStepObj.duration_minutes && (
                  <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                    <button
                      className="btn btn-outline btn-sm"
                      onClick={() => setSecondsLeft(currentStepObj.duration_minutes! * 60)}
                    >
                      <Play size={13} /> Start {currentStepObj.duration_minutes}m Timer
                    </button>
                    {secondsLeft !== null && (
                      <span className="badge badge-amber">
                        <Timer size={13} /> {Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, "0")}
                      </span>
                    )}
                  </div>
                )}
              </div>
            )}

            <div style={{ display: "flex", gap: 8 }}>
              <button
                className="btn btn-outline btn-sm"
                disabled={session.current_step <= 1}
                onClick={() => changeStep(session.current_step - 1)}
              >
                Previous Step
              </button>
              {session.current_step < activeRecipe.instructions.length ? (
                <button
                  className="btn btn-primary btn-sm"
                  onClick={() => changeStep(session.current_step + 1)}
                >
                  Next Step
                </button>
              ) : (
                <button
                  className="btn btn-accent btn-sm"
                  onClick={() => changeStep(session.current_step, "completed")}
                >
                  <CheckCircle2 size={14} /> Finish Cooking
                </button>
              )}
              <button className="btn btn-outline btn-sm" onClick={() => { setSession(null); setActiveRecipe(null); }}>
                Switch Recipe
              </button>
            </div>
          </div>

          <div className="card grid" style={{ gap: 12, alignContent: "start" }}>
            <h3 style={{ fontSize: 18 }}>Ask Copilot While Cooking</h3>
            <form onSubmit={askCopilot} style={{ display: "flex", gap: 8 }}>
              <input
                className="input"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="e.g., What if I don't have ghee? Or gravy is too watery?"
              />
              <button type="submit" className="btn btn-primary btn-sm">Ask</button>
            </form>
            {copilotReply && (
              <div className="alert alert-info" style={{ whiteSpace: "pre-wrap" }}>
                {copilotReply}
              </div>
            )}
            <div style={{ fontSize: 13 }}>
              <strong>Prep Ingredients ({session.servings} servings):</strong>
              <ul style={{ paddingLeft: 18, margin: "6px 0 0" }}>
                {activeRecipe.ingredients.map((i) => (
                  <li key={i.id}>{i.quantity} {i.unit} {i.ingredient_name}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
