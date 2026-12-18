import React, { useState } from "react";
import { Plus, ShieldAlert, Trash2, Users } from "lucide-react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export const FamilyProfilesPage: React.FC = () => {
  const { activeHousehold, refreshSession } = useAuth();
  const [name, setName] = useState("");
  const [ageGroup, setAgeGroup] = useState("adult");
  const [dietType, setDietType] = useState("vegetarian");
  const [spice, setSpice] = useState("medium");
  const [allergensInput, setAllergensInput] = useState("");
  const [restrictionsInput, setRestrictionsInput] = useState("");
  const [cuisinesInput, setCuisinesInput] = useState("Telangana, North Indian");
  const [msg, setMsg] = useState<{ type: string; text: string } | null>(null);

  const [hhBudget, setHhBudget] = useState(activeHousehold?.daily_budget_inr || 300);
  const [hhServings, setHhServings] = useState(activeHousehold?.default_servings || 2);

  if (!activeHousehold) return null;

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const allergens = allergensInput
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
      .map((a) => ({ allergen_name: a, severity: "severe" }));
    const dietary_preferences = restrictionsInput
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
      .map((p) => ({ preference_name: p, preference_type: "restriction", strictness: "strict" }));

    try {
      await apiRequest(
        `/households/${activeHousehold.id}/members`,
        {
          method: "POST",
          body: JSON.stringify({
            name: name.trim(),
            age_group: ageGroup,
            diet_type: dietType,
            spice_tolerance: spice,
            preferred_cuisines: cuisinesInput.split(",").map((s) => s.trim()).filter(Boolean),
            allergens,
            dietary_preferences,
          }),
        }
      );
      setName("");
      setAllergensInput("");
      setRestrictionsInput("");
      setMsg({ type: "success", text: "Household member added to Family Food Intelligence." });
      await refreshSession();
    } catch (err: any) {
      setMsg({ type: "danger", text: err.message });
    }
  };

  const handleDeleteMember = async (memberId: number, memberName: string) => {
    if (!window.confirm(`Remove ${memberName} from household?`)) return;
    await apiRequest(`/households/${activeHousehold.id}/members/${memberId}`, { method: "DELETE" });
    await refreshSession();
  };

  const handleUpdateBudget = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest(`/households/${activeHousehold.id}`, {
      method: "PATCH",
      body: JSON.stringify({
        daily_budget_inr: Number(hhBudget),
        monthly_grocery_budget_inr: Number(hhBudget) * 30,
        default_servings: Number(hhServings),
      }),
    });
    setMsg({ type: "success", text: "Household budget & serving defaults updated." });
    await refreshSession();
  };

  return (
    <div className="grid" style={{ gap: 20 }}>
      <div>
        <h1 style={{ fontSize: 28 }}>Family Food Intelligence</h1>
        <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
          Declare family allergies and dietary rules. BHOJAN strictly blocks any recipe violating a member&apos;s declared allergy.
        </p>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <form onSubmit={handleUpdateBudget} className="card grid grid-3" style={{ alignItems: "end" }}>
        <div>
          <label className="label">Daily Household Budget (₹ INR)</label>
          <input type="number" className="input" value={hhBudget} onChange={(e) => setHhBudget(Number(e.target.value))} />
        </div>
        <div>
          <label className="label">Default Household Servings</label>
          <input type="number" className="input" min={1} value={hhServings} onChange={(e) => setHhServings(Number(e.target.value))} />
        </div>
        <button type="submit" className="btn btn-primary">Save Household Defaults</button>
      </form>

      <form onSubmit={handleAddMember} className="card grid" style={{ gap: 12 }}>
        <h3 style={{ fontSize: 18 }}>Add Household Member</h3>
        <div className="grid grid-4">
          <div>
            <label className="label">Name</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g., Aarav" required />
          </div>
          <div>
            <label className="label">Age Group</label>
            <select className="select" value={ageGroup} onChange={(e) => setAgeGroup(e.target.value)}>
              <option value="child">Child</option>
              <option value="adult">Adult</option>
              <option value="senior">Senior</option>
            </select>
          </div>
          <div>
            <label className="label">Diet Type</label>
            <select className="select" value={dietType} onChange={(e) => setDietType(e.target.value)}>
              <option value="vegetarian">Vegetarian</option>
              <option value="vegan">Vegan</option>
              <option value="eggetarian">Eggetarian</option>
              <option value="non_vegetarian">Non-Vegetarian</option>
              <option value="jain">Jain</option>
            </select>
          </div>
          <div>
            <label className="label">Spice Tolerance</label>
            <select className="select" value={spice} onChange={(e) => setSpice(e.target.value)}>
              <option value="mild">Mild</option>
              <option value="medium">Medium</option>
              <option value="spicy">Spicy</option>
            </select>
          </div>
        </div>
        <div className="grid grid-3">
          <div>
            <label className="label">Allergens (comma-separated)</label>
            <input className="input" value={allergensInput} onChange={(e) => setAllergensInput(e.target.value)} placeholder="e.g., peanut, dairy, egg" />
          </div>
          <div>
            <label className="label">Dietary Restrictions</label>
            <input className="input" value={restrictionsInput} onChange={(e) => setRestrictionsInput(e.target.value)} placeholder="e.g., low_sodium, gluten_free" />
          </div>
          <div>
            <label className="label">Preferred Cuisines</label>
            <input className="input" value={cuisinesInput} onChange={(e) => setCuisinesInput(e.target.value)} />
          </div>
        </div>
        <button type="submit" className="btn btn-accent" style={{ justifySelf: "start" }}>
          <Plus size={15} /> Add Member
        </button>
      </form>

      <div className="grid grid-2">
        {activeHousehold.members.map((m) => (
          <div key={m.id} className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Users size={18} color="#1f513b" />
                <strong style={{ fontSize: 17 }}>{m.name}</strong>
              </div>
              <button className="btn btn-danger btn-sm" onClick={() => handleDeleteMember(m.id, m.name)}>
                <Trash2 size={13} />
              </button>
            </div>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10 }}>
              <span className="badge badge-sage">{m.age_group}</span>
              <span className="badge badge-sage">{m.diet_type}</span>
              <span className="badge badge-amber">Spice: {m.spice_tolerance}</span>
            </div>
            {m.allergens.length > 0 && (
              <div className="alert alert-danger" style={{ padding: "8px 10px", marginBottom: 8 }}>
                <ShieldAlert size={15} />
                <span>
                  <strong>Allergens Blocked:</strong> {m.allergens.map((a) => a.allergen_name).join(", ")}
                </span>
              </div>
            )}
            {m.dietary_preferences.length > 0 && (
              <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                Restrictions: {m.dietary_preferences.map((d) => d.preference_name).join(", ")}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
