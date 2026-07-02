const BASE = "/api";

export async function createRun(repoPath, outputFormat = "single_readme", maxRounds = 3) {
  const res = await fetch(`${BASE}/runs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repo_path: repoPath, output_format: outputFormat, max_rounds: maxRounds }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to create run");
  }
  return res.json();
}

export async function getRuns() {
  const res = await fetch(`${BASE}/runs`);
  if (!res.ok) throw new Error("Failed to fetch runs");
  return res.json();
}

export async function getRun(runId) {
  const res = await fetch(`${BASE}/runs/${runId}`);
  if (!res.ok) throw new Error("Run not found");
  return res.json();
}

export async function getRunDiff(runId, outputPath = "") {
  const params = outputPath ? `?path=${encodeURIComponent(outputPath)}` : "";
  const res = await fetch(`${BASE}/runs/${runId}/diff${params}`);
  if (!res.ok) throw new Error("Failed to fetch diff");
  return res.json();
}

export async function approveRun(runId, { commit = false, push = false, outputPath = null } = {}) {
  const res = await fetch(`${BASE}/runs/${runId}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ commit, push, output_path: outputPath }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to approve");
  }
  return res.json();
}

export async function selectVariant(runId, variantIndex) {
  const res = await fetch(`${BASE}/runs/${runId}/select-variant`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ variant_index: variantIndex }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || "Failed to select variant");
  }
  return res.json();
}

export async function rejectRun(runId) {
  const res = await fetch(`${BASE}/runs/${runId}/reject`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to reject");
  return res.json();
}
