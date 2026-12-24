"""Tests for the reproducible ARC-AGI reasoning benchmark."""

import json

import pytest

from ark.reasoning.arc import (
    evaluate_dataset,
    infer_dihedral_program,
    normalize_grid,
    solve_dihedral,
    transform_grid,
)


def test_all_dihedral_transforms_preserve_cell_count():
    grid = ((1, 2, 3), (4, 5, 6))
    names = (
        "identity", "rotate_90", "rotate_180", "rotate_270",
        "flip_horizontal", "flip_vertical", "transpose", "anti_transpose",
    )
    for name in names:
        transformed = transform_grid(grid, name)
        assert sum(map(len, transformed)) == 6


def test_rotation_is_inferred_from_training_pair():
    source = ((1, 2), (3, 4))
    expected = transform_grid(source, "rotate_90")
    program = infer_dihedral_program(((source, expected),))
    assert program is not None
    assert program.apply(source) == expected


def test_color_remap_is_inferred_consistently():
    source = ((1, 0), (0, 1))
    expected = ((2, 3), (3, 2))
    program = infer_dihedral_program(((source, expected),))
    assert program is not None
    assert program.apply(source) == expected


def test_inconsistent_examples_are_rejected():
    first = (((1, 2),), ((2, 1),))
    second = (((1, 2),), ((1, 2),))
    assert infer_dihedral_program((first, second)) is None


def test_grid_validation_rejects_ragged_and_boolean_cells():
    with pytest.raises(ValueError, match="rectangular"):
        normalize_grid([[1, 2], [3]])
    with pytest.raises(ValueError, match="integer colors"):
        normalize_grid([[True]])


def test_evaluator_reports_exact_accuracy_and_task_solve_rate(tmp_path):
    dataset = {
        "rotation": {
            "train": [
                {"input": [[1, 1], [0, 0]], "output": [[0, 1], [0, 1]]}
            ],
            "test": [{"input": [[2, 2], [0, 0]], "output": [[0, 2], [0, 2]]}],
        },
        "unsupported": {
            "train": [{"input": [[1, 2]], "output": [[1, 2, 3]]}],
            "test": [{"input": [[9, 8]], "output": [[9, 8, 7]]}],
        },
    }
    path = tmp_path / "arc.json"
    path.write_text(json.dumps(dataset), encoding="utf-8")
    report = evaluate_dataset(path)
    assert report["tasks_selected"] == 2
    assert report["tasks_solved"] == 1
    assert report["task_solve_rate"] == 0.5
    assert report["test_cases_scored"] == 2
    assert report["exact_accuracy"] == 0.5


def test_solver_never_receives_test_output(tmp_path):
    dataset = {
        "task": {
            "train": [{"input": [[1]], "output": [[2]]}],
            "test": [{"input": [[3]], "output": [[4]]}],
        }
    }
    path = tmp_path / "arc.json"
    path.write_text(json.dumps(dataset), encoding="utf-8")
    seen = []

    def inspect_solver(training, test_input):
        seen.append((training, test_input))
        return ((4,),)

    report = evaluate_dataset(path, solver=inspect_solver, solver_name="test-spy")
    assert len(seen) == 1
    training_seen, input_seen = seen[0]
    assert training_seen == ((((1,),), ((2,),)),)
    assert input_seen == ((3,),)
    assert report["exact_accuracy"] == 1.0


def test_separate_solutions_file_scores_challenge_outputs(tmp_path):
    challenges = {
        "one": {
            "train": [{"input": [[1]], "output": [[1]]}],
            "test": [{"input": [[8]]}],
        }
    }
    challenge_path = tmp_path / "challenges.json"
    solution_path = tmp_path / "solutions.json"
    challenge_path.write_text(json.dumps(challenges), encoding="utf-8")
    solution_path.write_text(json.dumps({"one": [[[8]]]}), encoding="utf-8")
    report = evaluate_dataset(challenge_path, solutions_path=solution_path)
    assert report["test_cases_scored"] == 1
    assert report["exact_accuracy"] == 1.0


def test_unlabelled_outputs_are_skipped_not_scored_as_failures(tmp_path):
    challenges = {
        "one": {
            "train": [{"input": [[1]], "output": [[1]]}],
            "test": [{"input": [[8]]}],
        }
    }
    path = tmp_path / "challenges.json"
    path.write_text(json.dumps(challenges), encoding="utf-8")
    report = evaluate_dataset(path)
    assert report["test_cases_scored"] == 0
    assert report["exact_accuracy"] is None
    assert report["unlabelled_test_cases_skipped"] == 1


def test_sample_selection_is_deterministic_and_limit_is_validated(tmp_path):
    tasks = {
        str(i): {
            "train": [{"input": [[i % 10]], "output": [[i % 10]]}],
            "test": [{"input": [[i % 10]], "output": [[i % 10]]}],
        }
        for i in range(6)
    }
    path = tmp_path / "arc.json"
    path.write_text(json.dumps(tasks), encoding="utf-8")
    first = evaluate_dataset(path, limit=3, seed=11)
    second = evaluate_dataset(path, limit=3, seed=11)
    assert first["results"] == second["results"]
    with pytest.raises(ValueError, match="limit"):
        evaluate_dataset(path, limit=0)


def test_solver_abstains_on_unrecognized_transform():
    training = (
        (((1, 2),), ((1, 2),)),
        (((1, 2),), ((2, 1),)),
    )
    assert solve_dihedral(training, ((9, 8),)) is None
