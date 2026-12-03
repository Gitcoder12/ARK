# ARK Model Catalog and Ranking

ARK's Models Box is the dedicated model workspace. Keep model discovery separate from agent experiments and research pages.

## Navigation
- Dedicated Models page in Streamlit multipage navigation.
- Search provider, model ID, family, capability, and tags.
- Case-insensitive alphabetical A–Z index.
- Provider and capability filters.
- Details: exact model ID, context length, modalities, tool support, availability date, dated pricing source, and configuration status.
- Separate Rankings tab; never mix an alphabetical directory with a leaderboard.

## Evidence-based rankings
A model remains **Unranked** until ARK has a completed evaluation with adequate sample coverage. Reputation and marketing claims do not create an ARK score.

Rank separately for agent task completion, coding correctness, tool-use reliability, latency/throughput, cost per successful task, and robustness under ARK perturbations and monitor conditions.

Every ranking row must include sample count, benchmark version, run date, provider/model identifier, and uncertainty where available. Do not combine incomparable suites without a published normalization method.

## Safety and cost
- Never call a hosted provider merely to populate the directory.
- Do not fetch paid model lists during page load.
- Never store API keys in the catalog.
- Provider configuration is not proof of reachability.
- Clearly separate local Ollama inventory from hosted model metadata.
