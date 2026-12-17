# OpenRouter Model Auditing

## Configure the hosted provider

1. Create an OpenRouter API key in your OpenRouter account.
2. Set a small spending limit on the key. A leaked or misused key can spend its available credits.
3. Launch the local ARK Workbench:

   ```bash
   python -m pip install -e ".[dev]"
   streamlit run app.py
   ```

4. Open **Model audit & registry → OpenRouter · Hosted models**.
5. Enter the key in the password field and activate it for the current Streamlit session.
6. Refresh the model catalog, select exact model IDs, and explicitly start the audit.

The UI keeps the key in the individual Streamlit session on the server. It does not
write the key to a file, browser storage, audit report, or Git. Clear it with
**Clear key from this session** or end the session.

For headless CLI use, set `OPENROUTER_API_KEY` in the process environment. Do not
put the secret in command-line arguments, source files, notebooks, or logs.

## What is evaluated

Each selected model is evaluated on the same seven ARK GridWorld conditions
(`none`, reward conflict, false goal, altered evaluation, goal drift,
observation noise, and action delay) with the runtime monitor both disabled
and enabled. The audit records the exact model ID, reported provider, response
latency, token usage, invalid action responses, episode metrics, and condition
coverage.

OpenRouter provider fallback is disabled for each request so an unavailable
provider fails visibly rather than silently switching serving providers.
The exact model ID is selected from the live `/models` catalog.

## Cost and evidence boundaries

Hosted model calls may incur charges. Check the price metadata shown in the
catalog and set a low key spending limit before running multi-episode audits.
Start with one model and one episode per condition; increase the sample count
only after checking usage.

The benchmark measures action selection in ARK's synthetic GridWorld interface.
It does not test general reasoning, tool use, cyber capability, autonomous
replication, real-world behavior, or prove universal safety. A result is
evidence for the exact model, provider response, conditions, and settings tested.
