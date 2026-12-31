"""Lightweight connectome analysis and deterministic LIF toy simulation."""

from __future__ import annotations

import csv
import math
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Neuron:
    neuron_id: str
    threshold: float = 1.0
    leak: float = 0.0


@dataclass(frozen=True)
class Synapse:
    pre: str
    post: str
    weight: float = 1.0


@dataclass(frozen=True)
class Connectome:
    neurons: tuple[Neuron, ...]
    synapses: tuple[Synapse, ...]

    def __post_init__(self) -> None:
        ids = [neuron.neuron_id for neuron in self.neurons]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("connectome needs unique, non-empty neuron IDs")
        known = set(ids)
        for neuron in self.neurons:
            if not math.isfinite(neuron.threshold) or neuron.threshold <= 0:
                raise ValueError(f"invalid threshold for neuron {neuron.neuron_id!r}")
            if not math.isfinite(neuron.leak) or not 0 <= neuron.leak < 1:
                raise ValueError(f"leak must be in [0, 1) for neuron {neuron.neuron_id!r}")
        for edge in self.synapses:
            if edge.pre not in known or edge.post not in known:
                raise ValueError("synapse endpoint is not present in neuron list")
            if not math.isfinite(edge.weight):
                raise ValueError("synapse weights must be finite")

    @classmethod
    def from_edges(
        cls,
        edges: Iterable[tuple[str, str, float]],
        *,
        neuron_ids: Iterable[str] | None = None,
    ) -> Connectome:
        """Build from (pre, post, weight) rows."""
        rows = tuple(Synapse(str(a), str(b), float(w)) for a, b, w in edges)
        ids = set(str(item) for item in (neuron_ids or ()))
        for edge in rows:
            ids.update((edge.pre, edge.post))
        return cls(tuple(Neuron(item) for item in sorted(ids)), rows)

    @classmethod
    def from_csv(cls, path: str | Path) -> Connectome:
        """Load CSV with required pre/post headers and optional weight."""
        with Path(path).open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames or not {"pre", "post"}.issubset(reader.fieldnames):
                raise ValueError("CSV must contain pre and post columns")
            edges = []
            for line, row in enumerate(reader, start=2):
                pre, post = row.get("pre"), row.get("post")
                if not pre or not post:
                    raise ValueError(f"missing endpoint at CSV row {line}")
                try:
                    weight = float(row.get("weight") or 1.0)
                except ValueError as exc:
                    raise ValueError(f"invalid weight at CSV row {line}") from exc
                edges.append((pre, post, weight))
        if not edges:
            raise ValueError("CSV contains no synapses")
        return cls.from_edges(edges)


@dataclass(frozen=True)
class ConnectomeMetrics:
    neuron_count: int
    synapse_count: int
    directed_edge_count: int
    density: float
    mean_in_degree: float
    mean_out_degree: float
    isolated_neurons: int
    excitatory_synapses: int
    inhibitory_synapses: int


@dataclass(frozen=True)
class LIFResult:
    neuron_ids: tuple[str, ...]
    spike_times: tuple[tuple[int, ...], ...]
    membrane_trace: tuple[tuple[float, ...], ...]

    @property
    def total_spikes(self) -> int:
        return sum(map(len, self.spike_times))


def analyze_connectome(connectome: Connectome) -> ConnectomeMetrics:
    """Calculate transparent directed-graph summary statistics."""
    n = len(connectome.neurons)
    incoming = {x.neuron_id: 0 for x in connectome.neurons}
    outgoing = {x.neuron_id: 0 for x in connectome.neurons}
    for edge in connectome.synapses:
        outgoing[edge.pre] += 1
        incoming[edge.post] += 1
    unique_edges = {(edge.pre, edge.post) for edge in connectome.synapses}
    possible = n * n
    return ConnectomeMetrics(
        neuron_count=n,
        synapse_count=len(connectome.synapses),
        directed_edge_count=len(unique_edges),
        density=len(unique_edges) / possible if possible else 0.0,
        mean_in_degree=sum(incoming.values()) / n,
        mean_out_degree=sum(outgoing.values()) / n,
        isolated_neurons=sum(
            1 for key in incoming if not incoming[key] and not outgoing[key]
        ),
        excitatory_synapses=sum(1 for edge in connectome.synapses if edge.weight > 0),
        inhibitory_synapses=sum(1 for edge in connectome.synapses if edge.weight < 0),
    )


def simulate_lif(
    connectome: Connectome,
    *,
    steps: int,
    external_current: dict[str, float] | None = None,
    initial_spikes: Iterable[str] = (),
    reset_potential: float = 0.0,
) -> LIFResult:
    """Run a deterministic discrete-time LIF teaching model.

    This is not a calibrated biological simulator. Each step integrates external
    current and weighted spikes from the previous step, applies leak, and resets
    a neuron after it crosses threshold.
    """
    if isinstance(steps, bool) or not isinstance(steps, int) or steps < 1 or steps > 100_000:
        raise ValueError("steps must be an integer in [1, 100000]")
    if not math.isfinite(reset_potential):
        raise ValueError("reset_potential must be finite")
    ids = tuple(n.neuron_id for n in connectome.neurons)
    known = set(ids)
    current = external_current or {}
    if set(current) - known:
        raise ValueError("external current references an unknown neuron")
    if any(not math.isfinite(v) for v in current.values()):
        raise ValueError("external currents must be finite")
    previous = set(initial_spikes)
    if previous - known:
        raise ValueError("initial_spikes contains an unknown neuron")
    by_id = {n.neuron_id: n for n in connectome.neurons}
    incoming: dict[str, list[Synapse]] = {key: [] for key in ids}
    for edge in connectome.synapses:
        incoming[edge.post].append(edge)
    voltage = dict.fromkeys(ids, reset_potential)
    spikes = {key: [] for key in ids}
    traces = {key: [] for key in ids}

    for step in range(steps):
        fired = set()
        for key in ids:
            neuron = by_id[key]
            synaptic = sum(edge.weight for edge in incoming[key] if edge.pre in previous)
            value = neuron.leak * voltage[key] + current.get(key, 0.0) + synaptic
            if value >= neuron.threshold:
                fired.add(key)
                voltage[key] = reset_potential
                spikes[key].append(step)
            else:
                voltage[key] = value
            traces[key].append(voltage[key])
        previous = fired

    return LIFResult(
        ids,
        tuple(tuple(spikes[key]) for key in ids),
        tuple(tuple(traces[key]) for key in ids),
    )


__all__ = [
    "Neuron",
    "Synapse",
    "Connectome",
    "ConnectomeMetrics",
    "LIFResult",
    "analyze_connectome",
    "simulate_lif",
]
