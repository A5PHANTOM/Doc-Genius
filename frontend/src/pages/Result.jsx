import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import ReactDiffViewer from "react-diff-viewer-continued";
import { approveRun, getRun, getRunDiff, rejectRun, selectVariant } from "../api/client";
import MermaidBlock from "../components/MermaidBlock";

function defaultOutputPath(repoPath, format) {
  if (format === "per_module" || format === "docusaurus") {
    return repoPath + "/docs/";
  }
  return repoPath + "/README.md";
}

export default function Result() {
  const { id } = useParams();
  const navigate = useNavigate();
  const runId = Number(id);
  const [run, setRun] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState("");
  const [commit, setCommit] = useState(false);
  const [outputPath, setOutputPath] = useState("");
  const [result, setResult] = useState(null);
  const [diffData, setDiffData] = useState(null);
  const [showDiff, setShowDiff] = useState(false);
  const [selectedVariant, setSelectedVariant] = useState(null);
  const [variantLoading, setVariantLoading] = useState(false);
  const [variantTab, setVariantTab] = useState(0);

  useEffect(() => {
    getRun(runId)
      .then((r) => {
        setRun(r);
        setOutputPath(defaultOutputPath(r.repo_path, r.output_format));
        setLoading(false);
      })
      .catch(() => {
        setError("Run not found");
        setLoading(false);
      });
  }, [runId]);

  useEffect(() => {
    if (run?.status === "needs_review" && run?.final_docs) {
      getRunDiff(runId, outputPath)
        .then((d) => setDiffData(d))
        .catch(() => {});
    }
  }, [run, runId, outputPath]);

  useEffect(() => {
    if (run?.status === "running" && selectedVariant !== null) {
      const interval = setInterval(async () => {
        try {
          const r = await getRun(runId);
          setRun(r);
          if (r.status !== "running") clearInterval(interval);
        } catch {}
      }, 2000);
      return () => clearInterval(interval);
    }
  }, [run?.status, runId, selectedVariant]);

  const handleSelectVariant = useCallback(async (index) => {
    setVariantLoading(true);
    setError("");
    try {
      const res = await selectVariant(runId, index);
      setSelectedVariant(index);
      setRun(res);
    } catch (e) {
      setError(e.message);
    }
    setVariantLoading(false);
  }, [runId]);

  const handleApprove = useCallback(async () => {
    setActionLoading(true);
    setError("");
    try {
      const opts = { commit, push: commit };
      if (outputPath !== defaultOutputPath(run.repo_path, run.output_format)) {
        opts.outputPath = outputPath;
      }
      const res = await approveRun(runId, opts);
      setResult({ type: "approved", data: res });
      setRun(res);
    } catch (e) {
      setError(e.message);
    }
    setActionLoading(false);
  }, [runId, commit, outputPath, run]);

  const handleReject = useCallback(async () => {
    setActionLoading(true);
    setError("");
    try {
      const res = await rejectRun(runId);
      setResult({ type: "rejected" });
      setRun(res);
    } catch (e) {
      setError(e.message);
    }
    setActionLoading(false);
  }, [runId]);

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <p className="text-dim">Loading...</p>
      </div>
    );
  }

  if (error && !run) {
    return (
      <div className="glass p-8 text-center">
        <p className="text-red-400">{error}</p>
        <button
          onClick={() => navigate("/")}
          className="mt-4 px-4 py-2 rounded-lg bg-accent text-black text-sm"
        >
          Back to Home
        </button>
      </div>
    );
  }

  const mdComponents = {
    code({ className, children, ...props }) {
      if (className?.includes("language-mermaid")) {
        return <MermaidBlock chart={String(children)} />;
      }
      return <code className={className} {...props}>{children}</code>;
    },
    pre({ children }) {
      if (children?.type === MermaidBlock) return children;
      return <pre>{children}</pre>;
    },
  };

  const hasDiff = diffData?.existing != null && diffData.existing !== diffData.generated;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Run #{runId}</h1>
        <span className={`text-xs px-2 py-1 rounded ${
          run.status === "needs_selection" ? "bg-blue-900/40 text-blue-300" :
          run.status === "needs_review" ? "bg-yellow-900/40 text-yellow-300" :
          run.status === "approved" ? "bg-green-900/40 text-green-300" :
          run.status === "rejected" ? "bg-red-900/40 text-red-300" :
          "bg-dim/20 text-dim"
        }`}>
          {run.status === "needs_selection" ? "Variant Selection" :
           run.status === "needs_review" ? "Needs Review" :
           run.status}
        </span>
      </div>

      <div className="glass p-4 text-sm text-dim space-y-1">
        <p><span className="text-white">Repo:</span> {run.repo_path}</p>
        <p><span className="text-white">Rounds:</span> {run.rounds_taken} / {run.max_rounds}</p>
        <p><span className="text-white">Format:</span> {run.output_format}</p>
      </div>

      {run.status === "needs_selection" && run.doc_variants?.length > 0 && (
        <div className="glass">
          <div className="p-4 pb-0">
            <h2 className="text-sm font-semibold mb-3 text-dim uppercase tracking-wider">Choose a Documentation Style</h2>
            <div className="flex gap-1 border-b border-[var(--color-border)]">
              {["Standard", "Detailed", "Compact"].slice(0, run.doc_variants.length).map((label, idx) => (
                <button
                  key={idx}
                  onClick={() => setVariantTab(idx)}
                  className={`px-4 py-2 text-xs font-semibold transition-colors rounded-t-lg ${
                    variantTab === idx
                      ? "bg-[var(--color-surface)] text-accent border border-b-0 border-[var(--color-border)]"
                      : "text-dim hover:text-white"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
          <div className="p-4 max-h-[70vh] overflow-auto prose prose-invert prose-sm max-w-none prose-code:text-accent prose-code:bg-white/5 prose-code:px-1 prose-code:rounded prose-headings:text-white prose-a:text-accent">
            <Markdown remarkPlugins={[remarkGfm]} components={mdComponents}>{run.doc_variants[variantTab]}</Markdown>
          </div>
          <div className="p-4 pt-0">
            <button
              onClick={() => handleSelectVariant(variantTab)}
              disabled={variantLoading}
              className="w-full py-2.5 rounded-lg bg-accent text-black font-semibold text-sm hover:brightness-110 disabled:opacity-50 transition-all"
            >
              {variantLoading ? "Selecting..." : `Select "${["Standard", "Detailed", "Compact"][variantTab]}"`}
            </button>
          </div>
        </div>
      )}

      {run.status === "running" && selectedVariant !== null && (
        <div className="glass p-4 text-center">
          <p className="text-dim text-sm">Reviewing selected variant (round {run.rounds_taken + 1}/{run.max_rounds})...</p>
        </div>
      )}

      {result?.type === "approved" && (
        <div className="glass p-4 border border-green-700 bg-green-900/20">
          <p className="text-green-400 text-sm">
            Approved! Documentation written to <code className="text-accent">{result.data.written_to}</code>
            {result.data.committed && <span> and committed to git.</span>}
            {result.data.pushed && <span> Pushed to remote.</span>}
          </p>
        </div>
      )}

      {result?.type === "rejected" && (
        <div className="glass p-4 border border-red-700 bg-red-900/20">
          <p className="text-red-400 text-sm">Run rejected. No files were written.</p>
        </div>
      )}

      {error && <p className="text-red-400 text-sm">{error}</p>}

      {run.status === "needs_review" && hasDiff && (
        <div className="glass">
          <button
            onClick={() => setShowDiff(!showDiff)}
            className="w-full p-3 text-left text-sm font-semibold text-dim hover:text-white transition-colors flex items-center justify-between"
          >
            <span>Diff vs Existing File</span>
            <span className="text-xs">{showDiff ? "Hide" : "Show"}</span>
          </button>
          {showDiff && (
            <div className="border-t border-[var(--color-border)] p-3 overflow-auto max-h-[500px]">
              <ReactDiffViewer
                oldValue={diffData.existing}
                newValue={diffData.generated}
                splitView={true}
                showDiffOnly={false}
                extraLinesSurroundingDiff={3}
                styles={{
                  variables: {
                    light: {
                      diffViewerBackground: "#161616",
                      diffViewerColor: "#e0e0e0",
                      addedBackground: "#1a3a1a",
                      addedColor: "#a0d0a0",
                      removedBackground: "#3a1a1a",
                      removedColor: "#d0a0a0",
                      wordAddedBackground: "#2a5a2a",
                      wordRemovedBackground: "#5a2a2a",
                      addedGutterBackground: "#1a3a1a",
                      removedGutterBackground: "#3a1a1a",
                      gutterBackground: "#1a1a1a",
                      gutterColor: "#6E6E6E",
                      emptyLineBackground: "#161616",
                      codeFoldBackground: "#1a1a1a",
                    },
                  },
                }}
              />
            </div>
          )}
        </div>
      )}

      {run.final_docs && run.status !== "needs_selection" && (
        <div className="glass p-6">
          <h2 className="text-sm font-semibold mb-4 text-dim uppercase tracking-wider">Generated Documentation</h2>
          <div className="prose prose-invert prose-sm max-w-none prose-code:text-accent prose-code:bg-white/5 prose-code:px-1 prose-code:rounded prose-headings:text-white prose-a:text-accent">
            <Markdown remarkPlugins={[remarkGfm]} components={mdComponents}>{run.final_docs}</Markdown>
          </div>
        </div>
      )}

      {run.status === "needs_review" && (
        <div className="glass p-4 space-y-4">
          <div>
            <label className="block text-xs text-dim mb-1">Output Path (optional)</label>
            <input
              type="text"
              value={outputPath}
              onChange={(e) => setOutputPath(e.target.value)}
              placeholder={defaultOutputPath(run.repo_path, run.output_format)}
              className="w-full bg-transparent border border-[var(--color-border)] rounded-lg px-3 py-2 text-sm outline-none focus:border-accent transition-colors font-mono"
            />
          </div>

          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="commit"
              checked={commit}
              onChange={(e) => setCommit(e.target.checked)}
              className="accent-accent"
            />
            <label htmlFor="commit" className="text-sm text-dim">Commit & Push to git</label>
          </div>

          <div className="flex gap-3">
            <button
              onClick={handleApprove}
              disabled={actionLoading}
              className="flex-1 py-2.5 rounded-lg bg-accent text-black font-semibold text-sm hover:brightness-110 disabled:opacity-50 transition-all"
            >
              {actionLoading ? "Processing..." : "Approve & Write"}
            </button>
            <button
              onClick={handleReject}
              disabled={actionLoading}
              className="flex-1 py-2.5 rounded-lg bg-red-900/40 text-red-300 border border-red-800 font-semibold text-sm hover:bg-red-900/60 disabled:opacity-50 transition-all"
            >
              Reject
            </button>
          </div>
        </div>
      )}

      <div className="flex gap-3">
        <button
          onClick={() => navigate(`/runs/${runId}`)}
          className="px-4 py-2 rounded-lg border border-[var(--color-border)] text-sm text-dim hover:text-white transition-colors"
        >
          View Live Run
        </button>
        <button
          onClick={() => navigate("/")}
          className="px-4 py-2 rounded-lg border border-[var(--color-border)] text-sm text-dim hover:text-white transition-colors"
        >
          New Run
        </button>
      </div>
    </div>
  );
}
