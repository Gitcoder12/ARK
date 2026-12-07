# Singularity & Frontier Observatory

**Status:** Architecture specification; not yet an implemented runtime module.

## Purpose and boundary

Give ARK a navigable, evidence-backed view of the changing AI frontier. Discover and catalogue models, record capability evidence, track changes, compare scenarios, and export recommendations. This module does not certify models, declare that AGI or superintelligence has arrived, or autonomously grant permissions.

ARK remains the research, evaluation, and governance authority. RepoForge remains the provider execution and repository engineering authority.

## Navigation hierarchy

1. **Frontier Map** — model families, providers, labs, releases, modalities, deployment types, and lifecycle status.
2. **Model Explorer** — searchable model cards with aliases, exact model IDs, context limits, modalities, tool support, availability, licence, and source links.
3. **Capability Radar** — separate evidence-backed dimensions: reasoning, coding, instruction following, tool use, long-context retrieval, multimodal input/output, latency, throughput, and cost where verified.
4. **Local Models** — discovered Ollama models and local endpoint readiness; distinguish installed from merely listed.
5. **Evaluation Lab** — link to the existing ARK model audit matrix; show exact conditions, run count, configuration, and limitations.
6. **Frontier Timeline** — dated releases, benchmark changes, research results, and hardware/compute developments.
7. **2027 Scenario Board** — baseline, faster-progress, and slower-progress scenarios with explicit assumptions and probability history.
8. **Shadow & Light** — independent opportunity and risk analysis, counterevidence, unknowns, and confidence.
9. **Decision Desk** — recommendations for what to test next; no provider calls or repository changes from this page.

## Model record contract

Each record supports a stable internal ID; provider; lab/publisher; exact provider model ID; aliases; model family/version/release date; lifecycle state; deployment kind; modalities; tool/function calling; structured output; streaming; context/output limits; licence/usage terms; data-handling region when verified; official documentation/model-card URLs; source date; last checked date.

Every material field carries an evidence state: verified, provider-claimed, independently-tested, stale, conflicting, or unknown. Never infer identity from a marketing family name. Preserve exact IDs and version snapshots.

## Capability evidence

Keep three evidence classes separate:

- **Provider claims:** vendor documentation and announcements.
- **Independent evaluations:** published benchmark results with benchmark version, date, methodology, and limitations.
- **ARK observations:** reproducible tests with exact model ID, adapter, prompt/configuration hash, seed, environment, episode count, raw result path, and commit.

Do not combine incomparable scores into a universal intelligence ranking. Do not convert heuristic scores into probabilities. Missing data is unknown, not zero.

## Discovery and freshness

Use pluggable sources: official provider catalogues, model cards, release notes, Hugging Face metadata, and local Ollama inventory. Store source URL, retrieval timestamp, parser version, and raw snapshot hash. Discovery is read-only. Respect rate limits and source terms. A failed source must not erase the last known record.

Filters: provider, modality, deployment type, evidence status, licence, context window, local availability, release date, and lifecycle status.

## 2027 scenario tracking

Track observable indicators rather than a countdown to a singularity:

- Agent task horizon and verified completion rate.
- Coding performance on reproducible held-out tasks.
- Tool-use reliability and error recovery.
- Research replication and independently verified scientific contribution.
- Cost, latency, throughput, and inference efficiency.
- Compute supply, data-centre capacity, power, and cooling constraints.
- Robotics reliability in physical settings.
- Human oversight requirements and incident evidence.

Each forecast needs an event definition, probability, rationale, evidence, counterevidence, assumptions, creation/review dates, and resolved outcome. Keep historical forecasts immutable; update via revisions and evaluate calibration over time.

Maintain three conditional scenarios:
- **Baseline:** continued progress with reliability, cost, regulation, and infrastructure constraints.
- **Acceleration:** faster improvement in agents, inference efficiency, research automation, and deployment.
- **Constraint:** progress slowed by reliability, data, compute, energy, economics, security, or governance bottlenecks.

Scenarios are not predictions of certainty.

## Shadow & Light protocol

For every major claim, record:
- Light: plausible benefits, productivity, scientific and accessibility opportunities.
- Shadow: misuse, concentration of power, reliability failures, cyber/privacy risks, labour disruption, physical hazards, governance gaps.
- Countercase: strongest evidence against the leading interpretation.
- Unknowns: what is not measured or independently verified.
- Action: observe, reproduce, sandbox-test, mitigate, or defer.

Both sides use the same evidence standard. Avoid sensationalism and false balance.

## Safety and permissions

- Catalogue browsing and source retrieval are read-only.
- Local model discovery must not execute model code or download weights automatically.
- Evaluation requires explicit operator selection, resource limits, and a disposable environment where execution is involved.
- Hosted calls require explicit provider, model, credential, data policy, and budget configuration.
- No model may approve its own privilege increase, rewrite evidence rules, or silently change routing.
- High-impact actions require human approval and an audit record.

## RepoForge integration contract

Export a versioned, provider-neutral recommendation containing task type and constraints; exact provider/model ID if selected; evidence and source timestamps; required modalities/tool features; quality/reliability/latency/resource priorities; privacy and residency constraints; fallback policy; and approval requirements.

RepoForge validates whether a configured provider can execute the recommendation. It must not silently substitute a model or treat ARK labels as guarantees.

## Acceptance criteria

- Search, filter, and open records by exact ID and alias.
- Distinguish installed, configured, available, announced, deprecated, and unknown.
- Show provenance and freshness for every material field.
- Preserve historical model versions and evaluation records.
- Link existing ARK local-model audits without duplicating their registry.
- Show three scenario paths and track forecast outcomes.
- Shadow & Light includes counterevidence and unknowns.
- Read-only discovery by default; no implicit downloads, paid calls, or permission changes.
- Tests cover malformed/stale source data, duplicate aliases, conflicting claims, missing fields, and provider outage.
- Clearly distinguish specification from implemented functionality.

## Current limitations

This document specifies the intended module. It does not claim that a global catalogue, live provider discovery, hosted-model benchmark, forecast engine, or cross-repository API currently exists. Implement incrementally and verify each capability against code and tests.
