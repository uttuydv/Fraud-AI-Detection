export default function RiskBadge({ level }) {
  return <span className={`badge ${level}`}>{level}</span>;
}
