import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AlertCircle, ArrowRight } from "lucide-react";
import { BhojanLogo } from "../components/Brand";
import { useAuth } from "../context/AuthContext";

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Please enter both email and password.");
      return;
    }
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      navigate("/dashboard");
    } catch (err: any) {
      setError(err.message || "Sign in failed.");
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
      <div className="card" style={{ width: "100%", maxWidth: 440, padding: 28 }}>
        <div style={{ marginBottom: 20 }}>
          <Link to="/">
            <BhojanLogo size="md" />
          </Link>
        </div>
        <h2 style={{ fontSize: 24, marginBottom: 6 }}>Welcome back to your kitchen</h2>
        <p style={{ fontSize: 13.5, color: "var(--text-muted)", marginTop: 0, marginBottom: 20 }}>
          Sign in to access your Household Digital Kitchen Twin and Ammu.
        </p>

        {error && (
          <div className="alert alert-danger" style={{ marginBottom: 16 }}>
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid" style={{ gap: 14 }}>
          <div>
            <label className="label">Email Address</label>
            <input
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="priya@example.com"
              required
            />
          </div>
          <div>
            <label className="label">Password</label>
            <input
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>
          <button type="submit" className="btn btn-primary" disabled={submitting} style={{ marginTop: 4 }}>
            {submitting ? "Signing in..." : "Sign In"} <ArrowRight size={15} />
          </button>
        </form>

        <p style={{ marginTop: 18, fontSize: 13.5, color: "var(--text-muted)", textAlign: "center" }}>
          New to BHOJAN?{" "}
          <Link to="/register" style={{ color: "var(--terracotta-600)", fontWeight: 600 }}>
            Create your household account
          </Link>
        </p>
      </div>
    </div>
  );
};
