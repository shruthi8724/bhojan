import React, { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  BarChart3,
  BookOpen,
  Calendar,
  Cpu,
  Flame,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  Package,
  Settings,
  ShoppingCart,
  Sparkles,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { AmmuAvatar, BhojanLogo } from "./Brand";

const NAV_GROUPS = [
  {
    label: "Kitchen Twin",
    items: [
      { to: "/dashboard", icon: LayoutDashboard, label: "Dashboard" },
      { to: "/pantry", icon: Package, label: "Smart Pantry" },
      { to: "/decision", icon: Cpu, label: "Decision Engine" },
      { to: "/ammu", icon: Sparkles, label: "Ask AMMU" },
    ],
  },
  {
    label: "Culinary & Planning",
    items: [
      { to: "/recipes", icon: BookOpen, label: "Recipe Explorer" },
      { to: "/meal-plans", icon: Calendar, label: "Meal Planner" },
      { to: "/groceries", icon: ShoppingCart, label: "Grocery Optimizer" },
      { to: "/copilot", icon: Flame, label: "Cooking Copilot" },
    ],
  },
  {
    label: "Family & Insights",
    items: [
      { to: "/family", icon: Users, label: "Family Profiles" },
      { to: "/nutrition", icon: Activity, label: "Nutrition" },
      { to: "/waste", icon: Leaf, label: "Waste Prevention" },
      { to: "/analytics", icon: BarChart3, label: "Analytics" },
      { to: "/settings", icon: Settings, label: "Settings" },
    ],
  },
];

export const AppLayout: React.FC = () => {
  const { user, activeHousehold, households, setActiveHouseholdId, logout } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const navigate = useNavigate();

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 8px" }}>
          <NavLink to="/dashboard" onClick={() => setSidebarOpen(false)}>
            <BhojanLogo darkBg size="sm" />
          </NavLink>
          <button
            className="mobile-menu-btn btn btn-sm"
            style={{ background: "transparent", color: "#FAF7F0" }}
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {NAV_GROUPS.map((group) => (
            <div key={group.label}>
              <div className="nav-section-label">{group.label}</div>
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={() => setSidebarOpen(false)}
                    className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
                  >
                    <Icon size={16} />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </div>
          ))}
        </nav>

        <div
          style={{
            marginTop: 14,
            padding: 12,
            borderRadius: 10,
            background: "rgba(255,255,255,0.06)",
            border: "1px solid rgba(255,255,255,0.1)",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 8 }}>
            <AmmuAvatar size={30} />
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: 12.5, fontWeight: 700, color: "#FAF7F0", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                {user?.full_name}
              </div>
              <div style={{ fontSize: 11, color: "#9BB5A4" }}>
                {activeHousehold?.region || "Indian Kitchen"}
              </div>
            </div>
          </div>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="btn btn-sm"
            style={{ width: "100%", background: "rgba(255,255,255,0.1)", color: "#FAF7F0" }}
          >
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <button
              className="mobile-menu-btn btn btn-outline btn-sm"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={18} />
            </button>
            <div>
              <div style={{ fontSize: 13, fontWeight: 700, color: "var(--forest-900)" }}>
                {activeHousehold?.name || "Household Kitchen Twin"}
              </div>
              <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
                Daily budget: ₹{activeHousehold?.daily_budget_inr ?? 300} · Default servings: {activeHousehold?.default_servings ?? 2}
              </div>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            {households.length > 1 && (
              <select
                className="select"
                style={{ width: "auto", minWidth: 160 }}
                value={activeHousehold?.id || ""}
                onChange={(e) => setActiveHouseholdId(Number(e.target.value))}
              >
                {households.map((h) => (
                  <option key={h.id} value={h.id}>
                    {h.name}
                  </option>
                ))}
              </select>
            )}
            <NavLink to="/ammu" className="btn btn-accent btn-sm">
              <Sparkles size={14} /> Ask AMMU
            </NavLink>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
