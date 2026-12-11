"""Prompt templates for each stage of the strategic opportunity pipeline.

Each stage function returns the user-turn text sent to Claude for that
stage. Stages 02-05 use the web_search tool; Claude is instructed to
always return a single JSON object as the final content block so the
backend can parse it deterministically.
"""

JSON_ONLY_RULE = (
    "Respond with ONE JSON object only — no prose before or after it, "
    "no markdown code fences. If you used web search, fold the findings "
    "and source URLs into the JSON fields described below."
)


def stage1_business_inputs(website: str, business_context: str, objectives: str, geography: str) -> str:
    return f"""You are a strategy analyst. A user wants a strategic market-opportunity
assessment built around this website: {website}

User-supplied context (may be partial or empty — infer sensibly from the
website itself where context is missing, and say what you inferred):
- Business context: {business_context or "(not provided — infer from the website)"}
- Objectives for this research: {objectives or "(not provided — infer likely objectives)"}
- Geography of interest: {geography or "(not provided — infer from the website)"}

Research the website (use web search) and produce Stage 01: Business & Research Inputs.

{JSON_ONLY_RULE}

JSON schema:
{{
  "company_name": string,
  "website": string,
  "business_context": string,  // what the business does, model, stage
  "product": string,           // core product/service lines
  "geography": string,         // primary markets/regions served or targeted
  "objectives": string,        // the strategic question this research should answer
  "evidence": [ {{"finding": string, "source_url": string}} ],  // facts gathered about the business itself
  "assumptions_made": [string]  // anything you inferred rather than were told
}}"""


def stage2_research(business_inputs_json: str) -> str:
    return f"""You are a market research analyst. Using the business profile below
(Stage 01 output), run Stage 02: Research Planning & Evidence Collection.

Use web search extensively and cite a source URL for every evidence item.
Cover all nine research areas: industry, market sizing, demand, customer,
competition, trends, market gaps, commercial (pricing/monetization/unit
economics signals), and risk.

Business profile (Stage 01):
{business_inputs_json}

{JSON_ONLY_RULE}

JSON schema:
{{
  "industry": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "market_sizing": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "demand": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "customer": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "competition": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "trends": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "market_gaps": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "commercial": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "risk": {{"summary": string, "evidence": [{{"finding": string, "source_url": string}}]}},
  "research_integrity_notes": string  // gaps, conflicting sources, low-confidence areas
}}"""


def stage3_opportunity_synthesis(business_inputs_json: str, research_json: str) -> str:
    return f"""You are a strategy consultant synthesizing opportunities. Using the
business profile and research below, produce Stage 03: Opportunity
Synthesis Engine.

Generate 3-6 distinct opportunity hypotheses. For each: state the
hypothesis, its business implications, and a genuine counter-thesis (the
strongest reasonable argument against it). Score commercial attractiveness
1-10 with rationale. Separately assess research confidence 1-10 based on
evidence quality/quantity gathered in Stage 02.

Business profile (Stage 01):
{business_inputs_json}

Research (Stage 02):
{research_json}

{JSON_ONLY_RULE}

JSON schema:
{{
  "opportunities": [
    {{
      "id": string,
      "hypothesis": string,
      "business_implications": string,
      "counter_thesis": string,
      "commercial_attractiveness_score": number,  // 1-10
      "commercial_attractiveness_rationale": string,
      "evidence_confidence_score": number,  // 1-10
      "evidence_confidence_rationale": string
    }}
  ],
  "synthesis_notes": string
}}"""


def stage4_decision_gates(business_inputs_json: str, research_json: str, synthesis_json: str) -> str:
    return f"""You are a strategy decision-review board. Using everything gathered so
far, evaluate each opportunity against Stage 04: Critical Decision Gates.

For each opportunity, score 1-5 (5 = strongly passes) on four gates:
feasibility, demand validation, risk, and organisational fit — with a
one-line rationale per gate grounded in the evidence above. Do not
invent new evidence; if a gate can't be assessed from available
evidence, score it low and say why.

Business profile (Stage 01):
{business_inputs_json}

Research (Stage 02):
{research_json}

Opportunity synthesis (Stage 03):
{synthesis_json}

{JSON_ONLY_RULE}

JSON schema:
{{
  "gate_assessments": [
    {{
      "opportunity_id": string,
      "feasibility": {{"score": number, "rationale": string}},
      "demand_validation": {{"score": number, "rationale": string}},
      "risk": {{"score": number, "rationale": string}},
      "organisational_fit": {{"score": number, "rationale": string}}
    }}
  ]
}}"""


def stage5_strategic_decision(business_inputs_json: str, synthesis_json: str, gates_json: str) -> str:
    return f"""You are the decision-maker closing out this assessment. Using the
opportunity synthesis and gate scores below, issue Stage 05: Strategic
Decision for each opportunity — exactly one of GO, VALIDATE, HOLD, or
NO-GO — plus a short justification and, for VALIDATE, the specific
evidence or test that would resolve the uncertainty.

Opportunity synthesis (Stage 03):
{synthesis_json}

Gate assessments (Stage 04):
{gates_json}

{JSON_ONLY_RULE}

JSON schema:
{{
  "decisions": [
    {{
      "opportunity_id": string,
      "decision": "GO" | "VALIDATE" | "HOLD" | "NO-GO",
      "justification": string,
      "what_would_change_this": string  // evidence/test needed, or "n/a" for GO/NO-GO
    }}
  ],
  "overall_recommendation": string  // 2-3 sentence executive summary across all opportunities
}}"""


def stage6_human_review_reconciliation(full_report_json: str, human_feedback: str) -> str:
    return f"""You are reconciling human review feedback into a strategic research
report. A human reviewer has challenged findings, corrected evidence, or
questioned hypotheses in this report. Identify exactly which modules
(business_inputs, research, opportunity_synthesis, decision_gates,
strategic_decision) are affected by each piece of feedback, and how.

Full report so far:
{full_report_json}

Human reviewer feedback:
{human_feedback}

{JSON_ONLY_RULE}

JSON schema:
{{
  "feedback_items": [
    {{
      "feedback": string,
      "affected_modules": [string],  // subset of: business_inputs, research, opportunity_synthesis, decision_gates, strategic_decision
      "disposition": string  // how this should change the affected module(s)
    }}
  ],
  "rerun_plan": [string]  // ordered list of module names that must be rerun, earliest dependency first
}}"""
