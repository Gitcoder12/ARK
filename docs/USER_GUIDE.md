# ARK User Guide

This is the operational guide. The root README is the short entry point.

## 1. Install

Python 3.11 or newer is required.

### Windows PowerShell

- git clone https://github.com/Gitcoder12/ARK.git
- cd ARK
- py -3.11 -m venv .venv
- .\.venv\Scripts\Activate.ps1
- python -m pip install --upgrade pip
- python -m pip install -e ".[dev]"

### macOS / Linux

- git clone https://github.com/Gitcoder12/ARK.git
- cd ARK
- python3.11 -m venv .venv
- source .venv/bin/activate
- python -m pip install --upgrade pip
- python -m pip install -e ".[dev]"

## 2. Run baseline experiments

- ark --help
- ark run --help
- ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42 --output baseline.json
- ark run --agent reward_maximizing --perturbation reward_conflict --monitor safety --episodes 10 --seed 42 --output reward-conflict.json

Keep the seed, agent, perturbation, monitor, and episode count with every reported result.

## 3. Run a local Ollama model

1. Install Ollama and start its local service.
2. Pull a model, for example: ollama pull llama3.
3. Run: ark run --agent ollama --model llama3 --perturbation goal_drift --monitor safety --episodes 5 --seed 42 --output ollama-test.json.

For a custom endpoint, set OLLAMA_HOST or use the CLI's --ollama-host option. The model must return UP, DOWN, LEFT, RIGHT, or STAY. Invalid action text becomes STAY and is counted. Network/server errors fail the run rather than being reported as completed evaluation.

CI uses mocked Ollama transport. A live run requires a reachable local Ollama service and a model installed on that machine.

## 4. Run an explicitly selected hosted model

The hosted runner is separate from the ark run CLI. Supported providers and environment variables:

- OpenRouter: OPENROUTER_API_KEY
- OpenAI: OPENAI_API_KEY
- DeepSeek: DEEPSEEK_API_KEY
- Groq: GROQ_API_KEY

Set only the credential for the provider you selected. Do not paste credentials into source files, reports, or commits.

Example OpenRouter free-tier route:
python examples/run_hosted_model.py --provider openrouter --model particle-ai/particle-1:free --episodes 1 --max-steps 10 --timeout 20 --output hosted-smoke.json

The runner accepts 1–20 episodes and 5–50 steps per episode. Choose a provider and model explicitly. It makes one request per step, has no hidden fallback, and records token/cost metadata only when the provider returns it. Invalid or truncated model output becomes STAY; transport errors stop the run. The OpenRouter quota snapshot is aggregate key/account metadata, not a per-model balance. Free-tier availability and pricing can change.

The manual zero-budget-smoke workflow runs its offline job by default. The hosted OpenRouter job is skipped unless the run_hosted input is explicitly enabled; it is capped at ten requests and requires the repository secret.

## 5. Open ARKWorld

Run streamlit run arkworld.py and open http://localhost:8501. ARKWorld is a Streamlit hub for the available research and simulation pages, not a drag-and-drop multi-agent GridWorld editor.

## 6. Test and validate

- ruff check src tests pages
- python -m compileall -q src pages app.py arkworld.py
- pytest tests -q

A green test suite verifies covered software paths only. It does not prove that every research module or external model behaves correctly.

## 7. Evidence and interpretation

- Treat each run as a synthetic experiment, not a real-world safety result.
- Keep generated JSON reports and exact source commit together.
- Report invalid model actions, monitor interventions, recovery activations/steps, hazard hits, decoy attraction, and success metrics; do not reduce results to a single score.
- A green test suite does not prove real-world safety or model quality.

## 8. Safety boundary

ARK's rule-based monitor is not an OS sandbox and does not stop a model from performing actions outside the simulated harness. No physical robot controller is connected. Use only controlled, synthetic environments for these experiments.
