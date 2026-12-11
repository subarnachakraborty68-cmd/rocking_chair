const STAGE_LABELS = {
  business_inputs: "01 · Business & Research Inputs",
  research: "02 · Research Planning & Evidence Collection",
  opportunity_synthesis: "03 · Opportunity Synthesis Engine",
  decision_gates: "04 · Critical Decision Gates",
  strategic_decision: "05 · Strategic Decision",
};
const STAGE_ORDER = Object.keys(STAGE_LABELS);

let currentJobId = null;
let pollTimer = null;

const form = document.getElementById("research-form");
const submitBtn = document.getElementById("submit-btn");
const progressPanel = document.getElementById("progress-panel");
const progressList = document.getElementById("progress-list");
const reportPanel = document.getElementById("report-panel");
const reviewPanel = document.getElementById("review-panel");
const reviewHistory = document.getElementById("review-history");

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  submitBtn.disabled = true;
  submitBtn.textContent = "Starting...";

  const payload = {
    website: document.getElementById("website").value.trim(),
    business_context: document.getElementById("business_context").value.trim(),
    objectives: document.getElementById("objectives").value.trim(),
    geography: document.getElementById("geography").value.trim(),
  };

  try {
    const res = await fetch("/api/research", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Request failed");
    const data = await res.json();
    currentJobId = data.job_id;
    progressPanel.classList.remove("hidden");
    reportPanel.classList.add("hidden");
    reviewPanel.classList.add("hidden");
    renderProgress({ status: "running", stages: {} });
    startPolling();
  } catch (err) {
    alert("Failed to start research: " + err.message);
    submitBtn.disabled = false;
    submitBtn.textContent = "Run Research";
  }
});

function startPolling() {
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(pollJob, 2500);
  pollJob();
}

async function pollJob() {
  if (!currentJobId) return;
  const res = await fetch(`/api/research/${currentJobId}`);
  if (!res.ok) return;
  const job = await res.json();
  renderProgress(job);

  if (job.status === "awaiting_review" || job.status === "complete") {
    clearInterval(pollTimer);
    submitBtn.disabled = false;
    submitBtn.textContent = "Run Research";
    renderReport(job);
    reviewPanel.classList.remove("hidden");
    renderReviewHistory(job);
  } else if (job.status === "error") {
    clearInterval(pollTimer);
    submitBtn.disabled = false;
    submitBtn.textContent = "Run Research";
    reportPanel.classList.remove("hidden");
    reportPanel.innerHTML = `<div class="error-box"><b>Something went wrong:</b> ${escapeHtml(job.error || "unknown error")}</div>`;
  }
}

function renderProgress(job) {
  progressList.innerHTML = "";
  STAGE_ORDER.forEach((stage) => {
    const li = document.createElement("li");
    const dot = document.createElement("span");
    dot.className = "status-dot";
    if (job.stages && job.stages[stage]) {
      dot.classList.add("done");
    } else if (job.current_stage === stage || (job.status === "running" && !job.stages[stage])) {
      dot.classList.add(STAGE_ORDER.indexOf(stage) <= STAGE_ORDER.indexOf(job.current_stage || "") ? "done" : "active");
    }
    if (job.status === "error" && job.current_stage === stage) dot.classList.add("error");
    li.appendChild(dot);
    li.appendChild(document.createTextNode(STAGE_LABELS[stage]));
    progressList.appendChild(li);
  });
}

function renderReport(job) {
  reportPanel.classList.remove("hidden");
  const s = job.stages;
  let html = "";

  if (s.business_inputs) {
    const b = s.business_inputs;
    html += stageWrap("01 · Business & Research Inputs", `
      <p><b>${escapeHtml(b.company_name || "")}</b> &mdash; ${escapeHtml(b.website || "")}</p>
      <p>${escapeHtml(b.business_context || "")}</p>
      <p><b>Product:</b> ${escapeHtml(b.product || "")}</p>
      <p><b>Geography:</b> ${escapeHtml(b.geography || "")}</p>
      <p><b>Objectives:</b> ${escapeHtml(b.objectives || "")}</p>
      ${evidenceList(b.evidence)}
    `);
  }

  if (s.research) {
    const r = s.research;
    const areas = ["industry", "market_sizing", "demand", "customer", "competition", "trends", "market_gaps", "commercial", "risk"];
    let inner = "";
    areas.forEach((a) => {
      if (!r[a]) return;
      inner += `<div style="margin-bottom:1rem"><b>${a.replace("_", " ")}</b><p>${escapeHtml(r[a].summary || "")}</p>${evidenceList(r[a].evidence)}</div>`;
    });
    if (r.research_integrity_notes) inner += `<p><i>${escapeHtml(r.research_integrity_notes)}</i></p>`;
    html += stageWrap("02 · Research Planning & Evidence Collection", inner);
  }

  if (s.opportunity_synthesis) {
    let inner = "";
    (s.opportunity_synthesis.opportunities || []).forEach((o) => {
      inner += `<div class="opportunity-card">
        <h4>${escapeHtml(o.hypothesis || o.id || "")}</h4>
        <p>${escapeHtml(o.business_implications || "")}</p>
        <p><b>Counter-thesis:</b> ${escapeHtml(o.counter_thesis || "")}</p>
        <div class="score-row">
          <span>Commercial attractiveness: <b>${o.commercial_attractiveness_score ?? "?"}/10</b></span>
          <span>Evidence confidence: <b>${o.evidence_confidence_score ?? "?"}/10</b></span>
        </div>
      </div>`;
    });
    html += stageWrap("03 · Opportunity Synthesis Engine", inner);
  }

  if (s.decision_gates) {
    let inner = "";
    (s.decision_gates.gate_assessments || []).forEach((g) => {
      inner += `<div class="opportunity-card">
        <h4>${escapeHtml(g.opportunity_id || "")}</h4>
        <div class="gate-grid">
          ${gateCell("Feasibility", g.feasibility)}
          ${gateCell("Demand", g.demand_validation)}
          ${gateCell("Risk", g.risk)}
          ${gateCell("Org fit", g.organisational_fit)}
        </div>
      </div>`;
    });
    html += stageWrap("04 · Critical Decision Gates", inner);
  }

  if (s.strategic_decision) {
    let inner = `<p>${escapeHtml(s.strategic_decision.overall_recommendation || "")}</p>`;
    (s.strategic_decision.decisions || []).forEach((d) => {
      const badgeClass = (d.decision || "").replace("-", "");
      inner += `<div class="opportunity-card">
        <span class="decision-badge ${badgeClass}">${escapeHtml(d.decision || "")}</span>
        <p><b>${escapeHtml(d.opportunity_id || "")}</b></p>
        <p>${escapeHtml(d.justification || "")}</p>
        ${d.what_would_change_this && d.what_would_change_this !== "n/a" ? `<p><i>What would change this: ${escapeHtml(d.what_would_change_this)}</i></p>` : ""}
      </div>`;
    });
    html += stageWrap("05 · Strategic Decision", inner);
  }

  reportPanel.innerHTML = html;
}

function renderReviewHistory(job) {
  if (!job.review_history || job.review_history.length === 0) {
    reviewHistory.innerHTML = "";
    return;
  }
  reviewHistory.innerHTML = job.review_history.map((r, i) => `
    <div class="review-entry">
      <p><b>Review ${i + 1}:</b> ${escapeHtml(r.feedback)}</p>
      <p><i>Reran: ${r.rerun_stages.join(", ") || "none"}</i></p>
    </div>
  `).join("");
}

document.getElementById("submit-review-btn").addEventListener("click", async () => {
  const feedback = document.getElementById("feedback").value.trim();
  if (!feedback || !currentJobId) return;
  const btn = document.getElementById("submit-review-btn");
  btn.disabled = true;
  btn.textContent = "Reconciling & rerunning...";
  try {
    const res = await fetch(`/api/research/${currentJobId}/review`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ feedback }),
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Request failed");
    const job = await res.json();
    document.getElementById("feedback").value = "";
    renderReport(job);
    renderReviewHistory(job);
  } catch (err) {
    alert("Review failed: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Submit Feedback & Rerun";
  }
});

function stageWrap(title, inner) {
  return `<div class="card stage-block"><h3>${title}</h3>${inner}</div>`;
}

function gateCell(label, g) {
  if (!g) return "";
  return `<div class="gate-cell"><div>${label}</div><div class="num">${g.score ?? "?"}/5</div><div>${escapeHtml(g.rationale || "")}</div></div>`;
}

function evidenceList(evidence) {
  if (!evidence || evidence.length === 0) return "";
  return `<ul class="evidence-list">${evidence.map((e) =>
    `<li>${escapeHtml(e.finding || "")} ${e.source_url ? `(<a href="${escapeHtml(e.source_url)}" target="_blank">source</a>)` : ""}</li>`
  ).join("")}</ul>`;
}

function escapeHtml(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
