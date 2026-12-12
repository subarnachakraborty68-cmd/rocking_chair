"""Builds a Word (.docx) version of a finished research report."""
from __future__ import annotations

import io

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import RGBColor

RESEARCH_AREAS = ["industry", "market_sizing", "demand", "customer", "competition", "trends", "market_gaps", "commercial", "risk"]

DECISION_COLORS = {
    "GO": RGBColor(0x15, 0x80, 0x3D),
    "VALIDATE": RGBColor(0xA1, 0x60, 0x07),
    "HOLD": RGBColor(0x6B, 0x72, 0x80),
    "NO-GO": RGBColor(0xB9, 0x1C, 0x1C),
}


def _heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    return h


def _evidence_list(doc, evidence):
    for item in evidence or []:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item.get("finding", ""))
        if item.get("source_url"):
            p.add_run(f"  ({item['source_url']})").italic = True


def build_report_docx(job: dict) -> bytes:
    stages = job.get("stages", {})
    b = stages.get("business_inputs", {})
    r = stages.get("research", {})
    o = stages.get("opportunity_synthesis", {})
    g = stages.get("decision_gates", {})
    d = stages.get("strategic_decision", {})

    doc = Document()

    title = doc.add_heading(b.get("company_name") or job.get("website", "Market Opportunity Report"), level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub = doc.add_paragraph(b.get("website", job.get("website", "")))
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sub.runs[0].italic = True

    # --- Decision ---
    if d:
        _heading(doc, "Strategic Decision")
        doc.add_paragraph(d.get("overall_recommendation", ""))
        gates_by_id = {ga["opportunity_id"]: ga for ga in g.get("gate_assessments", [])} if g else {}
        for dec in d.get("decisions", []):
            p = doc.add_paragraph()
            run = p.add_run(f"{dec.get('decision', '')}  ")
            run.bold = True
            run.font.color.rgb = DECISION_COLORS.get(dec.get("decision", ""), RGBColor(0, 0, 0))
            p.add_run(dec.get("opportunity_id", "")).bold = True
            doc.add_paragraph(dec.get("justification", ""))
            if dec.get("what_would_change_this") and dec["what_would_change_this"] != "n/a":
                note = doc.add_paragraph()
                note.add_run("What would change this: ").italic = True
                note.add_run(dec["what_would_change_this"]).italic = True

    # --- Business context ---
    if b:
        _heading(doc, "Business Context")
        doc.add_paragraph(b.get("business_context", ""))
        doc.add_paragraph(f"Product: {b.get('product', '')}")
        doc.add_paragraph(f"Geography: {b.get('geography', '')}")
        doc.add_paragraph(f"Objectives: {b.get('objectives', '')}")
        if b.get("evidence"):
            _heading(doc, "Evidence", level=3)
            _evidence_list(doc, b["evidence"])
        if b.get("assumptions_made"):
            note = doc.add_paragraph()
            note.add_run("Assumptions made: " + "; ".join(b["assumptions_made"])).italic = True

    # --- Research ---
    if r:
        _heading(doc, "Market Research")
        for area in RESEARCH_AREAS:
            block = r.get(area)
            if not block:
                continue
            _heading(doc, area.replace("_", " ").title(), level=2)
            doc.add_paragraph(block.get("summary", ""))
            _evidence_list(doc, block.get("evidence"))
        if r.get("research_integrity_notes"):
            note = doc.add_paragraph()
            note.add_run("Research integrity notes: ").italic = True
            note.add_run(r["research_integrity_notes"]).italic = True

    # --- Opportunity synthesis ---
    if o:
        _heading(doc, "Opportunity Synthesis")
        for op in o.get("opportunities", []):
            _heading(doc, op.get("hypothesis", op.get("id", "")), level=2)
            doc.add_paragraph(op.get("business_implications", ""))
            counter = doc.add_paragraph()
            counter.add_run("Counter-thesis: ").bold = True
            counter.add_run(op.get("counter_thesis", ""))
            scores = doc.add_paragraph()
            scores.add_run(
                f"Commercial attractiveness: {op.get('commercial_attractiveness_score', '?')}/10"
                f"   |   Evidence confidence: {op.get('evidence_confidence_score', '?')}/10"
            ).italic = True

    # --- Decision gates ---
    if g:
        _heading(doc, "Critical Decision Gates")
        for ga in g.get("gate_assessments", []):
            _heading(doc, ga.get("opportunity_id", ""), level=2)
            table = doc.add_table(rows=1, cols=3)
            table.style = "Light Grid Accent 1"
            hdr = table.rows[0].cells
            hdr[0].text, hdr[1].text, hdr[2].text = "Gate", "Score", "Rationale"
            for gate_name, key in [("Feasibility", "feasibility"), ("Demand validation", "demand_validation"), ("Risk", "risk"), ("Organisational fit", "organisational_fit")]:
                gate = ga.get(key, {})
                row = table.add_row().cells
                row[0].text = gate_name
                row[1].text = str(gate.get("score", "?"))
                row[2].text = gate.get("rationale", "")
            doc.add_paragraph()

    # --- Review history ---
    reviews = job.get("review_history", [])
    if reviews:
        _heading(doc, "Human Review History")
        for i, rev in enumerate(reviews, 1):
            _heading(doc, f"Review {i}", level=3)
            doc.add_paragraph(rev.get("feedback", ""))
            note = doc.add_paragraph()
            note.add_run("Reran: " + ", ".join(rev.get("rerun_stages", []) or ["none"])).italic = True

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
