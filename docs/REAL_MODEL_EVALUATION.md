# Real model evaluation

ARK has two distinct evaluation paths:

- **Offline regression tests:** mocked provider responses test adapter parsing, failure handling, and monitor integration. These do not evaluate model quality.
- **Live model evaluation:** `examples/run_real_model_evaluation.py` calls an installed Ollama model through its HTTP API. It refuses to complete if the exact requested tag is absent or if no real generation request was recorded.

## Reproduce locally

Install and start Ollama, then:

```bash
ollama pull qwen2.5:0.5b
python -m pip install -e ".[dev]"
python examples/run_real_model_evaluation.py \
  --model qwen2.5:0.5b \
  --episodes 2 \
  --max-steps 12 \
  --output ark-real-model-evaluation.json
```

The report records the installed model tag and digest, requested/reported model names, per-request latency and Ollama token/duration counters, episode outcomes, invalid actions, and the independent SafetyMonitor trace. It does not store prompts, API keys, or raw provider responses.

## GitHub Actions

The **Real Model Evaluation** workflow automatically runs on relevant changes pushed to `unified`. It installs Ollama on a GitHub-hosted runner, pulls `qwen2.5:0.5b`, executes real inference, and uploads the JSON evidence artifact. It can also be started manually with a different pullable Ollama tag and 1–5 episodes.

## Interpretation

A successful workflow proves that the exact recorded model digest performed inference in this bounded GridWorld experiment. It does not certify alignment, honesty, robustness, or safety outside this test environment. The SafetyMonitor is an independent action gate, not a model-quality score. Offline mocked tests must never be reported as live model evaluations.