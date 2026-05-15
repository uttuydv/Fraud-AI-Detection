import { useEffect, useState } from "react";
import api from "../services/api";
import {
  BarChart, Bar, PieChart, Pie, Cell, ResponsiveContainer,
  XAxis, YAxis, Tooltip, CartesianGrid, Legend,
} from "recharts";

const COLORS = ["#4f8cff", "#22d3ee", "#10b981", "#f59e0b", "#ef4444", "#a855f7", "#ec4899"];

export default function Analytics() {
  const [data, setData] = useState(null);
  const [days, setDays] = useState(30);

  useEffect(() => {
    api.get(`/api/analytics/trends?days=${days}`).then((r) => setData(r.data));
  }, [days]);

  if (!data) return <p>Loading analytics...</p>;

  return (
    <>
      <h2>Fraud analytics</h2>
      <p className="subtitle">Visual fraud-trend reports and behaviour insights.</p>

      <div className="row" style={{ marginBottom: 16 }}>
        {[7, 14, 30, 90].map((d) => (
          <button key={d} className={`btn ${days === d ? "" : "secondary"}`} onClick={() => setDays(d)}>{d}d</button>
        ))}
      </div>

      <div className="grid cols-2">
        <div className="card">
          <h3>Fraud by merchant category</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={data.by_category}>
              <CartesianGrid stroke="#1f2d4d" strokeDasharray="3 3" />
              <XAxis dataKey="category" stroke="#8a9ab8" fontSize={11} angle={-25} textAnchor="end" height={70} />
              <YAxis stroke="#8a9ab8" fontSize={11} />
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
              <Bar dataKey="fraud_count" fill="#ef4444" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card">
          <h3>Geo-distribution of fraud</h3>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={data.by_country} dataKey="fraud_count" nameKey="country" outerRadius={90} label>
                {data.by_country.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card" style={{ gridColumn: "span 2" }}>
          <h3>Volume & fraud trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={data.by_day}>
              <CartesianGrid stroke="#1f2d4d" strokeDasharray="3 3" />
              <XAxis dataKey="date" stroke="#8a9ab8" fontSize={11} />
              <YAxis stroke="#8a9ab8" fontSize={11} />
              <Tooltip contentStyle={{ background: "#152037", border: "1px solid #1f2d4d" }} />
              <Legend />
              <Bar dataKey="total" fill="#4f8cff" name="Total" radius={[6, 6, 0, 0]} />
              <Bar dataKey="fraud" fill="#ef4444" name="Fraud" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  );
}
