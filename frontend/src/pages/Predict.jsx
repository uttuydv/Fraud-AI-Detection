import { useState } from "react";
import api from "../services/api";
import RiskBadge from "../components/RiskBadge.jsx";

const DEFAULTS = {
  amount: 12500.00,
  merchant_category: "online_shopping",
  payment_method: "card_credit",
  device_type: "web_desktop",
  country: "IN",
  hour: 2,
  day_of_week: 5,
  is_weekend: 1,
  transaction_count_1h: 5,
  transaction_count_24h: 18,
  avg_amount_30d: 450,
  amount_to_avg_ratio: 27.7,
  distance_from_home_km: 3200,
  time_since_last_tx_min: 2.5,
  new_device: 1,
  new_merchant: 1,
  ip_risk_score: 0.82,
  model: "xgboost",
};

const CATEGORIES = ["grocery","restaurant","gas_station","online_shopping","electronics","atm_withdrawal","utility","entertainment","travel","healthcare","education","p2p_transfer"];
const PAYMENTS = ["upi","card_credit","card_debit","net_banking","wallet"];
const DEVICES = ["mobile_android","mobile_ios","web_desktop","web_mobile","atm","pos_terminal"];
const COUNTRIES = ["IN","US","GB","AE","SG","NG","RU","CN","BR"];

export default function Predict() {
  const [form, setForm] = useState(DEFAULTS);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const set = (k) => (e) => {
    const v = e.target.type === "number" ? Number(e.target.value) : e.target.value;
    setForm((f) => ({ ...f, [k]: v }));
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setErr(""); setResult(null);
    try {
      const { data } = await api.post("/api/predict", form);
      setResult(data);
    } catch (e) {
      setErr(e?.response?.data?.detail || "Prediction failed");
    } finally { setBusy(false); }
  };

  const probColor = (p) => p > 0.85 ? "#b91c1c" : p > 0.6 ? "#ef4444" : p > 0.3 ? "#f59e0b" : "#10b981";

  return (
    <>
      <h2>Score a transaction</h2>
      <p className="subtitle">Submit a transaction and get a fraud probability, risk score, and AI-generated explanation.</p>

      <div className="grid cols-2">
        <form className="card" onSubmit={submit}>
          {err && <div className="error">{err}</div>}
          <div className="grid cols-2">
            <div className="form-row"><label>Amount</label><input type="number" step="0.01" value={form.amount} onChange={set("amount")} /></div>
            <div className="form-row"><label>Model</label>
              <select value={form.model} onChange={set("model")}>
                <option value="xgboost">XGBoost</option>
                <option value="random_forest">Random Forest</option>
                <option value="ann">Neural Network</option>
              </select>
            </div>
            <div className="form-row"><label>Merchant category</label>
              <select value={form.merchant_category} onChange={set("merchant_category")}>
                {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-row"><label>Payment method</label>
              <select value={form.payment_method} onChange={set("payment_method")}>
                {PAYMENTS.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-row"><label>Device type</label>
              <select value={form.device_type} onChange={set("device_type")}>
                {DEVICES.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-row"><label>Country (geo)</label>
              <select value={form.country} onChange={set("country")}>
                {COUNTRIES.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div className="form-row"><label>Hour (0-23)</label><input type="number" min="0" max="23" value={form.hour} onChange={set("hour")} /></div>
            <div className="form-row"><label>Day of week (0-6)</label><input type="number" min="0" max="6" value={form.day_of_week} onChange={set("day_of_week")} /></div>
            <div className="form-row"><label>Txns last 1h</label><input type="number" value={form.transaction_count_1h} onChange={set("transaction_count_1h")} /></div>
            <div className="form-row"><label>Txns last 24h</label><input type="number" value={form.transaction_count_24h} onChange={set("transaction_count_24h")} /></div>
            <div className="form-row"><label>Avg amount (30d)</label><input type="number" step="0.01" value={form.avg_amount_30d} onChange={set("avg_amount_30d")} /></div>
            <div className="form-row"><label>Amount / avg ratio</label><input type="number" step="0.01" value={form.amount_to_avg_ratio} onChange={set("amount_to_avg_ratio")} /></div>
            <div className="form-row"><label>Distance from home (km)</label><input type="number" step="0.1" value={form.distance_from_home_km} onChange={set("distance_from_home_km")} /></div>
            <div className="form-row"><label>Time since last txn (min)</label><input type="number" step="0.1" value={form.time_since_last_tx_min} onChange={set("time_since_last_tx_min")} /></div>
            <div className="form-row"><label>New device?</label>
              <select value={form.new_device} onChange={set("new_device")}><option value={0}>No</option><option value={1}>Yes</option></select>
            </div>
            <div className="form-row"><label>New merchant?</label>
              <select value={form.new_merchant} onChange={set("new_merchant")}><option value={0}>No</option><option value={1}>Yes</option></select>
            </div>
            <div className="form-row"><label>IP risk score (0-1)</label><input type="number" step="0.01" min="0" max="1" value={form.ip_risk_score} onChange={set("ip_risk_score")} /></div>
          </div>
          <button className="btn" disabled={busy} style={{ marginTop: 8 }}>
            {busy ? "Scoring..." : "Score transaction"}
          </button>
        </form>

        <div className="card">
          <h3>Prediction result</h3>
          {!result ? (
            <p style={{ color: "var(--muted)" }}>Submit the form to see a real-time fraud verdict, risk score, and AI explanation.</p>
          ) : (
            <>
              <div className="row" style={{ alignItems: "baseline" }}>
                <div style={{ fontSize: 42, fontWeight: 700, color: probColor(result.fraud_probability) }}>
                  {(result.fraud_probability * 100).toFixed(1)}%
                </div>
                <RiskBadge level={result.risk_level} />
                <span className="spacer" />
                <span className={`badge ${result.is_fraud_predicted ? "fraud" : "legit"}`}>
                  {result.is_fraud_predicted ? "FRAUD" : "LEGIT"}
                </span>
              </div>
              <div className="risk-bar"><div style={{ width: `${result.fraud_probability * 100}%`, background: probColor(result.fraud_probability) }} /></div>
              <div style={{ color: "var(--muted)", fontSize: 12, marginBottom: 8 }}>
                Risk score: <b style={{ color: "var(--text)" }}>{result.risk_score}</b>
                {" · "}Model: <b style={{ color: "var(--text)" }}>{result.model_used}</b>
                {" · "}ID: <code>{result.transaction_id}</code>
              </div>
              <div className="explanation"><b>AI Explanation</b><br />{result.explanation}</div>
              {result.top_risk_factors?.length > 0 && (
                <>
                  <h3 style={{ marginTop: 18 }}>Top risk factors</h3>
                  <table className="table">
                    <thead><tr><th>Feature</th><th>Weight</th><th>Reason</th></tr></thead>
                    <tbody>
                      {result.top_risk_factors.map((f) => (
                        <tr key={f.feature}>
                          <td><code>{f.feature}</code></td>
                          <td>{f.weight}</td>
                          <td>{f.reason}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </>
              )}
            </>
          )}
        </div>
      </div>
    </>
  );
}
