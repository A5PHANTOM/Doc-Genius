import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { createRun } from "../api/client";

export default function NewRun() {
  const navigate = useNavigate();
  const [repoPath, setRepoPath] = useState("");
  const [outputFormat, setOutputFormat] = useState("single_readme");
  const [maxRounds, setMaxRounds] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();
    if (!repoPath.trim()) return;
    setLoading(true);
    setError("");
    try {
      const run = await createRun(repoPath.trim(), outputFormat, maxRounds);
      navigate(`/runs/${run.id}`);
    } catch (err) {
      setError(err.message);
      setLoading(false);
    }
  }

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh]">
      <div className="glass p-8 w-full max-w-md">
        <h1 className="text-xl font-semibold mb-2">New Documentation Run</h1>
        <p className="text-sm text-dim mb-6">
          Generate documentation for any code repository using AI agents.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs text-dim mb-1">Repository Path</label>
            <input
              type="text"
              value={repoPath}
              onChange={(e) => setRepoPath(e.target.value)}
              placeholder="/path/to/repo"
              className="w-full bg-transparent border border-[var(--color-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent transition-colors"
              required
            />
          </div>

          <div>
            <label className="block text-xs text-dim mb-1">Output Format</label>
            <select
              value={outputFormat}
              onChange={(e) => setOutputFormat(e.target.value)}
              className="w-full bg-transparent border border-[var(--color-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent transition-colors"
            >
              <option value="single_readme" className="bg-[#0a0a0a]">Single README</option>
              <option value="per_module" className="bg-[#0a0a0a]">Per Module</option>
              <option value="docusaurus" className="bg-[#0a0a0a]">Docusaurus</option>
            </select>
          </div>

          <div>
            <label className="block text-xs text-dim mb-1">Max Review Rounds</label>
            <select
              value={maxRounds}
              onChange={(e) => setMaxRounds(Number(e.target.value))}
              className="w-full bg-transparent border border-[var(--color-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent transition-colors"
            >
              <option value="1" className="bg-[#0a0a0a]">1</option>
              <option value="2" className="bg-[#0a0a0a]">2</option>
              <option value="3" className="bg-[#0a0a0a]">3</option>
              <option value="5" className="bg-[#0a0a0a]">5</option>
            </select>
          </div>

          {error && <p className="text-red-400 text-xs">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-accent text-black font-semibold text-sm hover:brightness-110 disabled:opacity-50 transition-all"
          >
            {loading ? "Starting..." : "Generate Docs"}
          </button>
        </form>
      </div>
    </div>
  );
}
