const STAGE_LABELS = {
  business_inputs: "Business & Research Inputs",
  research: "Market Research",
  opportunity_synthesis: "Opportunity Synthesis",
  decision_gates: "Critical Decision Gates",
  strategic_decision: "Strategic Decision",
};
const STAGE_ORDER = Object.keys(STAGE_LABELS);
const RESEARCH_AREAS = ["industry", "market_sizing", "demand", "customer", "competition", "trends", "market_gaps", "commercial", "risk"];

let currentJobId = null;
let pollTimer = null;
let sessionRefreshTimer = null;

const intakeView = document.getElementById("intake-view");
const reportView = document.getElementById("report-view");
const form = document.getElementById("research-form");
const submitBtn = document.getElementById("submit-btn");
const progressPanel = document.getElementById("progress-panel");
const progressList = document.getElementById("progress-list");
const intakeError = document.getElementById("intake-error");
const sessionListEl = document.getElementById("session-list");

// ---------- New assessment ----------

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  submitBtn.disabled = true;
  submitBtn.textContent = "Starting...";
  intakeError.classList.add("hidden");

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
    history.replaceState(null, "", `#job=${currentJobId}`);
    progressPanel.classList.remove("hidden");
    renderProgress({ status: "running", stages: {} });
    startPolling();
    refreshSessionList();
  } catch (err) {
    intakeError.classList.remove("hidden");
    intakeError.innerHTML = `<div class="error-box">Failed to start research: ${escapeHtml(err.message)}</div>`;
    submitBtn.disabled = false;
    submitBtn.textContent = "Run Research";
  }
});

document.getElementById("new-session-btn").addEventListener("click", () => {
  reportView.classList.add("hidden");
  intakeView.classList.remove("hidden");
  progressPanel.classList.add("hidden");
  intakeError.classList.add("hidden");
  form.reset();
  currentJobId = null;
  if (pollTimer) clearInterval(pollTimer);
  history.replaceState(null, "", window.location.pathname);
  highlightActiveSession();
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
    showReport(job);
    refreshSessionList();
  } else if (job.status === "error") {
    clearInterval(pollTimer);
    submitBtn.disabled = false;
    submitBtn.textContent = "Run Research";
    intakeError.classList.remove("hidden");
    intakeError.innerHTML = `<div class="error-box"><b>Something went wrong:</b> ${escapeHtml(job.error || "unknown error")}</div>`;
    refreshSessionList();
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

// ---------- Session history sidebar ----------

async function refreshSessionList() {
  try {
    const res = await fetch("/api/research");
    if (!res.ok) return;
    const jobs = await res.json();
    renderSessionList(jobs);
  } catch (_) { /* best-effort */ }
}

function renderSessionList(jobs) {
  if (!jobs || jobs.length === 0) {
    sessionListEl.innerHTML = `<p class="session-empty">No sessions yet.</p>`;
    return;
  }
  sessionListEl.innerHTML = jobs.map((j) => {
    const name = j.company_name || j.website || "Untitled";
    const date = j.created_at ? new Date(j.created_at * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "";
    let dotClass = "hold";
    if (j.status === "running") dotClass = "running";
    else if (j.status === "error") dotClass = "error";
    else if (j.top_decision) dotClass = j.top_decision.replace("-", "");
    return `
      <div class="session-item ${j.job_id === currentJobId ? "active" : ""}" data-job-id="${escapeHtml(j.job_id)}">
        <span class="session-item-name">${escapeHtml(name)}</span>
        <div class="session-item-meta">
          <span class="session-dot ${dotClass}"></span>
          <span class="session-item-date">${date}${j.status === "running" ? " · running" : ""}</span>
        </div>
      </div>
    `;
  }).join("");

  sessionListEl.querySelectorAll(".session-item").forEach((el) => {
    el.addEventListener("click", () => openJob(el.dataset.jobId));
  });
}

function highlightActiveSession() {
  sessionListEl.querySelectorAll(".session-item").forEach((el) => {
    el.classList.toggle("active", el.dataset.jobId === currentJobId);
  });
}

async function openJob(jobId) {
  if (!jobId) return;
  const res = await fetch(`/api/research/${jobId}`);
  if (!res.ok) return;
  const job = await res.json();
  currentJobId = jobId;

  if (job.status === "awaiting_review" || job.status === "complete") {
    if (pollTimer) clearInterval(pollTimer);
    showReport(job);
  } else if (job.status === "running") {
    reportView.classList.add("hidden");
    intakeView.classList.remove("hidden");
    progressPanel.classList.remove("hidden");
    renderProgress(job);
    history.replaceState(null, "", `#job=${jobId}`);
    startPolling();
  } else if (job.status === "error") {
    reportView.classList.add("hidden");
    intakeView.classList.remove("hidden");
    intakeError.classList.remove("hidden");
    intakeError.innerHTML = `<div class="error-box"><b>This run failed:</b> ${escapeHtml(job.error || "unknown error")}</div>`;
    history.replaceState(null, "", `#job=${jobId}`);
  }
  highlightActiveSession();
}

async function loadJobFromHash() {
  const match = window.location.hash.match(/job=([a-f0-9]+)/i);
  if (!match) return;
  await openJob(match[1]);
}

refreshSessionList();
loadJobFromHash();
sessionRefreshTimer = setInterval(refreshSessionList, 15000);

// ---------- Report view ----------

function showReport(job) {
  intakeView.classList.add("hidden");
  reportView.classList.remove("hidden");
  renderReport(job);
  setupNavScroll();
  if (currentJobId) history.replaceState(null, "", `#job=${currentJobId}`);
}

function renderReport(job) {
  const s = job.stages;
  document.getElementById("nav-company").textContent = (s.business_inputs && s.business_inputs.company_name) || job.website;

  const pillEl = document.getElementById("nav-decision-pill");
  const decisions = (s.strategic_decision && s.strategic_decision.decisions) || [];
  if (decisions.length) {
    const top = decisions[0].decision || "";
    pillEl.innerHTML = `<span class="decision-pill ${top.replace("-", "")}">${escapeHtml(top)}</span>`;
  } else {
    pillEl.innerHTML = "";
  }

  renderDecisionSection(s);
  renderContextSection(s.business_inputs);
  renderResearchSection(s.research);
  renderOpportunitiesSection(s.opportunity_synthesis);
  renderGatesSection(s.decision_gates);
  renderReviewHistory(job);
  bindEvidenceToggles(document);
}

function renderDecisionSection(s) {
  const el = document.getElementById("sec-decision");
  if (!s.strategic_decision) { el.innerHTML = ""; return; }
  const d = s.strategic_decision;
  let html = `<div class="decision-hero">
    <h2>Strategic Decision</h2>
    <p>${escapeHtml(d.overall_recommendation || "")}</p>
  </div>
  <div class="decision-grid">`;
  (d.decisions || []).forEach((dec) => {
    const badgeClass = (dec.decision || "").replace("-", "");
    html += `<div class="opportunity-card">
      <span class="decision-badge ${badgeClass}">${escapeHtml(dec.decision || "")}</span>
      <h4>${escapeHtml(dec.opportunity_id || "")}</h4>
      <p>${escapeHtml(dec.justification || "")}</p>
      ${dec.what_would_change_this && dec.what_would_change_this !== "n/a" ? `<p><i>What would change this: ${escapeHtml(dec.what_would_change_this)}</i></p>` : ""}
    </div>`;
  });
  html += `</div>`;
  el.innerHTML = `<h2 class="section-title">Decision</h2>` + html;
}

function renderContextSection(b) {
  const el = document.getElementById("sec-context");
  if (!b) { el.innerHTML = ""; return; }
  el.innerHTML = `
    <h2 class="section-title">Business Context</h2>
    <div class="card">
      <p><b>${escapeHtml(b.company_name || "")}</b> &mdash; <a href="${escapeHtml(b.website || "")}" target="_blank">${escapeHtml(b.website || "")}</a></p>
      <p>${escapeHtml(b.business_context || "")}</p>
      <p><b>Product:</b> ${escapeHtml(b.product || "")}</p>
      <p><b>Geography:</b> ${escapeHtml(b.geography || "")}</p>
      <p><b>Objectives:</b> ${escapeHtml(b.objectives || "")}</p>
      ${evidenceBlock("ctx", b.evidence)}
      ${b.assumptions_made && b.assumptions_made.length ? `<p class="integrity-note">Assumptions made: ${b.assumptions_made.map(escapeHtml).join("; ")}</p>` : ""}
    </div>
  `;
}

function renderResearchSection(r) {
  const el = document.getElementById("sec-research");
  if (!r) { el.innerHTML = ""; return; }

  let tabs = "", panes = "";
  RESEARCH_AREAS.forEach((area, i) => {
    if (!r[area]) return;
    const label = area.replace("_", " ");
    tabs += `<button class="research-tab ${i === 0 ? "on" : ""}" data-pane="pane-${area}">${label}</button>`;
    panes += `<div class="research-pane ${i === 0 ? "on" : ""}" id="pane-${area}">
      <p>${escapeHtml(r[area].summary || "")}</p>
      ${evidenceBlock(area, r[area].evidence)}
    </div>`;
  });

  el.innerHTML = `
    <h2 class="section-title">Market Research</h2>
    <p class="section-lede">Evidence gathered via live web search, grouped by research area.</p>
    <div class="card">
      <div class="research-tabs">${tabs}</div>
      ${panes}
      ${r.research_integrity_notes ? `<p class="integrity-note">${escapeHtml(r.research_integrity_notes)}</p>` : ""}
    </div>
  `;

  el.querySelectorAll(".research-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      el.querySelectorAll(".research-tab").forEach((b) => b.classList.remove("on"));
      el.querySelectorAll(".research-pane").forEach((p) => p.classList.remove("on"));
      btn.classList.add("on");
      document.getElementById(btn.dataset.pane).classList.add("on");
    });
  });
}

function renderOpportunitiesSection(o) {
  const el = document.getElementById("sec-opportunities");
  if (!o) { el.innerHTML = ""; return; }
  let inner = "";
  (o.opportunities || []).forEach((op) => {
    inner += `<div class="opportunity-card">
      <h4>${escapeHtml(op.hypothesis || op.id || "")}</h4>
      <p>${escapeHtml(op.business_implications || "")}</p>
      <p><b>Counter-thesis:</b> ${escapeHtml(op.counter_thesis || "")}</p>
      <div class="score-row">
        <span>Commercial attractiveness: <b>${op.commercial_attractiveness_score ?? "?"}/10</b></span>
        <span>Evidence confidence: <b>${op.evidence_confidence_score ?? "?"}/10</b></span>
      </div>
    </div>`;
  });
  el.innerHTML = `<h2 class="section-title">Opportunity Synthesis</h2>${inner}`;
}

function renderGatesSection(g) {
  const el = document.getElementById("sec-gates");
  if (!g) { el.innerHTML = ""; return; }
  let inner = "";
  (g.gate_assessments || []).forEach((ga) => {
    inner += `<div class="opportunity-card">
      <h4>${escapeHtml(ga.opportunity_id || "")}</h4>
      <div class="gate-grid">
        ${gateCell("Feasibility", ga.feasibility)}
        ${gateCell("Demand", ga.demand_validation)}
        ${gateCell("Risk", ga.risk)}
        ${gateCell("Org fit", ga.organisational_fit)}
      </div>
    </div>`;
  });
  el.innerHTML = `<h2 class="section-title">Critical Decision Gates</h2>${inner}`;
}

function renderReviewHistory(job) {
  const histEl = document.getElementById("review-history");
  if (!job.review_history || job.review_history.length === 0) {
    histEl.innerHTML = "";
    return;
  }
  histEl.innerHTML = job.review_history.map((r, i) => `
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
    refreshSessionList();
  } catch (err) {
    alert("Review failed: " + err.message);
  } finally {
    btn.disabled = false;
    btn.textContent = "Submit Feedback & Rerun";
  }
});

document.getElementById("export-docx-btn").addEventListener("click", () => {
  if (!currentJobId) return;
  window.location.href = `/api/research/${currentJobId}/export.docx`;
});

// ---------- Section tabs scroll-spy ----------

function setupNavScroll() {
  const links = document.querySelectorAll(".nav-link");
  links.forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const topbar = document.getElementById("report-topbar");
      const target = document.getElementById(link.dataset.target);
      const y = target.getBoundingClientRect().top + window.scrollY - topbar.offsetHeight - 16;
      window.scrollTo({ top: y, behavior: "smooth" });
    });
  });

  window.removeEventListener("scroll", onReportScroll);
  window.addEventListener("scroll", onReportScroll);
}

function onReportScroll() {
  const sections = document.querySelectorAll(".report-section");
  let activeId = sections[0] && sections[0].id;
  sections.forEach((sec) => {
    if (sec.getBoundingClientRect().top < 180) activeId = sec.id;
  });
  document.querySelectorAll(".nav-link").forEach((l) => {
    l.classList.toggle("active", l.dataset.target === activeId);
  });
}

// ---------- Helpers ----------

function gateCell(label, g) {
  if (!g) return "";
  return `<div class="gate-cell"><div>${label}</div><div class="num">${g.score ?? "?"}/5</div><div>${escapeHtml(g.rationale || "")}</div></div>`;
}

function evidenceBlock(idPrefix, evidence) {
  if (!evidence || evidence.length === 0) return "";
  const id = `evidence-${idPrefix}`;
  return `
    <button class="evidence-toggle" data-target="${id}">Show ${evidence.length} evidence source${evidence.length > 1 ? "s" : ""} &darr;</button>
    <ul class="evidence-list" id="${id}">${evidence.map((e) =>
      `<li>${escapeHtml(e.finding || "")} ${e.source_url ? `(<a href="${escapeHtml(e.source_url)}" target="_blank">source</a>)` : ""}</li>`
    ).join("")}</ul>
  `;
}

function bindEvidenceToggles(scope) {
  scope.querySelectorAll(".evidence-toggle").forEach((btn) => {
    btn.addEventListener("click", () => {
      const list = document.getElementById(btn.dataset.target);
      const showing = list.classList.toggle("on");
      const count = list.querySelectorAll("li").length;
      btn.textContent = `${showing ? "Hide" : "Show"} ${count} evidence source${count > 1 ? "s" : ""} ${showing ? "↑" : "↓"}`;
    });
  });
}

function escapeHtml(str) {
  if (str == null) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
