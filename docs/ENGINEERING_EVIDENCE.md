# ARK — Engineering Evidence Snapshot

> Snapshot date: 2026-12-24  
> Scope: public repository tree and GitHub Actions metadata inspected for this snapshot.  
> Branch measured: `unified` at `89392a9be8463ae52ac7885b76f75073866e9a67`.

This file records observable repository facts. File counts are not test counts, and CI results apply only to the exact commit and workflow linked below.

## Repository shape

| Measure | Observed |
|---|---:|
| Tracked files | 570 |
| Python files (all paths) | 353 |
| Python files under `src/` | 191 |
| Python test modules under `tests/` | 124 |
| Markdown files | 170 |
| Markdown files under `docs/` | 139 |
| YAML files | 13 |
| GitHub Actions workflow files | 12 |
| Loose root-level Python files | 3 |

These are Git tree counts, not LOC, test-case counts, coverage, or quality scores.

## Verification evidence

| Branch / commit | Check | Observed result |
|---|---|---|
| `unified` / `89392a9` | CI, run [#50999347432](https://github.com/Gitcoder12/ARK/actions/runs/50999347432) | Failed: test-suite jobs and source/page compile step |
| `unified` / `89392a9` | Extended Research Test Matrix | Failed; see run above |
| `fix/ark-unbreak-provider-imports` / `eaa39a5` | [CI](https://github.com/Gitcoder12/ARK/actions/runs/51278697050) | Passed on Python 3.11, 3.12 and 3.13; lint and compile passed |
| `fix/ark-unbreak-provider-imports` / `eaa39a5` | [Beginner first-run smoke](https://github.com/Gitcoder12/ARK/actions/runs/51278697092) | Passed |
| `fix/ark-unbreak-provider-imports` / `eaa39a5` | [Real local-model evaluation](https://github.com/Gitcoder12/ARK/actions/runs/51278697074) | Passed, including a local Ollama inference run |
| `main` / `42b240c` | [Nightly Stress](https://github.com/Gitcoder12/ARK/actions/runs/51501900051) | Passed |
| `main` / `42b240c` | [Model Radar](https://github.com/Gitcoder12/ARK/actions/runs/51524451538) | Failed |

PR [#169](https://github.com/Gitcoder12/ARK/pull/169) contains the stabilization changes above and targets `unified`; it remains a draft and has not been merged. Do not attribute its passing checks to the `unified` branch head.

## Branch integration state

- GitHub default branch: `main`.
- `unified` is 244 commits ahead of `main`, with no main-only commits in the comparison.
- Open PRs at snapshot time: #145 (unified integration), #169 (provider/import stabilization), #170 (advisory LangFix/research resources).
- The integration PR is not a release approval. Recheck the exact head and required checks before merging.

## Product scope and limits

ARK is a research framework for controlled agent evaluations in synthetic environments. Its runtime monitor and benchmark results are not an OS sandbox, model certification, or evidence of real-world safety. Scripted-agent results must remain clearly separated from learned-agent or hosted-model results.

## Reproduction

From a clean checkout of the intended commit:

```powershell
python -m pip install -e ".[dev]"
pytest -q
ruff check .
ruff format --check .
```

Record the commit SHA, Python version, dependency versions, command, exit code, and raw test output whenever refreshing this snapshot.

## Evidence policy

1. Never report file counts as test counts or code-quality scores.
2. Link every CI claim to its exact workflow run and commit.
3. Keep synthetic results, offline tests, local-model inference, hosted API probes, and real-world validation as separate evidence categories.
4. Do not claim a fix is integrated until its commit is present on the measured branch.
