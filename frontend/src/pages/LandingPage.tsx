import React from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CheckCircle2, Cpu, Leaf, ShieldCheck } from "lucide-react";
import { AmmuAvatar, BhojanLogo } from "../components/Brand";
import { useAuth } from "../context/AuthContext";

export const LandingPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div style={{ minHeight: "100vh", background: "var(--bg-ivory)" }}>
      <header
        style={{
          maxWidth: 1200,
          margin: "0 auto",
          padding: "20px 24px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <BhojanLogo size="md" />
        <div style={{ display: "flex", gap: 10 }}>
          {user ? (
            <Link to="/dashboard" className="btn btn-primary">
              Open Kitchen OS <ArrowRight size={16} />
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn btn-outline">
                Sign In
              </Link>
              <Link to="/register" className="btn btn-accent">
                Create Kitchen Twin
              </Link>
            </>
          )}
        </div>
      </header>

      <section style={{ maxWidth: 1200, margin: "0 auto", padding: "36px 24px 64px" }}>
        <div className="grid grid-2" style={{ alignItems: "center", gap: 36 }}>
          <div>
            <span className="badge badge-sage" style={{ marginBottom: 14 }}>
              Intelligent Food. Smarter Living.
            </span>
            <h1 style={{ fontSize: "clamp(2rem, 4vw, 3.1rem)", lineHeight: 1.12, marginBottom: 16 }}>
              Your Household Digital Kitchen Twin — Powered by <span style={{ color: "var(--terracotta-600)" }}>AMMU</span>
            </h1>
            <p style={{ fontSize: 16, color: "var(--text-muted)", marginBottom: 24, maxWidth: 560 }}>
              BHOJAN goes beyond static recipe blogs. It models your real pantry stock, expiry dates,
              INR budget, cooking time, nutrition goals, and family allergies to make explainable
              everyday food decisions for Indian households.
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 12, marginBottom: 24 }}>
              <Link to={user ? "/decision" : "/register"} className="btn btn-primary">
                Launch Kitchen Decision Engine <ArrowRight size={16} />
              </Link>
              <Link to={user ? "/ammu" : "/login"} className="btn btn-outline">
                Meet Ammu, Your Kitchen Companion
              </Link>
            </div>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 16, fontSize: 13, color: "var(--text-muted)" }}>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <CheckCircle2 size={15} color="#1f513b" /> Deterministic INR &amp; quantity math
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <CheckCircle2 size={15} color="#1f513b" /> Hard allergy &amp; diet safety filters
              </span>
              <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                <CheckCircle2 size={15} color="#1f513b" /> 7 Indian culinary traditions
              </span>
            </div>
          </div>

          <div
            className="card"
            style={{
              background: "var(--forest-900)",
              color: "#FAF7F0",
              padding: 26,
              border: "1px solid #294e3d",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16 }}>
              <AmmuAvatar size={42} />
              <div>
                <div style={{ fontWeight: 700, fontSize: 15 }}>Meet AMMU</div>
                <div style={{ fontSize: 12, color: "#9BB5A4" }}>
                  Your Personal Kitchen Companion
                </div>
              </div>
            </div>
            <div
              style={{
                background: "rgba(255,255,255,0.07)",
                borderRadius: 12,
                padding: 14,
                fontSize: 13.5,
                marginBottom: 12,
              }}
            >
              <strong>You:</strong> &ldquo;Ammu, we have potatoes, tomatoes, onions, and rice. 2 people, ₹150 budget, 25 mins.&rdquo;
            </div>
            <div
              style={{
                background: "rgba(200,90,50,0.16)",
                border: "1px solid rgba(200,90,50,0.45)",
                borderRadius: 12,
                padding: 14,
                fontSize: 13.5,
              }}
            >
              <strong>AMMU:</strong> &ldquo;I recommend <strong>Aloo Tamatar Sabzi &amp; Jeera Rice</strong> (25 mins).
              92% of ingredients are already in your pantry, extra spend is ₹0, and it uses your tomatoes expiring in 2 days.&rdquo;
            </div>
          </div>
        </div>

        <div className="grid grid-3" style={{ marginTop: 48 }}>
          <div className="card">
            <Cpu size={22} color="#1f513b" />
            <h3 style={{ marginTop: 10, marginBottom: 6, fontSize: 18 }}>Explainable Decision Engine</h3>
            <p style={{ fontSize: 13.5, color: "var(--text-muted)", margin: 0 }}>
              Evaluates pantry coverage, expiry urgency, cooking time, and INR budget with transparent score breakdowns.
            </p>
          </div>
          <div className="card">
            <ShieldCheck size={22} color="#c85a32" />
            <h3 style={{ marginTop: 10, marginBottom: 6, fontSize: 18 }}>Family Allergy Protection</h3>
            <p style={{ fontSize: 13.5, color: "var(--text-muted)", margin: 0 }}>
              Hard-blocks recipes containing any family member&apos;s declared allergens across Indian regional aliases.
            </p>
          </div>
          <div className="card">
            <Leaf size={22} color="#1f513b" />
            <h3 style={{ marginTop: 10, marginBottom: 6, fontSize: 18 }}>Zero-Waste Kitchen Loop</h3>
            <p style={{ fontSize: 13.5, color: "var(--text-muted)", margin: 0 }}>
              Tracks actual expiry dates separately from estimated freshness and matches expiring produce to rescue meals.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
};
