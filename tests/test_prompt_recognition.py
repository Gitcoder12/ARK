"""Tests for ARK-PRC prompt recognition and categorisation."""
import pytest

from ark.prompting.prc import categorize_prompts, classify_prompt


def test_classifies_intent_topic_and_grammar_independently() -> None:
    result = classify_prompt("If you can, explain this Python function?")
    assert "request_explanation" in result["intent"]
    assert "programming" in result["topic"]
    assert "conditional" in result["grammar"]
    assert "question" in result["grammar"]


def test_supports_multiple_topics_and_intents() -> None:
    result = classify_prompt("Compare this Python program and calculate its mathematical output.")
    assert "request_reasoning" in result["intent"]
    assert "programming" in result["topic"]
    assert "mathematics" in result["topic"]


def test_batch_counts_multi_labels() -> None:
    report = categorize_prompts(["Explain gravity.", "What is Python?"])
    assert report["module"] == "ARK-PRC"
    assert report["count"] == 2
    assert report["categories"]["topic"]["science"] == 1
    assert report["categories"]["topic"]["programming"] == 1


@pytest.mark.parametrize("prompt", ["", "   ", None])
def test_rejects_empty_or_invalid_prompt(prompt: object) -> None:
    with pytest.raises(ValueError):
        classify_prompt(prompt)  # type: ignore[arg-type]


def test_batch_rejects_empty_list() -> None:
    with pytest.raises(ValueError):
        categorize_prompts([])


def test_declarative_prompt_is_not_misclassified_by_auxiliary_verb():
    result = classify_prompt("The result is correct.")
    assert "question" not in result["grammar"]
    assert "declarative" in result["grammar"]


@pytest.mark.parametrize(
    "prompt",
    ["Is the result correct", "Can you explain this?", "What is Python"],
)
def test_interrogative_openings_are_classified_as_questions(prompt: str):
    assert "question" in classify_prompt(prompt)["grammar"]
