import React, { useState } from "react";
import { CheckCircle2, Settings } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export const SettingsPage: React.FC = () => {
  const { user, refreshSession } = useAuth();
  const prefs = user?.preferences;

  const [calTarget, setCalTarget] = useState(prefs?.daily_calorie_target || 2000);
  const [proTarget, setProTarget] = useState(prefs?.daily_protein_target_g || 60);
  const [cookTime, setCookTime] = useState(prefs?.default_cooking_time_mins || 35);
  const [cuisines, setCuisines] = useState((prefs?.preferred_cuisines || ["Telangana", "North Indian"]).join(", "));
  const [ammuTone, setAmmuTone] = useState(prefs?.ammu_tone || "warm_family");
  const [savedMsg, setSavedMsg] = useState("");

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/auth/preferences", {
      method: "PATCH",
      body: JSON.stringify({
        daily_calorie_target: Number(calTarget),
        daily_protein_target_g: Number(proTarget),
        default_cooking_time_mins: Number(cookTime),
        preferred_cuisines: cuisines.split(",").map((s) => s.trim()).filter(Boolean),
        ammu_tone: ammuTone,
      }),
    });
    await refreshSession();
    setSavedMsg("Preferences saved to your BHOJAN profile.");
  };

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>User &amp; Kitchen Settings</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Configure nutrition targets, default cooking constraints, and AMMU&apos;s personality.
        </p>
      </div>

      {savedMsg && (
        <div className="alert alert-success">
          <CheckCircle2 size={16} />
          <span>{savedMsg}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="card grid" style={{ gap: 14, maxWidth: 680 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <Settings size={18} color="#1f513b" />
          <strong>{user?.full_name}</strong>
          <span style={{ color: "var(--text-muted)", fontSize: 13 }}>({user?.email})</span>
        </div>

        <div className="grid grid-3">
          <div>
            <label className="label">Daily Calorie Target (kcal)</label>
            <input type="number" className="input" value={calTarget} onChange={(e) => setCalTarget(Number(e.target.value))} />
          </div>
          <div>
            <label className="label">Daily Protein Target (g)</label>
            <input type="number" className="input" value={proTarget} onChange={(e) => setProTarget(Number(e.target.value))} />
          </div>
          <div>
            <label className="label">Default Max Cook Time (mins)</label>
            <input type="number" className="input" value={cookTime} onChange={(e) => setCookTime(Number(e.target.value))} />
          </div>
        </div>

        <div>
          <label className="label">Preferred Regional Indian Cuisines</label>
          <input className="input" value={cuisines} onChange={(e) => setCuisines(e.target.value)} />
        </div>

        <div>
          <label className="label">AMMU Assistant Style</label>
          <select className="select" value={ammuTone} onChange={(e) => setAmmuTone(e.target.value)}>
            <option value="warm_family">Warm &amp; Caring Family Companion (Default)</option>
            <option value="concise_practical">Concise &amp; Practical</option>
          </select>
        </div>

        <button type="submit" className="btn btn-primary" style={{ justifySelf: "start" }}>
          Save Preferences
        </button>
      </form>
    </div>
  );
};
