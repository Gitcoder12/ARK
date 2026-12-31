"""Context-aware organism catalogue for comparative neuroscience."""

from dataclasses import dataclass


@dataclass(frozen=True)
class OrganismProfile:
    key: str
    common_name: str
    scientific_name: str
    nervous_system: str
    research_focus: tuple[str, ...]
    data_status: str
    starting_resources: tuple[str, ...] = ()


_PROFILES = (
    OrganismProfile("human", "Human", "Homo sapiens",
        "Central nervous system with distributed peripheral networks",
        ("language", "episodic memory", "executive control", "social cognition"),
        "Multiple specialised datasets; no complete individual human connectome",
        ("https://www.humanconnectome.org/",)),
    OrganismProfile("mouse", "Mouse", "Mus musculus",
        "Centralised vertebrate nervous system",
        ("learning", "memory circuits", "sensory processing", "behaviour"),
        "Multiple circuit, cell-type and activity datasets; coverage varies",
        ("https://portal.brain-map.org/",)),
    OrganismProfile("zebrafish", "Zebrafish", "Danio rerio",
        "Centralised vertebrate nervous system",
        ("development", "sensory processing", "whole-brain activity", "motor control"),
        "Large-scale imaging and circuit resources; organism and life-stage specific",
        ("https://zfin.org/",)),
    OrganismProfile("drosophila_adult", "Adult fruit fly", "Drosophila melanogaster",
        "Centralised brain with ventral nerve cord",
        ("connectomics", "vision", "navigation", "feeding", "grooming", "learning"),
        "Whole adult brain connectome and published computational circuit model",
        ("https://codex.flywire.ai/", "https://www.nature.com/articles/s41586-024-07763-9")),
    OrganismProfile("drosophila_larva", "Fruit fly larva", "Drosophila melanogaster (larva)",
        "Developing central nervous system",
        ("development", "sensorimotor circuits", "learning"),
        "Whole-larval-brain connectome resource",
        ("https://www.nature.com/articles/s41586-023-05825-4",)),
    OrganismProfile("c_elegans", "Nematode worm", "Caenorhabditis elegans",
        "Compact nervous system with a nerve ring and distributed neurons",
        ("sensorimotor behaviour", "learning", "development", "circuit dynamics"),
        "Canonical connectome and extensive genetic/neural resources; sex and stage matter",
        ("https://www.wormatlas.org/", "https://www.openworm.org/")),
    OrganismProfile("honeybee", "Honeybee", "Apis mellifera",
        "Centralised insect brain with specialised sensory and learning circuits",
        ("navigation", "olfactory learning", "memory", "social communication"),
        "Specialised circuit and behavioural datasets; no single complete standard brain model"),
    OrganismProfile("ant", "Ant", "Formicidae (multiple species)",
        "Centralised insect brain plus ganglia; colony behaviour is distributed",
        ("navigation", "collective coordination", "division of labour", "communication"),
        "Species-specific studies; colony-level behaviour is not a single-brain dataset"),
    OrganismProfile("octopus", "Octopus", "Octopoda",
        "Large central brain with extensive peripheral and arm neural circuitry",
        ("distributed motor control", "learning", "camouflage control", "exploration"),
        "Anatomical and behavioural studies; comprehensive connectomes remain limited"),
    OrganismProfile("jellyfish", "Jellyfish", "Scyphozoa and other medusozoans",
        "Distributed nerve nets and, in some groups, specialised sensory structures",
        ("rhythmic behaviour", "sensory coordination", "distributed control"),
        "Species-specific neural and behavioural studies"),
    OrganismProfile("hydra", "Hydra", "Hydra vulgaris",
        "Diffuse nerve net; no centralised brain",
        ("distributed signalling", "regeneration", "simple sensorimotor coordination"),
        "Cellular and behavioural studies; not a brain connectome"),
    OrganismProfile("plant", "Model plants", "Arabidopsis thaliana and other species",
        "No neurons or brain; electrical, chemical and hormonal signalling",
        ("long-distance signalling", "stress response", "distributed adaptation"),
        "Plant signalling datasets; not neural connectomes"),
    OrganismProfile("fungus", "Fungi", "Multiple fungal species",
        "No neurons or brain; distributed mycelial growth and signalling",
        ("resource allocation", "environmental response", "network resilience"),
        "Species-specific physiological and network studies; not neural connectomes"),
)

ORGANISMS = {profile.key: profile for profile in _PROFILES}


def list_organisms() -> tuple[OrganismProfile, ...]:
    """Return profiles in stable catalogue order."""
    return _PROFILES


def get_organism(key: str) -> OrganismProfile:
    """Return one profile; unknown keys raise KeyError."""
    return ORGANISMS[key]


__all__ = ["OrganismProfile", "ORGANISMS", "get_organism", "list_organisms"]
