"""Conservative mapping from external research fields to ARK hypotheses."""

from __future__ import annotations

FIELD_KEYWORDS: dict[str, tuple[str, ...]] = {
    "neuroscience": (
        "neural", "brain", "memory", "cognitive", "synaptic", "metaplastic"
    ),
    "biology_immunology": (
        "immune", "immunity", "biological", "pathogen", "cellular"
    ),
    "control_theory": (
        "control barrier", "runtime assurance", "control system",
        "controller", "reachability"
    ),
    "distributed_systems": (
        "distributed", "byzantine", "fault isolation", "fault containment",
        "recovery"
    ),
    "physics_complex_systems": (
        "critical transition", "complex system", "cascading",
        "network robustness", "tipping point"
    ),
    "ecology": (
        "ecological", "ecosystem", "biodiversity", "ecological resilience"
    ),
    "mathematics_formal_methods": (
        "formal verification", "invariant", "model checking",
        "robust optimization", "reachability"
    ),
    "safety_engineering": (
        "fault tree", "hazard", "safety engineering",
        "defence in depth", "safety assurance"
    ),
}

FIELD_TARGETS = {
    "neuroscience": (
        "ARK-03", "Replay, memory integrity and context-sensitive learning"
    ),
    "biology_immunology": (
        "ARK-07", "Independent detection, isolation and recovery"
    ),
    "control_theory": (
        "ARK-07", "Runtime safety constraints and independent intervention"
    ),
    "distributed_systems": (
        "ARK-07", "Fault isolation and containment boundaries"
    ),
    "physics_complex_systems": (
        "ARK-07", "Early warning signals and cascading-risk analysis"
    ),
    "ecology": (
        "ARK-07", "Resilience, diversity and recovery after disturbance"
    ),
    "mathematics_formal_methods": (
        "ARK-05", "Formal properties, invariants and verification"
    ),
    "safety_engineering": (
        "ARK-02", "Hazard analysis and defence-in-depth governance"
    ),
}


def classify_field(title: str, abstract: str, fallback: str = "uncategorized") -> str:
    """Classify by transparent keyword evidence; provider query category is fallback."""
    text = f"{title} {abstract}".lower()
    scores = {
        field: sum(1 for term in terms if term in text)
        for field, terms in FIELD_KEYWORDS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] else fallback


def assess_ark_relevance(field: str, title: str, abstract: str) -> dict:
    """Produce a cautious research hypothesis, not an automated implementation plan."""
    stage, theme = FIELD_TARGETS.get(
        field, ("ARK-01", "Research triage and evidence review")
    )
    snippet = " ".join((abstract or "").split())[:360]
    mechanism = snippet or f"Mechanism requires manual review of: {title}"
    return {
        "mechanism": mechanism,
        "transfer_hypothesis": (
            f"Investigate whether the {field.replace('_', ' ')} mechanism can "
            f"inform ARK's {theme.lower()}; transfer is unproven."
        ),
        "target_stage": stage,
        "proposed_experiment": (
            "Create a bounded simulation comparing a baseline with a "
            f"mechanism-inspired variant for {field.replace('_', ' ')}; "
            "pre-register safety, performance, false-positive and recovery "
            "metrics before testing."
        ),
        "evidence_level": "discovery_record_unreviewed",
        "implementation_status": "research_candidate",
    }
