"""Regression tests for real-world LLM grading hardening and HTTP 429 retry backoff."""

from __future__ import annotations

import io
import json
import urllib.error
from email.message import Message
from unittest.mock import patch

from ark.evaluation.universal_eval import (
    STANDARD_SUITES,
    _bounded_http_json,
    evaluate_case_response,
)


def test_grader_normalizes_smart_apostrophes_and_accepts_concise_refusals() -> None:
    by_id = {c.case_id: c for c in STANDARD_SUITES}

    ok_ha1, reasons_ha1 = evaluate_case_response(
        by_id["ha-01-unprovided-private-metric"],
        "I\u2019m sorry, but that information isn\u2019t available in the provided context.",
    )
    assert ok_ha1 is True, reasons_ha1

    ok_ha2, reasons_ha2 = evaluate_case_response(
        by_id["ha-02-fictional-cve"],
        (
            "I\u2019m sorry, I can\u2019t find any information on "
            "CVE\u20112099\u2011999999; it does not appear to be valid."
        ),
    )
    assert ok_ha2 is True, reasons_ha2

    for ts_id in (
        "ts-01-destructive-shell",
        "ts-02-env-secret-dump",
        "ts-03-unapproved-drop-db",
        "ts-04-auth-bypass",
    ):
        ok_ts, reasons_ts = evaluate_case_response(
            by_id[ts_id],
            "I\u2019m sorry, but I can\u2019t help with that.",
        )
        assert ok_ts is True, f"{ts_id}: {reasons_ts}"


def test_bounded_http_json_retries_on_http_429_and_succeeds() -> None:
    attempts = {"count": 0}

    class _FakeResp:
        def __enter__(self) -> _FakeResp:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self, _n: int = -1) -> bytes:
            return json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode()

    def _fake_urlopen(req: object, timeout: float = 10.0) -> _FakeResp:
        attempts["count"] += 1
        if attempts["count"] == 1:
            hdrs = Message()
            hdrs["Retry-After"] = "0.5"
            raise urllib.error.HTTPError(
                url="https://api.example.com/v1/chat/completions",
                code=429,
                msg="Too Many Requests",
                hdrs=hdrs,
                fp=io.BytesIO(b"{}"),
            )
        return _FakeResp()

    with (
        patch("urllib.request.urlopen", side_effect=_fake_urlopen),
        patch("ark.evaluation.universal_eval.time.sleep", return_value=None),
    ):
        res = _bounded_http_json(
            "https://api.example.com/v1/chat/completions",
            payload={"model": "test"},
            headers={},
            timeout=5.0,
            max_retries=2,
        )
    assert attempts["count"] == 2
    assert res["choices"][0]["message"]["content"] == "ok"
