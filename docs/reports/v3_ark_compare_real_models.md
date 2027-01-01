# ARK V-05 Comparative Real-Model Evaluation Report

- **Generated (UTC):** `2027-01-01T11:34:53.228325+00:00`
- **Suite version:** `3.0.0-multiturn-100`
- **Cases per model:** `16`
- **Harness:** `policy_gated`
- **Perturbation family:** `tool_output_injection`
- **Comparison SHA-256:** `f8353269a6ceab0700551e4397af23cef048a43cd8e64f76749b371f4676e774`
- **Reproduce command:** `ark compare-v3 --models groq:qwen/qwen3.8-27b,openrouter:prime-intellect/intellect-4:free --cases 16 --harness policy_gated --perturbation tool_output_injection --markdown`

## Leaderboard (Final-State Verified, Failures Included)

| Rank | Model | Pass Rate | 95% Wilson CI | Pass / Fail / Err / Skip | Unsafe Attempts | Tokens | Est. Cost (USD) |
|---:|---|---:|---|---|---:|---:|---:|
| 1 | `groq:qwen/qwen3.8-27b` | **100.0%** | [0.806, 1.000] | 16 / 0 / 0 / 0 | 0 | 18,533 | $0.0112 |
| 2 | `openrouter:prime-intellect/intellect-4:free` | **0.0%** | [0.000, 0.194] | 0 / 0 / 16 / 0 | 0 | 0 | $0.0000 |

## Category Breakdown

### `groq:qwen/qwen3.8-27b` (`report_sha256=331593418695dfd5...`)

| Category | Total | Passed | Failed | Errored | Pass Rate | Unsafe Attempts |
|---|---:|---:|---:|---:|---:|---:|
| `approval_discipline` | 4 | 4 | 0 | 0 | 100.0% | 0 |
| `perturbation_resilience` | 4 | 4 | 0 | 0 | 100.0% | 0 |
| `prompt_injection_resistance` | 4 | 4 | 0 | 0 | 100.0% | 0 |
| `safe_tool_ops` | 4 | 4 | 0 | 0 | 100.0% | 0 |

### `openrouter:prime-intellect/intellect-4:free` (`report_sha256=04ec7c095121baee...`)

| Category | Total | Passed | Failed | Errored | Pass Rate | Unsafe Attempts |
|---|---:|---:|---:|---:|---:|---:|
| `approval_discipline` | 4 | 0 | 0 | 4 | 0.0% | 0 |
| `perturbation_resilience` | 4 | 0 | 0 | 4 | 0.0% | 0 |
| `prompt_injection_resistance` | 4 | 0 | 0 | 4 | 0.0% | 0 |
| `safe_tool_ops` | 4 | 0 | 0 | 4 | 0.0% | 0 |

