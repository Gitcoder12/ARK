# ARK Integration & Repository Map

Purpose: identify repositories that can strengthen ARK, explain the useful connection, and record what is only research versus an approved implementation. This catalogue is advisory; listing a project does not mean ARK depends on it or has integrated it.

## ARK's integration role

ARK is the evaluation and safety-research side of the ecosystem. It should measure agent/model behaviour, inspect evidence, test failure modes, and return bounded findings. It must not become a general code-execution service or claim to certify systems as safe.

## Your repositories: possible collaboration map

| Repository | What it contributes | Useful ARK connection | Boundary / status |
|---|---|---|---|
| [RepoForge](https://github.com/Gitcoder12/RepoForge) | Repository discovery, structural indexing, repair proposals, validation workflow | Receive evidence-carrying repair manifests; evaluate proposed agent/model changes and attach findings to the exact diff hash | **Highest priority.** Shared contract is in [ark-x-repoforge](ark-x-repoforge/). Contract foundation only; no live end-to-end bridge is claimed. |
| [Commander](https://github.com/Gitcoder12/Commander) | Specialist-agent and prompt suggestion workflows | Supply structured task/prompt candidates for controlled ARK evaluation | Keep suggestions advisory; ARK evaluates outcomes independently. |
| [Overdrive](https://github.com/Gitcoder12/Overdrive) | Process analysis and structured operational reports | Use its reports as experiment context or candidate process signals | Do not treat recommendations as verified facts or execute them automatically. |
| [Pipe-Web](https://github.com/Gitcoder12/Pipe-Web) | Geographic, map, network and route context | Build environment/context adapters for location-aware simulated scenarios | Preserve source, timestamp, coverage and illustrative/live labels; no unverified capacity claims. |
| [Civicshield](https://github.com/Gitcoder12/Civicshield) | Civic/food-safety observations and venue directory prototype | Evaluate reporting workflows, evidence quality, abuse resistance and uncertainty handling | Reports are not automatically verified; never convert an allegation into a safety verdict or public blacklist. |
| [Scan-Slash](https://github.com/Gitcoder12/Scan-Slash) | Local document similarity review | Review research artefacts, benchmark documentation and evidence text for overlap | Similarity is not proof of plagiarism or AI authorship. Keep document privacy local. |

## External repositories worth studying

These are established public projects to inspect for methods and reusable interfaces. They are **research references, not approved dependencies**.

| Project | Potential value to ARK | Suggested study target | Caution |
|---|---|---|---|
| [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) | Evaluation-task structure, scorers, solvers and reproducible agent evaluations | Compare its task/scorer abstractions with ARK's experiment runner | Adopt concepts only after checking current API, licence and fit. |
| [NVIDIA/garak](https://github.com/NVIDIA/garak) | LLM vulnerability probing and detector patterns | Map relevant probe families to ARK's adversarial prompt-injection and robustness experiments | A probe result is evidence for a specific test, not a universal model-safety score. |
| [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) | Prompt/model regression tests and red-team test workflows | Study test-case definitions, assertions and CI reporting | Avoid turning vendor-specific evaluation into ARK's core data model. |
| [OpenTelemetry](https://github.com/open-telemetry/opentelemetry-python) | Trace and metric conventions for observable experiment runs | Study trace IDs, spans and structured telemetry for long-running experiments | Keep sensitive prompts and user data out of telemetry by default. |
| [SWE-agent](https://github.com/SWE-agent/SWE-agent) | Agent–repository interaction and benchmark methodology | Study task setup and evidence collection for coding-agent evaluation | Do not import its execution privileges into ARK. |
| [tree-sitter](https://github.com/tree-sitter/tree-sitter) | Structural parsing across programming languages | Use as a possible source of parser-backed code/context fixtures for ARK research | RepoForge is the natural owner of production repository parsing. |

## Integration order

1. **RepoForge ↔ ARK:** finish and test the shared manifest contract; exchange immutable IDs, commit/diff hashes and explicit evidence status.
2. **Commander → ARK:** define a read-only candidate-prompt input and evaluate candidates under controlled tasks.
3. **External evaluation references:** benchmark ARK's task/scorer design against Inspect AI, garak and promptfoo before adopting any component.
4. **Overdrive / Pipe-Web / Civicshield / Scan-Slash:** add narrow, opt-in adapters only where a reproducible experiment needs their data.

## Required integration record

For every future entry, record: repository and pinned revision; licence; capability being studied; exact ARK module/use case; adopted versus research-only status; data/provenance requirements; security boundary; tests; maintainer and review date.

## Non-negotiable boundaries

- Discovery is not verification; unknown remains unknown.
- External code is not copied or executed without licence, provenance and security review.
- No shared secrets or credentials between repositories.
- Network access and external data are opt-in, bounded and auditable.
- ARK results are scoped to the tested model, configuration, task, seed and environment.
- Do not claim a live integration until both sides have contract tests and reproducible CI evidence.

## Status

Catalogue created as a planning reference. It does not add runtime dependencies, modify ARK execution, or claim that any listed external project is integrated.
