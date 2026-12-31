"""Meditation technique taxonomy for human neuroscience and AI hypothesis design."""

from dataclasses import dataclass

from ark.research.common import EvidenceKind, ResearchPoint, ResearchSection


@dataclass(frozen=True)
class MeditationTechnique:
    key: str
    name: str
    family: str
    attentional_strategy: str
    practice_object: str
    core_operation: str
    candidate_measures: tuple[str, ...]
    evidence_note: str
    source_ids: tuple[str, ...]


_TECHNIQUES = (
    MeditationTechnique(
        "focused_attention",
        "Focused attention (breath / shamatha-style)",
        "Attention training",
        "Narrow, sustained",
        "Breath, sound, visual object or body sensation",
        "Select a target; detect distraction; disengage; return.",
        ("target accuracy", "attention lapses", "detection latency", "return latency"),
        (
            "A well-studied family; fMRI reviews implicate default-mode, salience "
            "and executive-control networks."
        ),
        ("lutz_attention_meditation_2008", "ganesan_focused_attention_2022"),
    ),
    MeditationTechnique(
        "open_monitoring",
        "Open monitoring (vipassana-style, broadly)",
        "Awareness training",
        "Broad, receptive",
        "Changing thoughts, sensations, emotions and sounds",
        "Monitor experience without selecting one object or elaborating its contents.",
        ("meta-awareness", "mind-wandering detection", "reactivity", "network dynamics"),
        "Distinct from focused attention; protocols vary across traditions and studies.",
        ("lutz_attention_meditation_2008", "fox_meditation_meta_2016"),
    ),
    MeditationTechnique(
        "body_scan",
        "Body scan",
        "Somatic attention",
        "Sequential focused attention",
        "Sensations across body regions",
        "Move attention systematically through body regions and observe sensations.",
        ("interoceptive reports", "regional attention", "EEG dynamics"),
        (
            "Often used in mindfulness programmes; operationally resembles "
            "sequential focused attention."
        ),
        ("meditation_neuroimaging_meta_2026",),
    ),
    MeditationTechnique(
        "loving_kindness",
        "Loving-kindness (metta)",
        "Affective cultivation",
        "Sustained affective intention",
        "Phrases and representations of self and others",
        "Cultivate benevolent wishes, gradually extending them across social targets.",
        ("affective ratings", "empathy measures", "social decisions", "helping behaviour"),
        (
            "A distinct cultivation practice; self-reported warmth is not proof "
            "of altruistic behaviour."
        ),
        ("fox_meditation_meta_2016", "meditation_neuroimaging_meta_2026"),
    ),
    MeditationTechnique(
        "compassion",
        "Compassion meditation",
        "Affective cultivation",
        "Affective attention and perspective-taking",
        "Perceived suffering and intention to alleviate it",
        "Attend to suffering while cultivating concern and motivation to help.",
        ("empathic concern", "compassion ratings", "helping behaviour"),
        "Related to but not identical with loving-kindness; protocols differ.",
        ("fox_meditation_meta_2016",),
    ),
    MeditationTechnique(
        "mantra",
        "Mantra / repetitive recitation",
        "Repetition-based attention",
        "Repeated auditory, verbal or subvocal focus",
        "Phrase, syllable or sound",
        "Return attention to a repeated verbal or auditory anchor when distracted.",
        ("auditory attention", "repetition rate", "EEG rhythms", "absorption reports"),
        "Content, pace, tradition and vocal versus silent practice matter.",
        ("fox_meditation_meta_2016", "meditation_neuroimaging_meta_2026"),
    ),
    MeditationTechnique(
        "visualization",
        "Visualization",
        "Imagery-based practice",
        "Sustained internally generated imagery",
        "Scene, object, body map or symbolic form",
        "Construct and sustain a specified mental image.",
        ("imagery vividness", "imagery stability", "visual-network activity"),
        "Evidence is less extensive and practices are heterogeneous.",
        ("fox_meditation_meta_2016",),
    ),
    MeditationTechnique(
        "jhana_absorption",
        "Jhana / advanced concentrative absorption",
        "Advanced concentration",
        "Intensified sustained absorption",
        "Tradition-specific concentration object and staged practice",
        "A family of advanced absorption practices described differently across Buddhist lineages.",
        (
            "phenomenology",
            "EEG spectral power",
            "Lempel-Ziv complexity",
            "fMRI connectivity",
            "respiration",
        ),
        (
            "A 2025 multimodal case study sampled one practitioner; a separate "
            "ten-person 2025 preprint is preliminary."
        ),
        ("jhana_neuroimage_case_2025", "jhana_criticality_preprint_2025"),
    ),
    MeditationTechnique(
        "nondual_awareness",
        "Non-dual awareness practice",
        "Contemplative inquiry",
        "Non-objective, as defined by tradition",
        "Awareness or experience as a whole",
        "Investigate the subject-object distinction; instructions vary.",
        ("phenomenology", "attention reports", "EEG dynamics", "functional connectivity"),
        "Not one standardized laboratory protocol.",
        ("fox_meditation_meta_2016",),
    ),
)

TECHNIQUES = {technique.key: technique for technique in _TECHNIQUES}


def list_techniques() -> tuple[MeditationTechnique, ...]:
    """Return technique profiles in stable order."""
    return _TECHNIQUES


def get_technique(key: str) -> MeditationTechnique:
    """Return one technique or raise KeyError."""
    return TECHNIQUES[key]


MEDITATION_TECHNIQUES = ResearchSection(
    key="MEDITATION_TECHNIQUES",
    title="Meditation techniques as distinct cognitive training protocols",
    purpose=(
        "Compare attentional, affective and phenomenological operations; "
        "meditation is not one uniform intervention."
    ),
    points=(
        ResearchPoint(
            "distinct_families",
            (
                "Focused attention, open monitoring, mantra and loving-kindness "
                "can show distinguishable neuroimaging patterns."
            ),
            EvidenceKind.RESEARCH_SUMMARY,
            "The mental operation being trained is a useful unit of comparison.",
            "Meta-analyses report heterogeneity; no single brain signature defines meditation.",
            ("fox_meditation_meta_2016", "meditation_neuroimaging_meta_2026"),
        ),
        ResearchPoint(
            "attention_cycle",
            (
                "Focused attention can be decomposed into selecting, sustaining, "
                "detecting distraction, disengaging and returning."
            ),
            EvidenceKind.RESEARCH_SUMMARY,
            "This sequence can be measured as a behavioural control loop.",
            "An operational model, not a complete account of every tradition.",
            ("lutz_attention_meditation_2008",),
        ),
        ResearchPoint(
            "advanced_absorption",
            (
                "Advanced jhana research reports changes in EEG complexity and "
                "large-scale functional connectivity during absorption."
            ),
            EvidenceKind.EMPIRICAL_FINDING,
            "Motivates study of state transitions, stability and information dynamics.",
            (
                "The multimodal case study involved one practitioner; "
                "the ten-person study is a preprint."
            ),
            ("jhana_neuroimage_case_2025", "jhana_criticality_preprint_2025"),
        ),
    ),
    scope_note=(
        "Research taxonomy, not a ranking of spiritual attainment. "
        "Advanced absorption is documented for study, not prescribed."
    ),
)

__all__ = [
    "MeditationTechnique",
    "TECHNIQUES",
    "MEDITATION_TECHNIQUES",
    "get_technique",
    "list_techniques",
]
