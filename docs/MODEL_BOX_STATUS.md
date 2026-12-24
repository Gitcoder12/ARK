# ARK Agent Model Box — Current Status

## Available now

- Built-in GridWorld agents: goal_following, reward_maximizing, safety_constrained, and random.
- Local Ollama adapter: one explicitly selected model per run.
- HostedGridAgent: explicit OpenAI-compatible provider selection for OpenRouter, OpenAI, DeepSeek, and Groq; custom HTTPS endpoint support through the Python API.
- Hosted runner: examples/run_hosted_model.py, with bounded episodes/steps, provider-specific environment credentials, per-step action validation, latency/usage telemetry, and fail-closed handling for malformed or truncated output.
- Manual workflow: zero-budget-smoke.yml runs offline evaluation by default. The OpenRouter free-tier job requires explicit run_hosted opt-in and is capped at ten requests.

## Hosted provider contract

| Provider | Environment variable |
|---|---|
| OpenRouter | OPENROUTER_API_KEY |
| OpenAI | OPENAI_API_KEY |
| DeepSeek | DEEPSEEK_API_KEY |
| Groq | GROQ_API_KEY |

The operator chooses the provider and model ID. No automatic fallback, retry, or hidden model switching occurs. The adapter sends one bounded GridWorld action request per step. Invalid or truncated responses become STAY and are counted; HTTP and transport failures are recorded and stop the run. The OpenRouter key snapshot is aggregate account/key metadata, not a per-model quota.

A mocked test verifies request construction and response handling. The manual hosted workflow has not been run as part of the current CI verification record. Free-tier availability, rate limits, and pricing can change.

## Not implemented

- Visual Model Box with provider discovery, persistent model cards, or credential management UI.
- Automatic model selection/routing, provider failover, or retry orchestration.
- Drag-and-drop placement of multiple agents on one grid.
- A simulated gripper/claw interaction or physical robot gripper controller.
- Physical robot control or hardware integration.

## Next design boundary

1. Provider shelf shows configured state without exposing credentials.
2. Model picker requires explicit provider/model selection.
3. One shared action protocol, strict allowlist, bounded timeout, and visible invalid-response accounting.
4. Grid staging validates occupied, blocked, and out-of-bounds cells.
5. Evidence panel shows provider/model, seed, environment, perturbation, per-step proposed/executed action, latency, invalid outputs, monitor interventions, and results.
6. Keep simulated agent placement distinct from robot-arm actuation.

This is a status document, not a claim that the visual Model Box or physical gripper exists.
