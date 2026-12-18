import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertCircle, ArrowRight } from "lucide-react";
import { BhojanLogo } from "../components/Brand";
import { useAuth } from "../context/AuthContext";

const REGIONS = [
  "Telangana",
  "Andhra Pradesh",
  "Tamil Nadu",
  "Karnataka",
  "Kerala",
  "Maharashtra",
  "North Indian",
];

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [householdName, setHouseholdName] = useState("");
  const [region, setRegion] = useState("Telangana");
  const [budget, setBudget] = useState(250);
  const [servings, setServings] = useState(2);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Password must be at least 8 characters long.");
      return;
    }
    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        household_name: householdName.trim() || undefined,
        region,
        daily_budget_inr: Number(budget),
        default_servings: Number(servings),
      });
      navigate("/dashboard");
    } catch (err: any) {
      setError(err.message || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: 20,
        background: "var(--bg-ivory)",
      }}
    >
      <div className="card" style={{ width: "100%", maxWidth: 500, padding: 28 }}>
        <div style={{ marginBottom: 18 }}>
          <Link to="/">
            <BhojanLogo size="md" />
          </Link>
        </div>
        <h2 style={{ fontSize: 24, marginBottom: 6 }}>Set up your Household Kitchen Twin</h2>
        <p style={{ fontSize: 13.5, color: "var(--text-muted)", marginTop: 0, marginBottom: 20 }}>
          Personalize BHOJAN &amp; AMMU for your family&apos;s cuisine, budget, and pantry.
        </p>

        {error && (
          <div className="alert alert-danger" style={{ marginBottom: 16 }}>
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid" style={{ gap: 13 }}>
          <div>
            <label className="label">Full Name</label>
            <input
              className="input"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Ananya Reddy"
              required
            />
          </div>
          <div>
            <label className="label">Email Address</label>
            <input
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ananya@example.com"
              required
            />
          </div>
          <div>
            <label className="label">Password (min 8 chars)</label>
            <input
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 8 characters"
              minLength={8}
              required
            />
          </div>

          <div className="grid grid-2">
            <div>
              <label className="label">Kitchen / Household Name</label>
              <input
                className="input"
                value={householdName}
                onChange={(e) => setHouseholdName(e.target.value)}
                placeholder="Reddy Family Kitchen"
              />
            </div>
            <div>
              <label className="label">Primary Cuisine Region</label>
              <select className="select" value={region} onChange={(e) => setRegion(e.target.value)}>
                {REGIONS.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-2">
            <div>
              <label className="label">Daily Food Budget (₹ INR)</label>
              <input
                type="number"
                className="input"
                min={0}
                value={budget}
                onChange={(e) => setBudget(Number(e.target.value))}
              />
            </div>
            <div>
              <label className="label">Default Household Servings</label>
              <input
                type="number"
                className="input"
                min={1}
                max={20}
                value={servings}
                onChange={(e) => setServings(Number(e.target.value))}
              />
            </div>
          </div>

          <button type="submit" className="btn btn-accent" disabled={submitting} style={{ marginTop: 6 }}>
            {submitting ? "Creating Kitchen Twin..." : "Create Account"} <ArrowRight size={15} />
          </button>
        </form>

        <p style={{ marginTop: 18, fontSize: 13.5, color: "var(--text-muted)", textAlign: "center" }}>
          Already registered?{" "}
          <Link to="/login" style={{ color: "var(--forest-800)", fontWeight: 600 }}>
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
