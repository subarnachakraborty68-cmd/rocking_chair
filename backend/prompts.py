"""Prompt templates for each stage of the strategic opportunity pipeline.

Each stage function returns the user-turn text sent to Claude Code for that
stage. Output structure is enforced separately via --json-schema (see
schemas.py), so these prompts only need to describe the task, not the
output format.
"""


def stage1_business_inputs(website: str, business_context: str, objectives: str, geography: str) -> str:
    return f"""You are a strategy analyst. A user wants a strategic market-opportunity
assessment built around this website: {website}

User-supplied context (may be partial or empty — infer sensibly from the
website itself where context is missing, and note what you inferred in
assumptions_made):
- Business context: {business_context or "(not provided — infer from the website)"}
- Objectives for this research: {objectives or "(not provided — infer likely objectives)"}
- Geography of interest: {geography or "(not provided — infer from the website)"}

Research the website (use web search) and produce Stage 01: Business &
Research Inputs: company name, website, business context (what the
business does, model, stage), product (core product/service lines),
geography (markets served/targeted), objectives (the strategic question
this research should answer), evidence gathered about the business
(each with a source URL), and the list of assumptions you made."""


def stage2_research(business_inputs_json: str) -> str:
    return f"""You are a market research analyst. Using the business profile below
(Stage 01 output), run Stage 02: Research Planning & Evidence Collection.

Use web search extensively and cite a source URL for every evidence item.
Cover all nine research areas: industry, market sizing, demand, customer,
competition, trends, market gaps, commercial (pricing/monetization/unit
economics signals), and risk. For each area give a summary and a list of
evidence (finding + source URL). Also note research_integrity_notes: gaps,
conflicting sources, or low-confidence areas.

Business profile (Stage 01):
{business_inputs_json}"""


def stage3_opportunity_synthesis(business_inputs_json: str, research_json: str) -> str:
    return f"""You are a strategy consultant synthesizing opportunities. Using the
business profile and research below, produce Stage 03: Opportunity
Synthesis Engine.

Generate 3-6 distinct opportunity hypotheses. For each: state the
hypothesis, its business implications, and a genuine counter-thesis (the
strongest reasonable argument against it). Score commercial attractiveness
1-10 with rationale. Separately assess evidence confidence 1-10 based on
evidence quality/quantity gathered in Stage 02. Give each opportunity a
short id.

Business profile (Stage 01):
{business_inputs_json}

Research (Stage 02):
{research_json}"""


def stage4_decision_gates(business_inputs_json: str, research_json: str, synthesis_json: str) -> str:
    return f"""You are a strategy decision-review board. Using everything gathered so
far, evaluate each opportunity (by its id) against Stage 04: Critical
Decision Gates.

For each opportunity, score 1-5 (5 = strongly passes) on four gates:
feasibility, demand_validation, risk, and organisational_fit — with a
one-line rationale per gate grounded in the evidence above. Do not
invent new evidence; if a gate can't be assessed from available
evidence, score it low and say why.

Business profile (Stage 01):
{business_inputs_json}

Research (Stage 02):
{research_json}

Opportunity synthesis (Stage 03):
{synthesis_json}"""


def stage5_strategic_decision(business_inputs_json: str, synthesis_json: str, gates_json: str) -> str:
    return f"""You are the decision-maker closing out this assessment. Using the
opportunity synthesis and gate scores below, issue Stage 05: Strategic
Decision for each opportunity (by its id) — exactly one of GO, VALIDATE,
HOLD, or NO-GO — plus a short justification and, for VALIDATE, the
specific evidence or test that would resolve the uncertainty (use "n/a"
for GO/NO-GO/HOLD).

Opportunity synthesis (Stage 03):
{synthesis_json}

Gate assessments (Stage 04):
{gates_json}

Also give a 2-3 sentence overall_recommendation summarizing across all
opportunities."""


def stage6_human_review_reconciliation(full_report_json: str, human_feedback: str) -> str:
    return f"""You are reconciling human review feedback into a strategic research
report. A human reviewer has challenged findings, corrected evidence, or
questioned hypotheses in this report. Identify exactly which modules
(business_inputs, research, opportunity_synthesis, decision_gates,
strategic_decision) are affected by each piece of feedback, and how. Then
give an ordered rerun_plan: the module names that must be rerun, earliest
dependency first.

Full report so far:
{full_report_json}

Human reviewer feedback:
{human_feedback}"""
