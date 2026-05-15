import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../services/auth.jsx";

const navItems = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/transactions", label: "Transactions" },
  { to: "/alerts", label: "Alerts" },
  { to: "/predict", label: "Predict" },
  { to: "/analytics", label: "Analytics" },
  { to: "/models", label: "Model Metrics" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <h1>🛡️ FraudGuard AI</h1>
        {navItems.map((n) => (
          <NavLink key={n.to} to={n.to} end={n.end}>{n.label}</NavLink>
        ))}
        <div className="spacer" />
        <div className="user-info">
          <b>{user?.username}</b>
          <span style={{ fontSize: 12, color: "var(--muted)" }}>{user?.email}</span>
          <button className="logout" onClick={logout}>Sign out</button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
