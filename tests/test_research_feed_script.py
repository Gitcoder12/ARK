"""Regression tests for scripts/update_research_feed.py URL and record validation."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "update_research_feed.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("ark_update_research_feed", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_normalize_https_url_upgrades_http_and_falls_back_to_doi() -> None:
    mod = _load_module()
    assert (
        mod.normalize_https_url("http://dx.doi.org/10.1000/xyz") == "https://dx.doi.org/10.1000/xyz"
    )
    assert mod.normalize_https_url("", doi="10.1000/abc") == "https://doi.org/10.1000/abc"
    assert (
        mod.normalize_https_url("ftp://bad.example/paper", arxiv_id="2601.00001")
        == "https://arxiv.org/abs/2601.00001"
    )
    assert mod.normalize_https_url("ftp://bad.example/paper") == ""


def test_make_paper_drops_records_with_missing_title_or_invalid_url() -> None:
    mod = _load_module()
    assert (
        mod.make_paper(
            title="   ",
            authors=["Alice"],
            abstract="desc",
            published="2026-12-01",
            url="https://arxiv.org/abs/2601.00001",
            source="OpenAlex",
            category="AI alignment and goal integrity",
        )
        is None
    )
    assert (
        mod.make_paper(
            title="Valid Title",
            authors=["Alice"],
            abstract="desc",
            published="2026-12-01",
            url="mailto:bad@example.com",
            source="OpenAlex",
            category="AI alignment and goal integrity",
        )
        is None
    )


def test_make_paper_normalizes_http_landing_url_to_https() -> None:
    mod = _load_module()
    paper = mod.make_paper(
        title="Goal Integrity Under Perturbation",
        authors=["Alice"],
        abstract="Summary",
        published="2026-12-01",
        url="http://example.edu/paper/123",
        source="OpenAlex",
        category="AI alignment and goal integrity",
        doi="10.1000/test",
    )
    assert paper is not None
    assert paper["url"] == "https://doi.org/10.1000/test"
    assert paper["id"] == "10.1000/test"


def test_make_paper_drops_untrusted_http_url_without_doi_or_arxiv() -> None:
    mod = _load_module()
    assert (
        mod.make_paper(
            title="Plain HTTP Only Record",
            authors=["Alice"],
            abstract="Summary",
            published="2026-12-01",
            url="http://untrusted-http-only.example/paper",
            source="OpenAlex",
            category="AI alignment and goal integrity",
        )
        is None
    )
