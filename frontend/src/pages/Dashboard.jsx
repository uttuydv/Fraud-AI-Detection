import { useEffect, useMemo, useState } from "react";
import api from "../services/api";
import { openLiveSocket } from "../services/ws";
import StatCard from "../components/StatCard.jsx";
import RiskBadge from "../components/RiskBadge.jsx";
import {
  AreaChart, Area, BarChart, Bar, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend,
} from "recharts";

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [trends, setTrends] = useState(null);
  const [live, setLive] = useState([]);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const [s, t] = await Promise.all([
      api.get("/api/stats"),
      api.get("/api/analytics/trends?days=14"),
    ]);
    setStats(s.data); setTrends(t.data);
  };

  useEffect(() => {
    load();
    const sock = openLiveSocket((msg) => {
      if (msg.type === "transaction") {
        setLive((prev) => [msg.data, ...prev].slice(0, 25));
      }
    });
    return () => sock.close();
  }, []);

  const simulate = async (n) => {
    setBusy(true);
    try {
      await api.post(`/api/simulate/${n}`);
      await load();
    } finally { setBusy(false); }
  };

  const riskData = useMemo(() => {
    if (!trends?.by_risk_level) return [];
    return Object.entries(trends.by_risk_level).map(([k, v]) => ({ name: k, count: v }));
  }, [trends]);

  const riskColors = { LOW: "#10b981", MEDIUM: "#f59e0b", HIGH: "#ef4444", CRITICAL: "#b91c1c" };

  return (
    <>
      <h2>Real-time fraud monitoring</h2>
      <p className="subtitle">
        <span className="live-dot" />Live signals from your transaction stream
      </p>

      <div className="row" style={{ marginBottom: 18 }}>
        <button className="btn" disabled={busy} onClick={() => simulate(10)}>Simulate 10 txns</button>
        <button className="btn secondary" disabled={busy} onClick={() => simulate(50)}>Simulate 50 txns</button>
        <span className="spacer" />
        <span style={{ color: "var(--muted)" }}>Avg risk: {stats?.avg_risk_score ?? "-"}</span>
      </div>

      <div className="grid cols-4" style={{ marginBottom: 24 }}>
        <StatCard title="Total transactions" value={stats?.total_transactions ?? "-"} delta={`${stats?.transactions_today ?? 0} today`} />
        <StatCard title="Fraud detected" value={stats?.total_fraud ?? "-"} delta={`${stats?.fraud_today ?? 0} today`} deltaType="bad" />
        <StatCard
          title="Fraud rate"
          value={`${((stats?.fraud_rate ?? 0) * 100).toFixed(2)}%`}
          delta={(stats?.fraud_rate ?? 0) > 0.05 ? "Above 5% threshold" : "Within normal range"}
          deltaType={(stats?.fraud_rate ?? 0) > 0.05 ? "bad" : "good"}
        />
        <StatCard title="Open alerts" value={stats?.unacknowledged_alerts ?? "-"} delta={`${stats?.total_alerts ?? 0} total`} />
      </div>

      <div className="grid cols-2" style={{ marginBottom: 24 }}>
        <div className="card">
          <h3>Daily volume & fraud (14d)</h3>
          <ResponsiveContainer width="100%" height={260}>
            <AreaChart data={trends?.by_day || []}>
              <defs>
                <linearGradient id="gTotal" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0%" stopColor="#4f8cff" stopOpacity={0.8} />
                  <stop offset="100%" stopColor="#4f8cff" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="gFraud" x1="0" x2="0" y1="0" y2="1">
                  <stop offset="0%" stopColor="#ef4444" stopOpacity={0.8} />
                  <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2d4d" />
              <XAxis dataKey="date" stroke="#8a9ab8" fontSize={11} />
              <YAxis stroke="#8a9ab8" fontSize={11} />
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
              <Legend />
              <Area type="monotone" dataKey="total" stroke="#4f8cff" fill="url(#gTotal)" name="Total" />
              <Area type="monotone" dataKey="fraud" stroke="#ef4444" fill="url(#gFraud)" name="Fraud" />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3>Risk-level distribution</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={riskData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1f2d4d" />
              <XAxis dataKey="name" stroke="#8a9ab8" fontSize={11} />
              <YAxis stroke="#8a9ab8" fontSize={11} />
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
              <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                {riskData.map((d, i) => (
                  <Cell key={i} fill={riskColors[d.name] || "#4f8cff"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <h3><span className="live-dot" />Live transaction feed</h3>
        {live.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>Run a simulation or score a transaction to see it stream in here in real time.</p>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>ID</th><th>Amount</th><th>Category</th><th>Country</th>
                <th>Risk</th><th>Fraud prob.</th><th>Model</th><th>Time</th>
              </tr>
            </thead>
            <tbody>
              {live.map((t) => (
                <tr key={t.transaction_id}>
                  <td><code>{t.transaction_id}</code></td>
                  <td>{Number(t.amount).toLocaleString()}</td>
                  <td>{t.merchant_category}</td>
                  <td>{t.country}</td>
                  <td><RiskBadge level={t.risk_level} /></td>
                  <td>{(t.fraud_probability * 100).toFixed(1)}%</td>
                  <td>{t.model_used}</td>
                  <td>{new Date(t.timestamp).toLocaleTimeString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
