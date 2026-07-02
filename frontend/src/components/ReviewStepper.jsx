export default function ReviewStepper({ rounds = [] }) {
  if (rounds.length === 0) return null;

  return (
    <div className="glass p-4">
      <h3 className="text-sm font-semibold mb-3">Review Loop</h3>
      <div className="flex gap-3 flex-wrap">
        {rounds.map((r, i) => (
          <div
            key={i}
            className={`px-3 py-1.5 rounded text-xs font-mono ${
              r.verdict === "APPROVE"
                ? "bg-green-900/40 text-green-300 border border-green-700"
                : "bg-yellow-900/40 text-yellow-300 border border-yellow-700"
            }`}
          >
            R{r.round}: {r.verdict}
            {r.issues !== undefined && <span className="ml-1 opacity-70">({r.issues} issues)</span>}
          </div>
        ))}
      </div>
    </div>
  );
}
