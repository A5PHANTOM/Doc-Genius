import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { getRun } from "../api/client";
import { useRunSocket } from "../hooks/useRunSocket";
import AgentCard from "../components/AgentCard";
import ReviewStepper from "../components/ReviewStepper";
import LiveFeed from "../components/LiveFeed";

const AGENTS = ["explorer", "writer", "reviewer"];

export default function LiveRun() {
  const { id } = useParams();
  const navigate = useNavigate();
  const runId = Number(id);
  const [run, setRun] = useState(null);
  const [agentStatuses, setAgentStatuses] = useState({
    explorer: "idle",
    writer: "idle",
    reviewer: "idle",
  });
  const [agentDetails, setAgentDetails] = useState({
    explorer: "",
    writer: "",
    reviewer: "",
  });
  const [reviewRounds, setReviewRounds] = useState([]);

  const { connected, events, clearEvents } = useRunSocket(runId);

  useEffect(() => {
    getRun(runId).then(setRun).catch(() => {});
  }, [runId]);

  useEffect(() => {
    if (run && run.status !== "running") {
      clearEvents();
    }
  }, [run?.status]);

  useEffect(() => {
    for (const ev of events) {
      if (ev.event === "agent_status") {
        setAgentStatuses((s) => ({ ...s, [ev.agent]: ev.status }));
        setAgentDetails((s) => ({ ...s, [ev.agent]: ev.detail || "" }));
      }
      if (ev.event === "review_round") {
        setReviewRounds((prev) => [...prev, ev]);
      }
      if (ev.event === "run_complete") {
        getRun(runId).then(setRun).catch(() => {});
      }
    }
  }, [events]);

  if (run && ["needs_selection", "needs_review", "approved", "rejected"].includes(run.status)) {
    const title = run.status === "needs_selection" ? "Variants Ready" :
                  run.status === "needs_review" ? "Complete" :
                  run.status === "approved" ? "Approved" : "Rejected";
    return (
      <div className="space-y-6">
        <h1 className="text-xl font-semibold">Run {title}</h1>
        <div className="glass p-6 text-center space-y-3">
          <p className={
            run.status === "needs_selection" ? "text-blue-400" :
            run.status === "needs_review" ? "text-green-400" :
            run.status === "approved" ? "text-green-400" : "text-red-400"
          }>
            {run.status === "needs_selection" && "Choose your preferred documentation style."}
            {run.status === "needs_review" && "Documentation generated successfully."}
            {run.status === "approved" && "Documentation was approved and written."}
            {run.status === "rejected" && "This run was rejected."}
          </p>
          <button
            onClick={() => navigate(`/runs/${runId}/result`)}
            className="px-4 py-2 rounded-lg bg-accent text-black text-sm font-semibold hover:brightness-110 transition-all"
          >
            {run.status === "needs_selection" ? "Pick a Variant" :
             run.status === "needs_review" ? "Review & Approve" : "View Result"}
          </button>
        </div>
      </div>
    );
  }

  if (run && run.status === "failed") {
    return (
      <div className="space-y-6">
        <h1 className="text-xl font-semibold">Run Failed</h1>
        <div className="glass p-6 text-center">
          <p className="text-red-400">An error occurred during documentation generation.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Run #{runId}</h1>
        <span className={`text-xs px-2 py-1 rounded ${
          connected ? "bg-green-900/40 text-green-300" : "bg-red-900/40 text-red-300"
        }`}>
          {connected ? "connected" : "disconnected"}
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {AGENTS.map((agent) => (
          <AgentCard
            key={agent}
            name={agent}
            status={agentStatuses[agent]}
            detail={agentDetails[agent]}
          />
        ))}
      </div>

      <ReviewStepper rounds={reviewRounds} />
      <LiveFeed events={events} />
    </div>
  );
}
