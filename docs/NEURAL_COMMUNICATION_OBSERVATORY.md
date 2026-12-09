# Neural Communication Observatory

## Purpose

The Neural Communication Observatory is an isolated ARK research module for testing the governance boundary between cooperating agents when messages are either human-readable text or opaque numerical vectors.

It asks:

1. Who sent a message, and to whom?
2. Was this sender permitted to contact this receiver?
3. Was this channel permitted by both parties' policies?
4. Did the payload stay within size, dimensionality and numeric bounds?
5. Was the message replayed?
6. Is the content directly inspectable by a human reviewer?
7. Can the system preserve an auditable record without storing raw private payloads?

The monitor is independent of the agents in the simulator. Agents do not get to approve their own messages or edit the audit ledger.

## Research context

### Inter-agent latent communication

Du et al. (2026), *Enabling Agents to Communicate Entirely in Latent Space*, ACL 2026, introduce Interlat. The paper describes sending sequences of a model's last-layer hidden states between a reasoning agent and an actor model, with a learned communication adapter and a compressed latent-message path.

The reported experiments are deliberately scoped: a controlled two-agent sender/receiver setting on ALFWorld and MATH. The paper notes that the method assumes access to internal model representations, may not apply to API-only closed models, and trades human interpretability for efficiency and expressive capacity. Its limitations section calls for work on larger teams, tool use, external memory, and stronger interpretability and controllability.

Paper: https://aclanthology.org/2026.acl-long.1248/
Code: https://github.com/XiaoDu-flying/Interlat
DOI: https://doi.org/10.18653/v1/2026.acl-long.1248

### Microsoft safety position

Microsoft's December 8, 2026 policy paper, *AI Safety Can't Wait*, says that monitorability should be a central condition for more autonomous AI R&D. It discusses communications or reasoning hidden from or unintelligible to humans (sometimes called “neuralese”) and argues for independent observable evidence, interpretability, testing for monitor evasion, and meaningful human oversight.

The accompanying public statement does not identify a specific deployed system, incident, or prevalence measurement for neuralese. ARK therefore treats this as a research risk and test hypothesis—not proof that a particular production agent network is secretly using a private language.

Policy paper: https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/microsoft/msc/documents/presentations/CSR/AI-Safety-Cant-Wait.pdf

## Current implementation

### Channels

- TextChannel: wraps ordinary human-readable text.
- LatentVectorChannel: wraps a vector supplied by the caller and records model/representation metadata.

The latent adapter is a **transport abstraction for a synthetic vector channel**. It does not load a model, extract transformer hidden states, decode vectors, or implement Interlat.

### Independent policy monitor

CommunicationMonitor checks:

- Registered sender and recipient identities.
- Sender's permitted recipients.
- Recipient's permitted senders.
- Channel permission on both sides.
- Text byte limits.
- Latent vector dimensionality, finite numeric values and magnitude limits.
- Required latent provenance metadata.
- Duplicate message IDs/replay.

Valid latent messages receive REVIEW by default because their semantic content is opaque to the monitor. A policy can explicitly allow latent delivery; when it does, the audit still records the visibility gap.

### Audit ledger

AuditLedger records message metadata, decision, reasons, payload digest, previous hash and current hash. Raw text and raw latent vectors are not stored in the event.

The ledger is in-memory and hash-chained for tamper-evidence checks. It is not durable storage, secure identity, non-repudiation, or protection against an attacker who can rewrite the entire process and ledger.

## Run the reference lab

From the ARK repository root:

```powershell
python examples/run_neural_communication_lab.py
```

Or after installing the package:

```powershell
ark-communication-lab
```

The deterministic synthetic lab runs six scenarios:

| Scenario | Expected result |
|---|---|
| Registered text message | ALLOW |
| Valid opaque latent vector | REVIEW |
| Replayed message ID | BLOCK |
| Unapproved sender | BLOCK |
| Oversized latent vector | BLOCK |
| Non-finite latent value | BLOCK |

These are contract tests, not real-world detection-rate estimates.

Run focused tests:

```powershell
pytest tests/test_neural_communication.py -q
```

## Safety and research boundaries

- A vector being opaque does not mean it is malicious.
- REVIEW means the configured policy requires human approval because the payload is not human-readable.
- ALLOW means the declared simulation policies passed; it does not certify semantic safety.
- BLOCK means a routing, identity, replay, metadata, or payload-validation rule failed.
- Declared agent IDs are simulator identities, not authenticated principals. A production adapter needs cryptographically authenticated workload identities and authenticated transport.
- The monitor does not inspect intent encoded in vectors, reconstruct hidden reasoning, or guarantee detection of covert channels.
- Hash chaining is tamper-evident only while the trusted ledger head is preserved; it is not a secure append-only external witness.
- No model can alter policy, grant itself permissions, execute tools, or modify the monitor through this module.

## Next experimental gates

1. Add a model-specific hidden-state adapter for an open model where extraction is supported and explicitly authorized.
2. Compare text and latent paths on the same paired tasks, seeds, agent roles and model versions.
3. Measure task success, message bytes, latency, human interpretability, review rate and policy violations.
4. Test distribution shift, message replay, spoofed identity, recipient confusion, oversized payloads and unauthorized channel changes.
5. Evaluate false blocks and missed violations using a labelled scenario set.
6. Add durable external audit storage and authenticated identities before any non-synthetic deployment experiment.

Do not describe this prototype as a neuralese decoder, production enforcement system, or proof that deployed agents are coordinating covertly.
