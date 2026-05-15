export default function StatCard({ title, value, delta, deltaType }) {
  return (
    <div className="card kpi">
      <h3>{title}</h3>
      <div className="value">{value}</div>
      {delta && <div className={`delta ${deltaType || ""}`}>{delta}</div>}
    </div>
  );
}
