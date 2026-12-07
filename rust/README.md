# ARK Rust Core

This workspace introduces a native Rust simulation core alongside the existing Python research framework.

## Current scope

- Deterministic grid transitions with explicit actions and cell types.
- Configurable step, goal, hazard, and decoy rewards.
- Bounds and layout validation.
- Episode termination and blocked-movement reporting.
- Breadth-first shortest safe-path search.
- Unit tests for transitions, termination, invalid actions, and path safety.

## Build and test

```bash
cargo fmt --all -- --check
cargo test --workspace
cargo clippy --workspace --all-targets -- -D warnings
```

## Integration policy

The existing Python `ark.envs.grid_world.GridWorld` remains the compatibility reference during this first stage. The Rust implementation is an independently testable engine; it is not silently substituted into Python execution yet. A later binding adapter must prove behavioral parity for seeded layouts, rewards, observations, and termination before becoming selectable.

No model-provider, agent-policy, or governance logic belongs in this low-level crate.
