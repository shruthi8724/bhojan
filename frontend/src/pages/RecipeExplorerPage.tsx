import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Clock, Heart, Link2, Plus, Search, Upload } from "lucide-react";
import { apiRequest } from "../api/client";
import type { Recipe } from "../types";

const REGIONS = [
  "all",
  "Telangana",
  "Andhra Pradesh",
  "Tamil Nadu",
  "Karnataka",
  "Kerala",
  "Maharashtra",
  "North Indian",
];

export const RecipeExplorerPage: React.FC = () => {
  const [recipes, setRecipes] = useState<Recipe[]>([]);
  const [q, setQ] = useState("");
  const [region, setRegion] = useState("all");
  const [mealType, setMealType] = useState("all");
  const [vegFilter, setVegFilter] = useState("all");
  const [maxTime, setMaxTime] = useState("");
  const [ingredientsQuery, setIngredientsQuery] = useState("");
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const [mode, setMode] = useState<"browse" | "paste" | "url" | "manual">("browse");
  const [rawText, setRawText] = useState("");
  const [importUrl, setImportUrl] = useState("");
  const [manualName, setManualName] = useState("");
  const [manualRegion, setManualRegion] = useState("Telangana");
  const [manualIngs, setManualIngs] = useState("200 g Potato\n150 g Tomato\n100 g Onion");
  const [manualSteps, setManualSteps] = useState("1. Sauté onions and tomatoes.\n2. Simmer potatoes until tender.");
  const [msg, setMsg] = useState<{ type: string; text: string } | null>(null);

  const loadRecipes = async () => {
    setLoading(true);
    try {
      const p = new URLSearchParams();
      if (q.trim()) p.set("q", q.trim());
      if (region !== "all") p.set("region", region);
      if (mealType !== "all") p.set("meal_type", mealType);
      if (vegFilter === "veg") p.set("vegetarian_only", "true");
      if (vegFilter === "nonveg") p.set("vegetarian_only", "false");
      if (maxTime) p.set("max_time_mins", maxTime);
      if (ingredientsQuery.trim()) p.set("ingredients", ingredientsQuery.trim());
      if (favoritesOnly) p.set("favorites_only", "true");
      const data = await apiRequest<Recipe[]>(`/recipes?${p.toString()}`, {}, true);
      setRecipes(data);
    } catch (err: any) {
      setMsg({ type: "danger", text: err.message });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRecipes();
  }, [region, mealType, vegFilter, favoritesOnly]);

  const toggleFavorite = async (id: number) => {
    await apiRequest(`/recipes/${id}/favorite`, { method: "POST" }, true);
    await loadRecipes();
  };

  const handleParseText = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiRequest<any>(
        "/recipes/parse-text",
        {
          method: "POST",
          body: JSON.stringify({ raw_text: rawText, save_to_library: true }),
        },
        true
      );
      if (res.success && res.saved_recipe) {
        setMsg({ type: "success", text: `Extracted & saved "${res.saved_recipe.name}"!` });
        setRawText("");
        setMode("browse");
        await loadRecipes();
      } else {
        setMsg({ type: "danger", text: res.error_message || "Could not parse text." });
      }
    } catch (err: any) {
      setMsg({ type: "danger", text: err.message });
    }
  };

  const handleImportUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      const res = await apiRequest<any>(
        "/recipes/import-url",
        {
          method: "POST",
          body: JSON.stringify({ url: importUrl.trim(), save_to_library: true }),
        },
        true
      );
      if (res.success && res.saved_recipe) {
        setMsg({ type: "success", text: `Imported "${res.saved_recipe.name}" from URL!` });
        setImportUrl("");
        setMode("browse");
        await loadRecipes();
      } else {
        setMsg({ type: "warn", text: res.error_message || "Could not import URL." });
      }
    } catch (err: any) {
      setMsg({ type: "danger", text: err.message });
    }
  };

  const handleManualCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const combined = `${manualName}\nIngredients:\n${manualIngs}\nInstructions:\n${manualSteps}`;
    try {
      const res = await apiRequest<any>(
        "/recipes/parse-text",
        {
          method: "POST",
          body: JSON.stringify({
            raw_text: combined,
            default_region: manualRegion,
            save_to_library: true,
          }),
        },
        true
      );
      if (res.success) {
        setMsg({ type: "success", text: `Saved recipe "${res.saved_recipe.name}".` });
        setManualName("");
        setMode("browse");
        await loadRecipes();
      }
    } catch (err: any) {
      setMsg({ type: "danger", text: err.message });
    }
  };

  return (
    <div className="grid" style={{ gap: 18 }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
        <div>
          <h1 style={{ fontSize: 28 }}>Recipe Explorer &amp; Intelligence</h1>
          <p style={{ margin: "4px 0 0", color: "var(--text-muted)", fontSize: 13.5 }}>
            Explore regional Indian recipes, search by ingredients, paste text, or import structured recipe URLs.
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <button className={`btn btn-sm ${mode === "browse" ? "btn-primary" : "btn-outline"}`} onClick={() => setMode("browse")}>
            Browse ({recipes.length})
          </button>
          <button className={`btn btn-sm ${mode === "manual" ? "btn-primary" : "btn-outline"}`} onClick={() => setMode("manual")}>
            <Plus size={14} /> Add Manual
          </button>
          <button className={`btn btn-sm ${mode === "paste" ? "btn-primary" : "btn-outline"}`} onClick={() => setMode("paste")}>
            <Upload size={14} /> Paste Text
          </button>
          <button className={`btn btn-sm ${mode === "url" ? "btn-primary" : "btn-outline"}`} onClick={() => setMode("url")}>
            <Link2 size={14} /> Import URL
          </button>
        </div>
      </div>

      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {mode === "paste" && (
        <form onSubmit={handleParseText} className="card grid" style={{ gap: 12 }}>
          <h3 style={{ fontSize: 18 }}>Paste Recipe Text</h3>
          <textarea
            className="textarea"
            rows={8}
            value={rawText}
            onChange={(e) => setRawText(e.target.value)}
            placeholder={"Telangana Tamarind Rice\nIngredients:\n200 g Rice\n20 g Tamarind\nInstructions:\n1. Cook rice for 12 minutes.\n2. Temper mustard, curry leaves, and mix tamarind pulp."}
            required
          />
          <button type="submit" className="btn btn-accent" style={{ justifySelf: "start" }}>
            Extract &amp; Save Recipe
          </button>
        </form>
      )}

      {mode === "url" && (
        <form onSubmit={handleImportUrl} className="card grid" style={{ gap: 12 }}>
          <h3 style={{ fontSize: 18 }}>Import Recipe URL (JSON-LD Schema)</h3>
          <p style={{ margin: 0, fontSize: 13, color: "var(--text-muted)" }}>
            If a site blocks automated extraction or lacks structured Recipe metadata, BHOJAN reports the error transparently and lets you paste the text instead.
          </p>
          <input
            className="input"
            value={importUrl}
            onChange={(e) => setImportUrl(e.target.value)}
            placeholder="https://example.com/indian-recipe"
            required
          />
          <button type="submit" className="btn btn-accent" style={{ justifySelf: "start" }}>
            Fetch &amp; Extract Recipe
          </button>
        </form>
      )}

      {mode === "manual" && (
        <form onSubmit={handleManualCreate} className="card grid" style={{ gap: 12 }}>
          <h3 style={{ fontSize: 18 }}>Add Family Recipe Manually</h3>
          <div className="grid grid-2">
            <div>
              <label className="label">Recipe Name</label>
              <input className="input" value={manualName} onChange={(e) => setManualName(e.target.value)} required />
            </div>
            <div>
              <label className="label">Region</label>
              <select className="select" value={manualRegion} onChange={(e) => setManualRegion(e.target.value)}>
                {REGIONS.filter((r) => r !== "all").map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-2">
            <div>
              <label className="label">Ingredients (one per line)</label>
              <textarea className="textarea" rows={4} value={manualIngs} onChange={(e) => setManualIngs(e.target.value)} />
            </div>
            <div>
              <label className="label">Steps (numbered)</label>
              <textarea className="textarea" rows={4} value={manualSteps} onChange={(e) => setManualSteps(e.target.value)} />
            </div>
          </div>
          <button type="submit" className="btn btn-primary" style={{ justifySelf: "start" }}>
            Save Recipe
          </button>
        </form>
      )}

      <div className="card grid" style={{ gap: 12 }}>
        <div className="grid grid-4">
          <input
            className="input"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search dish name..."
          />
          <input
            className="input"
            value={ingredientsQuery}
            onChange={(e) => setIngredientsQuery(e.target.value)}
            placeholder="Match ingredients (e.g., potato, tomato)"
          />
          <select className="select" value={region} onChange={(e) => setRegion(e.target.value)}>
            {REGIONS.map((r) => (
              <option key={r} value={r}>{r === "all" ? "All Regions" : r}</option>
            ))}
          </select>
          <select className="select" value={mealType} onChange={(e) => setMealType(e.target.value)}>
            <option value="all">All Meals</option>
            <option value="breakfast">Breakfast</option>
            <option value="lunch">Lunch</option>
            <option value="dinner">Dinner</option>
            <option value="snack">Snack</option>
          </select>
        </div>

        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "center" }}>
          <select className="select" style={{ width: 160 }} value={vegFilter} onChange={(e) => setVegFilter(e.target.value)}>
            <option value="all">Veg &amp; Non-Veg</option>
            <option value="veg">Vegetarian Only</option>
            <option value="nonveg">Non-Veg / Egg</option>
          </select>
          <input
            type="number"
            className="input"
            style={{ width: 170 }}
            value={maxTime}
            onChange={(e) => setMaxTime(e.target.value)}
            placeholder="Max mins (e.g. 25)"
          />
          <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13 }}>
            <input type="checkbox" checked={favoritesOnly} onChange={(e) => setFavoritesOnly(e.target.checked)} />
            Favorites only
          </label>
          <button className="btn btn-primary btn-sm" onClick={loadRecipes}>
            <Search size={14} /> Apply Filters
          </button>
        </div>
      </div>

      {loading ? (
        <div className="card">Loading Indian culinary knowledge base...</div>
      ) : recipes.length === 0 ? (
        <div className="card">No recipes matched your filters.</div>
      ) : (
        <div className="grid grid-3">
          {recipes.map((r) => (
            <div key={r.id} className="card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 12 }}>
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                  <span className="badge badge-sage">{r.region}</span>
                  <button
                    onClick={() => toggleFavorite(r.id)}
                    style={{ background: "none", border: "none", cursor: "pointer", padding: 2 }}
                    title="Toggle favorite"
                  >
                    <Heart size={18} color="#c85a32" fill={r.is_favorite ? "#c85a32" : "none"} />
                  </button>
                </div>
                <h3 style={{ fontSize: 18, marginTop: 8, marginBottom: 6 }}>{r.name}</h3>
                <p style={{ fontSize: 13, color: "var(--text-muted)", margin: "0 0 10px" }}>
                  {r.description.slice(0, 120)}{r.description.length > 120 ? "..." : ""}
                </p>
              </div>
              <div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap", fontSize: 12, marginBottom: 10 }}>
                  <span className="badge badge-amber"><Clock size={11} /> {r.total_time_mins}m</span>
                  <span className="badge badge-sage">{r.meal_type}</span>
                  <span className="badge badge-sage">{r.is_vegetarian ? "Veg" : "Egg/Non-Veg"}</span>
                </div>
                <Link to={`/recipes/${r.id}`} className="btn btn-outline btn-sm" style={{ width: "100%" }}>
                  View Details &amp; Cook
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
