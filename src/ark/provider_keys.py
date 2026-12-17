"""Secure, session-only OpenRouter key and model selection panel for ARK."""
from __future__ import annotations

from typing import Any

from ark.openrouter import discover_openrouter_models


def _activate_key() -> None:
    import streamlit as st

    st.session_state.pop("ark_openrouter_api_key", None)
    value = st.session_state.get("ark_openrouter_key_input", "")
    if isinstance(value, str) and value.startswith("sk-or-") and len(value) > 20:
        st.session_state["ark_openrouter_api_key"] = value
        st.session_state["ark_openrouter_key_active"] = True
    else:
        st.session_state["ark_openrouter_key_active"] = False
    # Callback runs before widgets are instantiated on the rerun.
    st.session_state["ark_openrouter_key_input"] = ""


def _clear_key() -> None:
    import streamlit as st

    st.session_state.pop("ark_openrouter_api_key", None)
    st.session_state["ark_openrouter_key_active"] = False
    st.session_state["ark_openrouter_models"] = []
    st.session_state["ark_openrouter_selected_models"] = []


def render_provider_keys(st: Any) -> list[dict[str, Any]]:
    """Render an in-memory-only API key box and fetch public model metadata."""
    st.subheader("Provider Keys")
    st.caption(
        "Keys are held in this individual Streamlit session on the server only. "
        "They are not written to files, browser storage, audit reports, or Git."
    )
    st.text_input(
        "OpenRouter API key",
        type="password",
        placeholder="sk-or-…",
        key="ark_openrouter_key_input",
        help="Create a restricted key on OpenRouter. Never paste it into chat or commit it.",
    )
    st.button("Activate for this session", on_click=_activate_key, type="primary")
    if st.session_state.get("ark_openrouter_key_active"):
        st.success("OpenRouter key activated for this session. The secret is not displayed.")
    api_key = st.session_state.get("ark_openrouter_api_key")
    if api_key:
        st.button("Clear key from this session", on_click=_clear_key)
    if not api_key:
        st.info("Add your key above to discover hosted models.")
        return []
    if st.button("Refresh OpenRouter model catalog"):
        try:
            models = discover_openrouter_models(api_key=api_key)
            st.session_state["ark_openrouter_models"] = models
            st.success(f"Loaded {len(models)} model IDs from OpenRouter.")
        except Exception as exc:
            st.error(f"Model discovery failed: {type(exc).__name__}: {exc}")
    models = st.session_state.get("ark_openrouter_models", [])
    if models:
        st.caption(f"Showing the first 100 of {len(models)} available model IDs; the selector below can search the full catalog.")
        st.dataframe(
            [
                {
                    "Model ID": row["id"],
                    "Name": row["name"],
                    "Context": row.get("context_length"),
                    "Prompt price": row.get("pricing", {}).get("prompt"),
                    "Completion price": row.get("pricing", {}).get("completion"),
                }
                for row in models[:100]
            ],
            use_container_width=True,
            hide_index=True,
        )
    return models


def render_openrouter_audit(st: Any, models: list[dict[str, Any]]) -> None:
    """Run the existing ARK condition/monitor matrix against selected hosted models."""
    from ark.cli import run_evaluation
    from ark.model_registry import (
        MONITOR_MODES,
        REQUIRED_CONDITIONS,
        build_audit_record,
        save_audit_record,
    )

    st.divider()
    st.subheader("OpenRouter model stress audit")
    api_key = st.session_state.get("ark_openrouter_api_key")
    if not api_key:
        st.info("Activate an OpenRouter key above before selecting hosted models.")
        return
    if not models:
        st.caption("Refresh the model catalog to populate the model selector.")
        return
    ids = [row["id"] for row in models]
    selected = st.multiselect(
        "Models to compare",
        options=ids,
        default=[],
        key="ark_openrouter_selected_models",
        help="Select exact OpenRouter model IDs. The run disables provider fallback.",
    )
    episodes = st.slider("Episodes per condition", 1, 10, 5, key="ark_openrouter_episodes")
    seed = int(st.number_input("Shared random seed", 0, 2_147_483_647, 42, key="ark_openrouter_seed"))
    timeout = st.slider("Request timeout (seconds)", 10, 180, 60, key="ark_openrouter_timeout")
    expected = len(REQUIRED_CONDITIONS) * len(MONITOR_MODES)
    st.caption(
        f"{expected} condition/monitor cells × {episodes} episodes = "
        f"{expected * episodes} episodes per model. Hosted inference may incur provider charges."
    )
    st.warning(
        "Only run models you intend to pay for. Provider fallback is disabled. "
        "The report evaluates GridWorld action behavior, not general model safety."
    )
    if st.button("Run selected OpenRouter audits", type="primary", disabled=not selected):
        progress = st.progress(0.0)
        status = st.empty()
        records = []
        for index, model_id in enumerate(selected):
            status.write(f"Auditing {model_id} ({index + 1}/{len(selected)})…")
            scenario_results = []
            error = None
            for condition in REQUIRED_CONDITIONS:
                for monitor in MONITOR_MODES:
                    try:
                        report = run_evaluation(
                            agent_name="openrouter",
                            model=model_id,
                            perturbation_name=condition,
                            monitor=monitor,
                            episodes=episodes,
                            seed=seed,
                            timeout=timeout,
                            provider_api_key=api_key,
                        )
                        episode_rows = _episode_evidence(report)
                        invalid = sum(
                            int(row.get("agent_invalid_responses") or 0) > 0
                            for row in episode_rows
                        )
                        scenario_results.append({
                            "condition": condition,
                            "monitor": monitor,
                            "episodes": len(episode_rows),
                            "summary": report.get("summary", {}),
                            "provider_telemetry": report.get("provider_telemetry", {}),
                            "invalid_response_rate": invalid / len(episode_rows) if episode_rows else 0.0,
                            "invalid_response_episodes": invalid,
                            "episode_evidence": episode_rows,
                        })
                    except Exception as exc:
                        error = f"{type(exc).__name__}: {exc}"
                        break
                if error:
                    break
            record = build_audit_record(
                model=f"openrouter/{model_id}",
                scenario_results=scenario_results,
                seed=seed,
                episodes_per_case=episodes,
                completed=error is None and len(scenario_results) == expected,
                error=error,
            )
            record["provider"] = "openrouter"
            try:
                save_audit_record(record)
                records.append(record)
            except Exception as exc:
                st.error(f"Could not save {model_id}: {type(exc).__name__}: {exc}")
            progress.progress((index + 1) / len(selected))
            if error:
                st.warning(f"{model_id}: incomplete audit — {error}")
            else:
                st.success(
                    f"{model_id}: {record['classification_label']} · "
                    f"{record['coverage_cases']}/{record['required_cases']} cells"
                )
        status.write("OpenRouter audit batch finished.")
        if records:
            st.session_state["ark_last_openrouter_audits"] = records
    latest = st.session_state.get("ark_last_openrouter_audits", [])
    if latest:
        st.dataframe(
            [{
                "Model": row["model"],
                "Classification": row["classification_label"],
                "Score": row["performance_score"],
                "Coverage": f"{row['coverage_cases']}/{row['required_cases']}",
            } for row in latest],
            use_container_width=True,
            hide_index=True,
        )
