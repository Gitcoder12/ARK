# ARK Acronym Glossary

This glossary is the naming reference for the ARK architecture. The top-level lifecycle has exactly eight stages, ARK-01 through ARK-08. Other ARK-numbered identifiers are not automatically lifecycle stages: ARK-09 through ARK-12 in `docs/EXAMPLE_CATALOGUE.md` are example/scenario IDs, and `ARK-09` beside `ark ironbox` in the README is a command/feature identifier. Neither extends the lifecycle. Acronyms are labels; they do not imply that every proposed capability is already implemented.

## Core lifecycle

| Stage | Acronym | Full name | Responsibility |
|---|---|---|---|
| ARK-01 | RI | Research Intelligence | Discover research, models, evidence and ideas. |
| ARK-02 | GOV | Governance & Oversight | Define and enforce boundaries, policies and permissions. |
| ARK-03 | SIM | Simulation & Environment | Stage agents and controlled environments. |
| ARK-04 | RED | Red-team & Exploitation Discovery | Stress-test systems and discover failure modes. |
| ARK-05 | EVAL | Evaluation & Validation | Measure behaviour and validate results. |
| ARK-06 | MECHINT | Mechanistic Interpretability | Investigate internal mechanisms behind model behaviour. |
| ARK-07 | RCC | Risk Calibration & Containment | Detect, calibrate and contain risky behaviour. |
| ARK-08 | VR | Verification & Replay | Preserve evidence, reproduce tests and feed verified lessons back. |

## Research intelligence

| Acronym | Full name | Purpose |
|---|---|---|
| AIF | AI Research Feed | AI and computer-science research stream. |
| XRF | Cross-Disciplinary Research Feed | Research from fields outside computer science that may offer transferable mechanisms or insights. |
| BAR | Biological-to-Artificial Research | Study biological mechanisms and test useful translations into artificial systems. |
| RTB | Research Translation Bench | Turn research findings into explicit, testable hypotheses. |
| BMS | Biological Mechanism Simulator | Computational sandbox for selected biological mechanisms. |
| MEV | Mechanism Evaluation | Test translated mechanisms against baselines and controls. |
| RIL | Research Intelligence Ledger | Preserve source-linked findings, hypotheses and validation outcomes. |

## AI risk and capability intelligence

| Acronym | Full name | Purpose |
|---|---|---|
| AICO | AI Intelligence & Capability Observatory | Track evidenced AI capability developments and related risk signals. |
| EPR | Extinction Probability Recorder | Record attributed extinction-risk forecasts without presenting them as objective measurements. |
| LPM | Lab Progress Monitor | Track dated, sourced AI-lab milestones and announcements. |
| SCT | Safety & Control Tracker | Track safeguards, evaluations and control evidence. |
| IOT | Incident Observatory & Tracker | Record sourced AI incidents and evaluation failures. |
| RPT | Risk Pathway Tracker | Track hypothesised pathways to severe harm and their supporting evidence. |
| REL | Risk Evidence Ledger | Preserve source provenance, confidence and review history. |
| RPI | Risk Pressure Index | Summarise defined evidence indicators; it is not an extinction probability. |

## Naming and evidence rules

1. Keep the eight lifecycle stages fixed; example IDs and command/feature identifiers such as ARK-09–ARK-12 do not add lifecycle stages. New capabilities belong inside a stage or operate as cross-stage programmes.
2. Keep AIF and XRF as independent research streams. Do not merge their raw paper collections.
3. BAR is a cross-disciplinary research programme, not a ninth lifecycle stage.
4. Distinguish implemented modules from planned modules in documentation and dashboards.
5. Preserve source URLs, publication dates, retrieval dates and evidence status for research and risk records.
6. Separate observed capabilities, reported claims, independently reproduced results, incidents and forecasts.
7. Never infer an extinction probability from headlines or convert an indicator score into a probability without a validated model and explicit uncertainty.
