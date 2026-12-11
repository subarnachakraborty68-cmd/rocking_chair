"""JSON Schemas passed to `claude --json-schema` for each pipeline stage,
so Claude Code returns validated structured_output instead of free text."""

EVIDENCE_ITEM = {
    "type": "object",
    "properties": {
        "finding": {"type": "string"},
        "source_url": {"type": "string"},
    },
    "required": ["finding", "source_url"],
}

TOPIC_BLOCK = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "evidence": {"type": "array", "items": EVIDENCE_ITEM},
    },
    "required": ["summary", "evidence"],
}

STAGE1_SCHEMA = {
    "type": "object",
    "properties": {
        "company_name": {"type": "string"},
        "website": {"type": "string"},
        "business_context": {"type": "string"},
        "product": {"type": "string"},
        "geography": {"type": "string"},
        "objectives": {"type": "string"},
        "evidence": {"type": "array", "items": EVIDENCE_ITEM},
        "assumptions_made": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["company_name", "website", "business_context", "product", "geography", "objectives", "evidence", "assumptions_made"],
}

STAGE2_SCHEMA = {
    "type": "object",
    "properties": {
        "industry": TOPIC_BLOCK,
        "market_sizing": TOPIC_BLOCK,
        "demand": TOPIC_BLOCK,
        "customer": TOPIC_BLOCK,
        "competition": TOPIC_BLOCK,
        "trends": TOPIC_BLOCK,
        "market_gaps": TOPIC_BLOCK,
        "commercial": TOPIC_BLOCK,
        "risk": TOPIC_BLOCK,
        "research_integrity_notes": {"type": "string"},
    },
    "required": ["industry", "market_sizing", "demand", "customer", "competition", "trends", "market_gaps", "commercial", "risk", "research_integrity_notes"],
}

STAGE3_SCHEMA = {
    "type": "object",
    "properties": {
        "opportunities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "hypothesis": {"type": "string"},
                    "business_implications": {"type": "string"},
                    "counter_thesis": {"type": "string"},
                    "commercial_attractiveness_score": {"type": "number"},
                    "commercial_attractiveness_rationale": {"type": "string"},
                    "evidence_confidence_score": {"type": "number"},
                    "evidence_confidence_rationale": {"type": "string"},
                },
                "required": ["id", "hypothesis", "business_implications", "counter_thesis", "commercial_attractiveness_score", "commercial_attractiveness_rationale", "evidence_confidence_score", "evidence_confidence_rationale"],
            },
        },
        "synthesis_notes": {"type": "string"},
    },
    "required": ["opportunities", "synthesis_notes"],
}

GATE_SCORE = {
    "type": "object",
    "properties": {"score": {"type": "number"}, "rationale": {"type": "string"}},
    "required": ["score", "rationale"],
}

STAGE4_SCHEMA = {
    "type": "object",
    "properties": {
        "gate_assessments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "opportunity_id": {"type": "string"},
                    "feasibility": GATE_SCORE,
                    "demand_validation": GATE_SCORE,
                    "risk": GATE_SCORE,
                    "organisational_fit": GATE_SCORE,
                },
                "required": ["opportunity_id", "feasibility", "demand_validation", "risk", "organisational_fit"],
            },
        }
    },
    "required": ["gate_assessments"],
}

STAGE5_SCHEMA = {
    "type": "object",
    "properties": {
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "opportunity_id": {"type": "string"},
                    "decision": {"type": "string", "enum": ["GO", "VALIDATE", "HOLD", "NO-GO"]},
                    "justification": {"type": "string"},
                    "what_would_change_this": {"type": "string"},
                },
                "required": ["opportunity_id", "decision", "justification", "what_would_change_this"],
            },
        },
        "overall_recommendation": {"type": "string"},
    },
    "required": ["decisions", "overall_recommendation"],
}

STAGE6_SCHEMA = {
    "type": "object",
    "properties": {
        "feedback_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "feedback": {"type": "string"},
                    "affected_modules": {"type": "array", "items": {"type": "string"}},
                    "disposition": {"type": "string"},
                },
                "required": ["feedback", "affected_modules", "disposition"],
            },
        },
        "rerun_plan": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["feedback_items", "rerun_plan"],
}
