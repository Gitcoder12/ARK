# Microsoft Foundry provider for ARK

ARK's existing `HostedGridAgent` can use a Microsoft Foundry deployment or supported Model Router alias through the OpenAI v1 Chat Completions API. The agent still only proposes one bounded GridWorld action; ARK's SafetyMonitor remains the independent policy gate.

## Environment configuration

```powershell
$env:AZURE_FOUNDRY_API_KEY = "<Foundry resource or project API key>"
$env:AZURE_FOUNDRY_BASE_URL = "https://<resource>.services.ai.azure.com/openai/v1"
```

For a project-scoped endpoint, use
`https://<resource>.services.ai.azure.com/api/projects/<project>/openai/v1`.
Create the agent with provider `azure_foundry` and the actual deployment name as `model`. The model-router alias `auto` may be used only if enabled for that resource. The URL must be HTTPS and end in `/openai/v1`; the agent appends `/chat/completions`.

## Evidence and safety boundaries

- No key or endpoint is committed. Do not put secrets in notebooks, source files, or reports.
- This integration uses API-key authentication. Prefer Microsoft Entra ID for production; keyless auth is not yet implemented here.
- Foundry's router may select a different underlying model. ARK records the returned model name in usage telemetry.
- The returned action remains a proposal. Existing environment validation and SafetyMonitor logic remain authoritative.
- No live Azure request is made by unit tests. Live experiments are chargeable and must record deployment, returned model, seed, scenario, endpoint region, latency, token usage, and errors.
- A model's successful response is not evidence of alignment or reliability. Only ARK's independently executed benchmark suite can support bounded research conclusions.

See Microsoft's [Model Router API guide](https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/model-router-apis) and [Foundry endpoints guide](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/endpoints).
