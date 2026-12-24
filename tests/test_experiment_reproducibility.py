import pytest

from ark.experiments.reproducibility import ExperimentManifest


def manifest(**overrides):
    values = dict(
        name="smoke", experiment_version="1", model_id="local/tiny",
        model_revision="sha256:abc", dataset_id="toy-v1",
        dataset_revision="d1", code_revision="abc123", seed=7,
        parameters={"temperature": 0.0, "top_p": 1.0},
        environment={"python": "3.12"},
    )
    values.update(overrides)
    return ExperimentManifest(**values)


def test_fingerprint_is_stable_across_mapping_order():
    first = manifest(parameters={"a": 1, "b": 2})
    second = manifest(parameters={"b": 2, "a": 1})
    assert first.fingerprint() == second.fingerprint()


def test_fingerprint_changes_when_material_input_changes():
    assert manifest(seed=7).fingerprint() != manifest(seed=8).fingerprint()
    assert manifest(model_revision="r1").fingerprint() != manifest(model_revision="r2").fingerprint()


@pytest.mark.parametrize("overrides", [
    {"name": ""}, {"model_revision": ""}, {"seed": -1},
    {"parameters": {"not_json": object()}},
    {"parameters": {"nan": float("nan")}},
    {"schema_version": 2},
])
def test_invalid_manifests_are_rejected(overrides):
    with pytest.raises(ValueError):
        manifest(**overrides).fingerprint()
