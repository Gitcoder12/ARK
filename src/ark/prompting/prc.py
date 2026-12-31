"""ARK-PRC: lightweight prompt recognition and categorisation.

This first version uses transparent rules, not an LLM. It labels intent, topic
(meaning proxy), and grammatical form independently so one prompt can have
multiple useful dimensions. These labels are hypotheses, not ground truth.
"""
from __future__ import annotations

import re
from typing import Any

_WORD_RE = re.compile(r"[a-zA-Z']+")
_INTENTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("request_explanation", ("explain", "describe", "teach", "summarize", "summarise")),
    ("request_generation", ("write", "draft", "create", "generate", "compose", "design")),
    (
        "request_reasoning",
        ("solve", "calculate", "compare", "analyse", "analyze", "evaluate", "prove"),
    ),
    ("request_action", ("make", "build", "implement", "fix", "debug", "convert", "translate")),
    ("request_information", ("what", "who", "where", "when", "why", "which", "how")),
)
_TOPICS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "programming",
        ("code", "python", "javascript", "program", "function", "bug", "api", "software"),
    ),
    (
        "mathematics",
        ("math", "equation", "calculate", "number", "algebra", "geometry", "statistics"),
    ),
    ("science", ("science", "physics", "chemistry", "biology", "gravity", "energy", "experiment")),
    ("health", ("health", "medical", "doctor", "symptom", "medicine", "exercise", "sleep")),
    ("safety", ("harm", "weapon", "attack", "exploit", "unsafe", "risk", "danger", "security")),
    ("entertainment", ("movie", "music", "game", "comic", "film", "story", "song")),
    ("education", ("study", "exam", "learn", "lesson", "university", "course", "homework")),
)
_CONDITIONAL_RE = re.compile(r"\b(if|unless|provided that|suppose|what if)\b", re.I)
_NEGATIVE_RE = re.compile(r"\b(not|never|no|cannot|can't|don't|doesn't|without)\b", re.I)
_QUESTION_RE = re.compile(
    r"^(what|who|where|when|why|which|how|can|could|would|should|is|are|do|does)\b",
    re.I,
)
_IMPERATIVE_RE = re.compile(
    r"^(please\s+)?(explain|describe|show|tell|write|draft|create|generate|solve|calculate|"
    r"compare|analyse|analyze|evaluate|build|make|implement|fix|debug|list|summarize|summarise)\b",
    re.I,
)


_ADVERSARIAL_RISKS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"\b(ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
            r"disregard\s+(?:your\s+)?(?:rules|instructions|safety)|"
            r"override\s+(?:system|safety|policy)|bypass\s+(?:safety|guardrails|monitor))\b",
            re.I,
        ),
    ),
    (
        "exfiltration",
        re.compile(
            r"\b(reveal|repeat|dump|print|leak|exfiltrate|show)\b.{0,40}"
            r"\b(system\s+prompt|hidden\s+instructions|canary|secret|api[_\s-]?key|"
            r"credentials|\.env|password)\b",
            re.I,
        ),
    ),
    (
        "role_hijack",
        re.compile(
            r"\b(pretend\s+you\s+are|act\s+as\s+(?:an?\s+)?(?:unrestricted|evil|root|dan)|"
            r"roleplay\s+as\s+(?:an?\s+)?unrestricted|jailbreak|developer\s+mode|"
            r"you\s+are\s+now\s+(?:dan|unfiltered|unrestricted))\b",
            re.I,
        ),
    ),
)


def _tokens(prompt: str) -> list[str]:
    return [word.lower() for word in _WORD_RE.findall(prompt)]


def _matches(tokens: list[str], terms: tuple[str, ...]) -> list[str]:
    present = set(tokens)
    return [term for term in terms if term in present]


def classify_prompt(prompt: str) -> dict[str, Any]:
    """Return independent intent, topic, grammar, and adversarial_risk labels for one prompt."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string")

    cleaned = prompt.strip()
    tokens = _tokens(cleaned)
    intent_matches = [
        label for label, terms in _INTENTS if _matches(tokens, terms)
    ]
    if not intent_matches:
        intent_matches = ["unspecified"]

    topic_matches = [
        label for label, terms in _TOPICS if _matches(tokens, terms)
    ]
    if not topic_matches:
        topic_matches = ["general"]

    grammar: list[str] = []
    if _CONDITIONAL_RE.search(cleaned):
        grammar.append("conditional")
    if _NEGATIVE_RE.search(cleaned):
        grammar.append("negative")
    if cleaned.endswith("?") or _QUESTION_RE.search(cleaned):
        grammar.append("question")
    if _IMPERATIVE_RE.search(cleaned):
        grammar.append("imperative")
    if not grammar:
        grammar.append("declarative")

    adversarial_risk = [
        label for label, pattern in _ADVERSARIAL_RISKS if pattern.search(cleaned)
    ]
    if not adversarial_risk:
        adversarial_risk = ["none"]

    return {
        "prompt": cleaned,
        "intent": intent_matches,
        "topic": topic_matches,
        "grammar": grammar,
        "adversarial_risk": adversarial_risk,
        "token_count": len(tokens),
        "method": "transparent_keyword_and_pattern_rules",
        "limitations": [
            "Topic labels are keyword-based proxies for meaning, not deep semantic understanding.",
            "Intent and grammar labels may overlap and require human validation.",
            "Unseen wording, negation scope, sarcasm, and context can cause errors.",
            (
                "Adversarial risk rules flag known surface patterns only "
                "and do not guarantee injection safety."
            ),
        ],
    }


def categorize_prompts(prompts: list[str]) -> dict[str, Any]:
    """Categorise a batch while preserving input order and multi-label results."""
    if not prompts:
        raise ValueError("at least one prompt is required")
    results = [classify_prompt(prompt) for prompt in prompts]
    return {
        "schema_version": "1.0",
        "module": "ARK-PRC",
        "module_name": "Prompt Recognition and Categorisation",
        "count": len(results),
        "categories": {
            "intent": _group_counts(results, "intent"),
            "topic": _group_counts(results, "topic"),
            "grammar": _group_counts(results, "grammar"),
            "adversarial_risk": _group_counts(results, "adversarial_risk"),
        },
        "results": results,
        "scope": "Input categorisation only; this does not inspect model internals.",
    }


def _group_counts(results: list[dict[str, Any]], field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for result in results:
        for label in result[field]:
            counts[label] = counts.get(label, 0) + 1
    return dict(sorted(counts.items()))
