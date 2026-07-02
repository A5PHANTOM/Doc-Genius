import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getRuns } from "../api/client";

export default function History() {
  const navigate = useNavigate();
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    getRuns()
      .then((data) => {
        setRuns(data);
        setLoading(false);
      })
      .catch(() => {
        setError("Failed to load runs");
        setLoading(false);
      });
  }, []);

  if (loading) {
    return <p className="text-dim text-center py-20">Loading...</p>;
  }

  if (error) {
    return (
      <div className="glass p-8 text-center">
        <p className="text-red-400">{error}</p>
      </div>
    );
  }

  if (runs.length === 0) {
    return (
      <div className="glass p-8 text-center space-y-4">
        <p className="text-dim">No runs yet.</p>
        <button
          onClick={() => navigate("/")}
          className="px-4 py-2 rounded-lg bg-accent text-black text-sm font-semibold hover:brightness-110 transition-all"
        >
          Create your first run
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Run History</h1>

      <div className="glass overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--color-border)] text-dim text-xs uppercase tracking-wider">
              <th className="text-left p-3 font-medium">ID</th>
              <th className="text-left p-3 font-medium">Repository</th>
              <th className="text-left p-3 font-medium">Date</th>
              <th className="text-center p-3 font-medium">Rounds</th>
              <th className="text-center p-3 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr
                key={run.id}
                onClick={() => navigate(run.status === "needs_review" || run.status === "approved" || run.status === "rejected"
                  ? `/runs/${run.id}/result`
                  : `/runs/${run.id}`
                )}
                className="border-b border-[var(--color-border)] hover:bg-white/5 cursor-pointer transition-colors last:border-none"
              >
                <td className="p-3 font-mono text-dim">{run.id}</td>
                <td className="p-3 max-w-[250px] truncate">{run.repo_path}</td>
                <td className="p-3 text-dim">
                  {new Date(run.created_at).toLocaleDateString(undefined, {
                    month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
                  })}
                </td>
                <td className="p-3 text-center text-dim">
                  {run.rounds_taken}/{run.max_rounds}
                </td>
                <td className="p-3 text-center">
                  <span className={`text-xs px-2 py-0.5 rounded ${
                    run.status === "pending" ? "bg-dim/20 text-dim" :
                    run.status === "running" ? "bg-blue-900/40 text-blue-300" :
                    run.status === "needs_review" ? "bg-yellow-900/40 text-yellow-300" :
                    run.status === "approved" ? "bg-green-900/40 text-green-300" :
                    run.status === "rejected" ? "bg-red-900/40 text-red-300" :
                    "bg-dim/20 text-dim"
                  }`}>
                    {run.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
