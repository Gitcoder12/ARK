"""Track observed AI capability on explicit, repeatable evaluations.

This records benchmark outcomes, not hidden training data or permanent model learning.
It stores metadata only: prompts and model responses are never persisted here.
"""

# ruff: noqa: I001

from __future__ import annotations

import json
import os
import tempfile
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


LEVELS = (
    (0, "Unmeasured"),
    (40, "Level 1 — Emerging"),
    (55, "Level 2 — Developing"),
    (70, "Level 3 — Capable"),
    (82, "Level 4 — Advanced"),
    (92, "Level 5 — Strong"),
)


def _reject_symlink_components(path: Path) -> None:
    """Reject symlinks in the ledger path before any filesystem operation."""
    for component in (path, *path.parents):
        if component.is_symlink():
            raise ValueError("AI evaluation ledger path must not contain symlinks")


def _timestamp(value: datetime | None) -> str:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    return current.astimezone(UTC).isoformat()


class AICapabilityTracker:
    """Store model/version benchmark results in a local, user-controlled ledger."""

    def __init__(self, ledger_path: str | Path | None = None) -> None:
        if ledger_path is None:
            root = Path(os.environ.get("ARK_HOME", Path.home() / ".ark"))
            ledger_path = root / "cognition" / "ai_evaluations.json"
        self.ledger_path = Path(ledger_path).expanduser().absolute()

    def _read(self) -> list[dict[str, Any]]:
        path = self.ledger_path
        _reject_symlink_components(path)
        if not path.exists():
            return []
        if not path.is_file() or path.stat().st_size > 5_000_000:
            raise ValueError("AI evaluation ledger must be a file smaller than 5 MB")
        try:
            rows = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("AI evaluation ledger contains invalid JSON") from exc
        if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
            raise ValueError("AI evaluation ledger has an unsupported format")
        return rows

    def _write(self, rows: list[dict[str, Any]]) -> None:
        path = self.ledger_path
        _reject_symlink_components(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        _reject_symlink_components(path)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                prefix=".ark-ai-eval-",
                suffix=".tmp",
                dir=path.parent,
                delete=False,
            ) as handle:
                temporary = handle.name
                json.dump(rows, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            if os.name != "nt":
                os.chmod(temporary, 0o600)
            os.replace(temporary, path)
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    def record(
        self,
        *,
        provider: str,
        model: str,
        benchmark: str,
        category: str,
        difficulty: int,
        passed: bool,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        evaluated_at: datetime | None = None,
    ) -> dict[str, Any]:
        """Record a human-reviewed benchmark result without storing prompt content."""
        labels = {
            "provider": provider,
            "model": model,
            "benchmark": benchmark,
            "category": category,
        }
        for key, value in labels.items():
            if not isinstance(value, str) or not value.strip() or len(value) > 120:
                raise ValueError(f"{key} must be 1-120 non-whitespace characters")
        if (
            isinstance(difficulty, bool)
            or not isinstance(difficulty, int)
            or not 1 <= difficulty <= 5
        ):
            raise ValueError("difficulty must be an integer from 1 to 5")
        if not isinstance(passed, bool):
            raise ValueError("passed must be a boolean")
        for key, value in (("input_tokens", input_tokens), ("output_tokens", output_tokens)):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, int) or value < 0
            ):
                raise ValueError(f"{key} must be a non-negative integer")
        row = {
            "evaluation_id": uuid.uuid4().hex,
            **{key: value.strip() for key, value in labels.items()},
            "difficulty": difficulty,
            "passed": passed,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "evaluated_at": _timestamp(evaluated_at),
        }
        rows = self._read()
        rows.append(row)
        self._write(rows)
        return row

    def recommended_difficulty(
        self, *, provider: str, model: str, benchmark: str, category: str
    ) -> int:
        """Recommend difficulty from recent outcomes in one benchmark category."""
        matching = [
            row
            for row in self._read()
            if row.get("provider") == provider
            and row.get("model") == model
            and row.get("benchmark") == benchmark
            and row.get("category") == category
        ]
        if not matching:
            return 1
        matching.sort(key=lambda row: row["evaluated_at"])
        recent = matching[-5:]
        current = recent[-1]["difficulty"]
        if len(recent) < 3:
            return current
        pass_rate = sum(bool(row["passed"]) for row in recent) / len(recent)
        if pass_rate >= 0.8:
            return min(5, current + 1)
        if pass_rate <= 0.4:
            return max(1, current - 1)
        return current

    def leaderboard(self) -> list[dict[str, Any]]:
        """Summarise performance separately for each provider/model/benchmark."""
        grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
        for row in self._read():
            grouped[(row["provider"], row["model"], row["benchmark"])].append(row)
        output = []
        for (provider, model, benchmark), rows in sorted(grouped.items()):
            total_weight = sum(row["difficulty"] for row in rows)
            earned_weight = sum(row["difficulty"] for row in rows if row["passed"])
            score = round(100 * earned_weight / total_weight, 1) if total_weight else 0.0
            categories = sorted({row["category"] for row in rows})
            eligible = len(rows) >= 5 and len(categories) >= 3
            level = "Unmeasured"
            if eligible:
                for threshold, label in LEVELS:
                    if score >= threshold:
                        level = label
            output.append(
                {
                    "provider": provider,
                    "model": model,
                    "benchmark": benchmark,
                    "evaluations": len(rows),
                    "categories": categories,
                    "difficulty_weighted_score": score,
                    "observed_level": level,
                    "level_status": (
                        "provisional" if eligible else "insufficient_sample_or_coverage"
                    ),
                    "next_difficulty_by_category": {
                        category: self.recommended_difficulty(
                            provider=provider,
                            model=model,
                            benchmark=benchmark,
                            category=category,
                        )
                        for category in categories
                    },
                    "input_tokens_observed": sum(row.get("input_tokens") or 0 for row in rows),
                    "output_tokens_observed": sum(row.get("output_tokens") or 0 for row in rows),
                    "interpretation": (
                        "Performance on recorded benchmark tasks only; not a measure of "
                        "training-data size, total knowledge, consciousness, or general "
                        "intelligence. It is benchmark-specific."
                    ),
                }
            )
        return output
