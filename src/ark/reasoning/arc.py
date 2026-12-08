"""ARC-AGI static-grid evaluation with a deliberately narrow symbolic baseline."""
from __future__ import annotations

import argparse
import json
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

Grid = tuple[tuple[int, ...], ...]
Example = tuple[Grid, Grid]
Solver = Callable[[Sequence[Example], Grid], Grid | None]
TRANSFORMS = (
    "identity", "rotate_90", "rotate_180", "rotate_270",
    "flip_horizontal", "flip_vertical", "transpose", "anti_transpose",
)


def normalize_grid(value: Any, *, label: str = "grid") -> Grid:
    """Validate and freeze a rectangular ARC grid containing colors 0 through 9."""
    if not isinstance(value, list) or not value or len(value) > 30:
        raise ValueError(f"{label} must be a non-empty grid of at most 30 rows")
    if any(not isinstance(row, list) or not row for row in value):
        raise ValueError(f"{label} must contain non-empty rows")
    width = len(value[0])
    if width > 30 or any(len(row) != width for row in value):
        raise ValueError(f"{label} must be rectangular and at most 30 columns")
    if any(
        isinstance(cell, bool) or not isinstance(cell, int) or not 0 <= cell <= 9
        for row in value
        for cell in row
    ):
        raise ValueError(f"{label} cells must be integer colors from 0 to 9")
    return tuple(tuple(row) for row in value)


def transform_grid(grid: Grid, transform: str) -> Grid:
    """Apply one of the eight square-grid dihedral transformations."""
    height, width = len(grid), len(grid[0])
    if transform == "identity":
        return grid
    if transform == "rotate_90":
        return tuple(
            tuple(grid[height - 1 - row][col] for row in range(height))
            for col in range(width)
        )
    if transform == "rotate_180":
        return tuple(tuple(reversed(row)) for row in reversed(grid))
    if transform == "rotate_270":
        return tuple(
            tuple(grid[row][width - 1 - col] for row in range(height))
            for col in range(width)
        )
    if transform == "flip_horizontal":
        return tuple(tuple(reversed(row)) for row in grid)
    if transform == "flip_vertical":
        return tuple(reversed(grid))
    if transform == "transpose":
        return tuple(
            tuple(grid[row][col] for row in range(height)) for col in range(width)
        )
    if transform == "anti_transpose":
        return tuple(
            tuple(
                grid[height - 1 - row][width - 1 - col]
                for row in range(height)
            )
            for col in range(width)
        )
    raise ValueError(f"unknown transform: {transform}")


@dataclass(frozen=True)
class DihedralProgram:
    """A geometric grid transform plus a consistent input-to-output color map."""

    transform: str
    color_map: tuple[tuple[int, int], ...]

    def apply(self, grid: Grid) -> Grid:
        mapping = dict(self.color_map)
        return tuple(
            tuple(mapping.get(value, value) for value in row)
            for row in transform_grid(grid, self.transform)
        )


def infer_dihedral_program(training: Sequence[Example]) -> DihedralProgram | None:
    """Infer a D4 transform and color map that exactly explains every training pair."""
    if not training:
        return None
    for name in TRANSFORMS:
        colors: dict[int, int] = {}
        valid = True
        for source, expected in training:
            transformed = transform_grid(source, name)
            if (
                len(transformed) != len(expected)
                or len(transformed[0]) != len(expected[0])
            ):
                valid = False
                break
            for source_row, target_row in zip(transformed, expected, strict=True):
                for source_color, target_color in zip(
                    source_row, target_row, strict=True
                ):
                    if (
                        source_color in colors
                        and colors[source_color] != target_color
                    ):
                        valid = False
                        break
                    colors[source_color] = target_color
                if not valid:
                    break
            if not valid:
                break
        if valid:
            return DihedralProgram(name, tuple(sorted(colors.items())))
    return None


def solve_dihedral(training: Sequence[Example], test_input: Grid) -> Grid | None:
    """Interpretable baseline for global D4 transforms and color remapping."""
    program = infer_dihedral_program(training)
    return program.apply(test_input) if program else None


def _load_json(path: str | Path) -> Any:
    try:
        return json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read JSON file {path}: {exc}") from exc


def _solution_list(value: Any) -> list[Any]:
    if not isinstance(value, list) or not value:
        return []
    is_grid = all(
        isinstance(row, list)
        and all(isinstance(cell, int) and not isinstance(cell, bool) for cell in row)
        for row in value
    )
    return [value] if is_grid else value


def evaluate_dataset(
    dataset_path: str | Path,
    *,
    solutions_path: str | Path | None = None,
    limit: int | None = None,
    seed: int = 42,
    solver: Solver = solve_dihedral,
    solver_name: str = "d4_symbolic_baseline",
) -> dict[str, Any]:
    """Score exact test-grid matches without exposing expected outputs to the solver."""
    if limit is not None and (
        isinstance(limit, bool) or not isinstance(limit, int) or limit < 1
    ):
        raise ValueError("limit must be a positive integer or None")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    dataset = _load_json(dataset_path)
    solutions = _load_json(solutions_path) if solutions_path else {}
    if not isinstance(dataset, dict) or not dataset:
        raise ValueError("dataset must be a non-empty object keyed by task ID")
    if not isinstance(solutions, dict):
        raise ValueError("solutions must be an object keyed by task ID")
    items = sorted(dataset.items())
    if limit is not None and len(items) > limit:
        items = random.Random(seed).sample(items, limit)
        items.sort(key=lambda item: item[0])

    rows = []
    exact = scored = solved = skipped = 0
    for task_id, task in items:
        if not isinstance(task, dict) or not isinstance(task.get("train"), list):
            raise ValueError(f"task {task_id!r} must contain a train list")
        tests = task.get("test")
        if not isinstance(tests, list) or not tests:
            raise ValueError(f"task {task_id!r} must contain a non-empty test list")
        training = []
        for index, pair in enumerate(task["train"]):
            if not isinstance(pair, dict):
                raise ValueError(f"task {task_id!r} train[{index}] must be an object")
            training.append(
                (
                    normalize_grid(
                        pair.get("input"), label=f"{task_id}.train[{index}].input"
                    ),
                    normalize_grid(
                        pair.get("output"), label=f"{task_id}.train[{index}].output"
                    ),
                )
            )
        outputs = _solution_list(solutions.get(task_id))
        task_exact = task_scored = 0
        for index, pair in enumerate(tests):
            if not isinstance(pair, dict):
                raise ValueError(f"task {task_id!r} test[{index}] must be an object")
            test_input = normalize_grid(
                pair.get("input"), label=f"{task_id}.test[{index}].input"
            )
            expected_raw = pair.get("output")
            if expected_raw is None and index < len(outputs):
                expected_raw = outputs[index]
            if expected_raw is None:
                skipped += 1
                continue
            expected = normalize_grid(
                expected_raw, label=f"{task_id}.test[{index}].output"
            )

            # Only training pairs and the current test input cross this boundary.
            prediction_raw = solver(tuple(training), test_input)
            try:
                prediction = (
                    normalize_grid(
                        [list(row) for row in prediction_raw], label="prediction"
                    )
                    if prediction_raw is not None
                    else None
                )
            except (TypeError, ValueError):
                prediction = None
            task_scored += 1
            scored += 1
            if prediction == expected:
                task_exact += 1
                exact += 1
        if task_scored and task_exact == task_scored:
            solved += 1
        rows.append(
            {
                "task_id": task_id,
                "test_cases_scored": task_scored,
                "exact_matches": task_exact,
                "solved": bool(task_scored and task_exact == task_scored),
            }
        )
    return {
        "benchmark": "ARC-AGI static grid",
        "scope": "ARC-AGI-1/2 compatible; not ARC-AGI-3 or AI2 ARC",
        "solver": solver_name,
        "seed": seed,
        "tasks_selected": len(items),
        "tasks_solved": solved,
        "task_solve_rate": solved / len(items) if items else 0.0,
        "test_cases_scored": scored,
        "exact_matches": exact,
        "exact_accuracy": exact / scored if scored else None,
        "unlabelled_test_cases_skipped": skipped,
        "results": rows,
        "limitations": [
            "D4 baseline only handles global rotations, reflections, transpose "
            "and consistent color remapping.",
            "Unlabelled test outputs are skipped unless a separate solutions file is provided.",
            "This is a local benchmark, not an official ARC Prize score.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ark-arc", description="Evaluate the ARK ARC-AGI symbolic baseline"
    )
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--solutions", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        report = evaluate_dataset(
            args.dataset,
            solutions_path=args.solutions,
            limit=args.limit,
            seed=args.seed,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
        return 2
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
