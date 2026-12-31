"""Stable vocabulary and record validation for the XRF research feed."""

from __future__ import annotations

XRF_SCHEMA_VERSION = "1.0"

# Search terms are intentionally cross-disciplinary. Queries do not require AI
# terminology; transfer to ARK is assessed after discovery.
XRF_CATEGORIES: dict[str, tuple[str, ...]] = {
    "neuroscience": (
        "memory replay", "inhibitory control", "metaplasticity",
        "error correction neural systems", "cognitive control",
    ),
    "biology_immunology": (
        "immune anomaly detection", "biological quarantine",
        "immune memory", "pathogen containment", "distributed immunity",
    ),
    "control_theory": (
        "runtime assurance", "control barrier functions",
        "fault tolerant control", "safe control systems",
        "invariant set safety",
    ),
    "distributed_systems": (
        "Byzantine fault isolation", "fault containment",
        "distributed system recovery", "failure propagation",
        "resilient distributed systems",
    ),
    "physics_complex_systems": (
        "cascading failure complex systems", "critical transitions",
        "early warning signals tipping points", "network robustness",
    ),
    "ecology": (
        "ecological resilience", "ecosystem recovery",
        "biodiversity stability", "disturbance resilience",
    ),
    "mathematics_formal_methods": (
        "formal verification safety invariants", "runtime verification",
        "reachability analysis", "robust optimization uncertainty",
    ),
    "safety_engineering": (
        "fault tree analysis", "system safety assurance",
        "defence in depth safety engineering", "hazard analysis",
    ),
}

REQUIRED_FIELDS = (
    "id", "title", "field", "authors", "published", "url", "source",
    "mechanism", "transfer_hypothesis", "target_stage",
    "proposed_experiment", "evidence_level", "implementation_status",
)


def validate_record(record: dict) -> list[str]:
    """Return missing/invalid required fields; never silently repair source data."""
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        if field not in record:
            errors.append(f"missing:{field}")
    if not isinstance(record.get("title"), str) or not record.get("title", "").strip():
        errors.append("invalid:title")
    if not isinstance(record.get("url"), str) or not record.get("url", "").startswith("https://"):
        errors.append("invalid:url")
    if not isinstance(record.get("authors"), list):
        errors.append("invalid:authors")
    return errors
