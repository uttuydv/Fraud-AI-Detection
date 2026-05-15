import { useEffect, useState } from "react";
import api from "../services/api";
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
  BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Legend, ResponsiveContainer,
} from "recharts";

const MODELS = [
  { key: "random_forest", label: "Random Forest", color: "#4f8cff" },
  { key: "xgboost", label: "XGBoost", color: "#22d3ee" },
  { key: "ann", label: "Neural Net", color: "#a855f7" },
];

export default function ModelMetrics() {
  const [data, setData] = useState(null);

  useEffect(() => { api.get("/api/predict/metrics").then((r) => setData(r.data)); }, []);

  if (!data) return <p>Loading...</p>;
  if (!data.loaded || !Object.keys(data.metrics || {}).length) {
    return (
      <>
        <h2>Model performance</h2>
        <div className="card"><p>No metrics available yet. Train models first:</p>
          <pre>cd backend && python -m ml.train</pre>
        </div>
      </>
    );
  }

  const metrics = data.metrics;
  const radarData = ["accuracy", "precision", "recall", "f1", "roc_auc"].map((m) => {
    const row = { metric: m.toUpperCase() };
    MODELS.forEach((mod) => { row[mod.label] = metrics[mod.key]?.[m] || 0; });
    return row;
  });
  const barData = MODELS.map((m) => ({
    name: m.label,
    Accuracy: metrics[m.key]?.accuracy || 0,
    Precision: metrics[m.key]?.precision || 0,
    Recall: metrics[m.key]?.recall || 0,
    F1: metrics[m.key]?.f1 || 0,
    AUC: metrics[m.key]?.roc_auc || 0,
  }));

  return (
    <>
      <h2>Model performance comparison</h2>
      <p className="subtitle">Side-by-side benchmark of Random Forest, XGBoost, and Neural Network on the held-out test set.</p>

      <div className="grid cols-3" style={{ marginBottom: 24 }}>
        {MODELS.map((m) => {
          const mm = metrics[m.key] || {};
          return (
            <div key={m.key} className="card">
              <h3 style={{ color: m.color }}>{m.label}</h3>
              <div style={{ fontSize: 32, fontWeight: 700 }}>{((mm.roc_auc || 0) * 100).toFixed(2)}%</div>
              <div style={{ color: "var(--muted)", fontSize: 12 }}>ROC-AUC</div>
              <table className="table" style={{ marginTop: 12 }}>
                <tbody>
                  <tr><td>Accuracy</td><td>{((mm.accuracy || 0) * 100).toFixed(2)}%</td></tr>
                  <tr><td>Precision</td><td>{((mm.precision || 0) * 100).toFixed(2)}%</td></tr>
                  <tr><td>Recall</td><td>{((mm.recall || 0) * 100).toFixed(2)}%</td></tr>
                  <tr><td>F1 score</td><td>{((mm.f1 || 0) * 100).toFixed(2)}%</td></tr>
                </tbody>
              </table>
            </div>
          );
        })}
      </div>

      <div className="grid cols-2">
        <div className="card">
          <h3>Radar comparison</h3>
          <ResponsiveContainer width="100%" height={300}>
            <RadarChart data={radarData}>
              <PolarGrid stroke="#1f2d4d" />
              <PolarAngleAxis dataKey="metric" stroke="#8a9ab8" />
              <PolarRadiusAxis stroke="#8a9ab8" domain={[0, 1]} />
              {MODELS.map((m) => (
                <Radar key={m.key} dataKey={m.label} stroke={m.color} fill={m.color} fillOpacity={0.25} />
              ))}
              <Legend />
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3>Bar comparison</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={barData}>
              <CartesianGrid stroke="#1f2d4d" strokeDasharray="3 3" />
              <XAxis dataKey="name" stroke="#8a9ab8" />
              <YAxis stroke="#8a9ab8" domain={[0, 1]} />
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
              <Legend />
              <Bar dataKey="Accuracy" fill="#4f8cff" />
              <Bar dataKey="Precision" fill="#22d3ee" />
              <Bar dataKey="Recall" fill="#10b981" />
              <Bar dataKey="F1" fill="#f59e0b" />
              <Bar dataKey="AUC" fill="#a855f7" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  );
}
