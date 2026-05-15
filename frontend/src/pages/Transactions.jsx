import { useEffect, useState } from "react";
import api from "../services/api";
import RiskBadge from "../components/RiskBadge.jsx";

export default function Transactions() {
  const [rows, setRows] = useState([]);
  const [filter, setFilter] = useState("ALL");
  const [fraudOnly, setFraudOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    const params = { limit: 200 };
    if (filter !== "ALL") params.risk_level = filter;
    if (fraudOnly) params.fraud_only = true;
    const { data } = await api.get("/api/transactions", { params });
    setRows(data);
    setLoading(false);
  };

  useEffect(() => { load(); }, [filter, fraudOnly]);

  return (
    <>
      <h2>Transactions</h2>
      <p className="subtitle">Search, filter, and inspect scored transactions.</p>

      <div className="row" style={{ marginBottom: 16 }}>
        {["ALL", "LOW", "MEDIUM", "HIGH", "CRITICAL"].map((l) => (
          <button key={l}
            className={`btn ${filter === l ? "" : "secondary"}`}
            onClick={() => setFilter(l)}>
            {l}
          </button>
        ))}
        <label style={{ marginLeft: 12, color: "var(--muted)" }}>
          <input type="checkbox" checked={fraudOnly} onChange={(e) => setFraudOnly(e.target.checked)} /> Fraud only
        </label>
      </div>

      <div className="card">
        {loading ? "Loading..." : (
          <table className="table">
            <thead>
              <tr>
                <th>Transaction</th><th>Amount</th><th>Category</th>
                <th>Payment</th><th>Country</th><th>Risk</th>
                <th>Probability</th><th>Status</th><th>Model</th><th>Time</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.id}>
                  <td><code>{r.transaction_id}</code></td>
                  <td>{Number(r.amount).toLocaleString()}</td>
                  <td>{r.merchant_category}</td>
                  <td>{r.payment_method}</td>
                  <td>{r.country}</td>
                  <td><RiskBadge level={r.risk_level} /></td>
                  <td>{(r.fraud_probability * 100).toFixed(2)}%</td>
                  <td>
                    <span className={`badge ${r.is_fraud_predicted ? "fraud" : "legit"}`}>
                      {r.is_fraud_predicted ? "FRAUD" : "LEGIT"}
                    </span>
                  </td>
                  <td>{r.model_used}</td>
                  <td>{new Date(r.timestamp).toLocaleString()}</td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr><td colSpan={10} style={{ textAlign: "center", color: "var(--muted)" }}>
                  No transactions yet. Use Predict or simulate from the dashboard.
                </td></tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
