export default function AgentCard({ name, status = "idle", detail = "" }) {
  const label = name.charAt(0).toUpperCase() + name.slice(1);

  return (
    <div className={`glass-card p-4 status-${status}`}>
      <div className="flex items-center justify-between mb-1">
        <span className="font-semibold text-sm">{label}</span>
        <span className={`text-xs uppercase tracking-wider ${
          status === "working" ? "text-accent" : status === "done" ? "text-green-400" : "text-dim"
        }`}>
          {status}
        </span>
      </div>
      {detail && <p className="text-xs text-dim mt-1">{detail}</p>}
    </div>
  );
}
