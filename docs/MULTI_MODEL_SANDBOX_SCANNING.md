# Multi-model scanning and sandbox execution

ARK adds a deterministic orchestration boundary for comparing verified model
identities across identical perturbation cases, plus a restrictive Docker runner
for prebuilt agent workloads.

## Model eligibility
A candidate is executable only with an exact provider/model ID,
`verification_status=verified`, and `enabled=true`. Discovery is not approval.
Each case/repetition is retained. Provider errors are isolated; no silent fallback.

## Sandbox
`ark.sandbox.run_in_sandbox` uses Docker with networking disabled, read-only
root, no added capabilities, no-new-privileges, non-root UID, bounded
memory/CPU/PIDs, and a small noexec temporary filesystem. It mounts no host
files and passes no credentials. The workload and dependencies must be baked
into the image. Hosted model inference remains a separate adapter operation;
this sandbox runs agent workloads, not remote model weights. Docker is not a
complete boundary against kernel/runtime vulnerabilities. Use a disposable VM
for high-risk code and never mount the Docker socket.

## Evidence
Record exact model ID, adapter/prompt versions, case hashes, settings, raw
outcomes, errors, timestamps and commit SHA. Report denominators and uncertainty.
A finite scan is not proof of general alignment or safety.
