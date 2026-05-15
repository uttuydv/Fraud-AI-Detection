import { useEffect, useState } from "react";
import api from "../services/api";
import RiskBadge from "../components/RiskBadge.jsx";

export default function Alerts() {
  const [alerts, setAlerts] = useState([]);
  const [showAck, setShowAck] = useState(false);

  const load = async () => {
    const { data } = await api.get(`/api/alerts?limit=200${showAck ? "" : "&unacknowledged=true"}`);
    setAlerts(data);
  };

  useEffect(() => { load(); }, [showAck]);

  const ack = async (id) => {
    await api.post(`/api/alerts/${id}/acknowledge`);
    load();
  };

  return (
    <>
      <h2>Alerts</h2>
      <p className="subtitle">Real-time fraud alerts triggered by high-risk transactions.</p>

      <div className="row" style={{ marginBottom: 16 }}>
        <label style={{ color: "var(--muted)" }}>
          <input type="checkbox" checked={showAck} onChange={(e) => setShowAck(e.target.checked)} />
          {" "}Show acknowledged
        </label>
      </div>

      <div className="card">
        <table className="table">
          <thead>
            <tr>
              <th>Severity</th><th>Transaction</th><th>Message</th>
              <th>Created</th><th></th>
            </tr>
          </thead>
          <tbody>
            {alerts.map((a) => (
              <tr key={a.id}>
                <td><RiskBadge level={a.severity} /></td>
                <td><code>{a.transaction_id}</code></td>
                <td>{a.message}</td>
                <td>{new Date(a.created_at).toLocaleString()}</td>
                <td>
                  {a.acknowledged
                    ? <span style={{ color: "var(--success)" }}>✓ Acked</span>
                    : <button className="btn secondary" onClick={() => ack(a.id)}>Acknowledge</button>}
                </td>
              </tr>
            ))}
            {alerts.length === 0 && (
              <tr><td colSpan={5} style={{ textAlign: "center", color: "var(--muted)" }}>
                No alerts. The system will raise alerts when HIGH or CRITICAL risk transactions occur.
              </td></tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
