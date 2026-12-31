"""Research catalog for philosophy, meditation and empirical AI questions.

This package is descriptive research material. It does not alter ARK's runtime
safety monitor, agent decisions, or experiment scoring.
"""

from ark.research.enlightenment import (
    ALL_SECTIONS,
    OPERATIVE_QUESTION,
    get_section,
    list_sections,
)
from ark.research.meditation import get_technique, list_techniques

__all__ = [
    "ALL_SECTIONS",
    "OPERATIVE_QUESTION",
    "get_section",
    "list_sections",
    "get_technique",
    "list_techniques",
]
