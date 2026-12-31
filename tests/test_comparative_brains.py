from pathlib import Path

import pytest

from ark.research.comparative_brains import (
    Connectome,
    analyze_connectome,
    get_organism,
    list_organisms,
    simulate_lif,
)


def test_catalog_covers_neural_and_non_neural_systems():
    keys = {profile.key for profile in list_organisms()}
    assert {"drosophila_adult", "c_elegans", "octopus", "plant", "fungus"} <= keys
    assert "No neurons or brain" in get_organism("plant").nervous_system


def test_connectome_metrics_are_deterministic():
    graph = Connectome.from_edges(
        [("a", "b", 0.8), ("b", "c", -0.2), ("a", "b", 0.4)],
        neuron_ids=["isolated"],
    )
    metrics = analyze_connectome(graph)
    assert (metrics.neuron_count, metrics.synapse_count) == (4, 3)
    assert metrics.directed_edge_count == 2
    assert metrics.isolated_neurons == 1
    assert (metrics.excitatory_synapses, metrics.inhibitory_synapses) == (2, 1)


def test_lif_simulation_propagates_spike_one_step_later():
    graph = Connectome.from_edges([("input", "output", 1.0)])
    result = simulate_lif(graph, steps=3, external_current={"input": 1.0})
    spikes = dict(zip(result.neuron_ids, result.spike_times, strict=True))
    assert spikes["input"] == (0, 1, 2)
    assert spikes["output"] == (1, 2)
    assert result.total_spikes == 5


def test_lif_simulation_is_reproducible():
    graph = Connectome.from_edges([("a", "b", 1.0), ("b", "a", 0.5)])
    kwargs = {"steps": 5, "external_current": {"a": 1.0}}
    assert simulate_lif(graph, **kwargs) == simulate_lif(graph, **kwargs)


def test_invalid_endpoint_and_step_count_are_rejected():
    from ark.research.comparative_brains import Neuron, Synapse

    with pytest.raises(ValueError, match="endpoint"):
        Connectome((Neuron("a"),), (Synapse("a", "missing", 1.0),))
    graph = Connectome.from_edges([("a", "b", 1.0)])
    with pytest.raises(ValueError, match="steps"):
        simulate_lif(graph, steps=0)
    with pytest.raises(ValueError, match="steps"):
        simulate_lif(graph, steps=True)


def test_csv_loader_requires_pre_and_post_headers(tmp_path: Path):
    file_path = tmp_path / "bad.csv"
    file_path.write_text("source,target\na,b\n", encoding="utf-8")
    with pytest.raises(ValueError, match="pre and post"):
        Connectome.from_csv(file_path)


def test_connectome_density_includes_autapses():
    graph = Connectome.from_edges(
        [("a", "a", 0.5), ("a", "b", 0.5), ("b", "a", 0.5)]
    )
    assert analyze_connectome(graph).density == 0.75
