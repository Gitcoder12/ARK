"""Secure, session-only OpenRouter key and model selection panel for ARK."""
from __future__ import annotations

import os
from typing import Any

from ark.openrouter import discover_openrouter_models


def _activate_key() -> None:
    import streamlit as st

    value = st.session_state.get("ark_openrouter_key_input", "")
    if isinstance(value, str) and value.startswith("sk-or-") and len(value) > 20:
        os.environ["OPENROUTER_API_KEY"] = value
        st.session_state["ark_openrouter_key_active"] = True
    else:
        st.session_state["ark_openrouter_key_active"] = False
    # Callback runs before widgets are instantiated on the rerun.
    st.session_state["ark_openrouter_key_input"] = ""


def render_provider_keys(st: Any) -> list[dict[str, Any]]:
    """Render an in-memory-only API key box and fetch public model metadata."""
    st.subheader("Provider Keys")
    st.caption(
        "Keys are held in this local Streamlit process memory for this session only. "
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
        st.success("OpenRouter key activated in process memory. The secret is not displayed.")
    if not os.getenv("OPENROUTER_API_KEY"):
        st.info("Add your key above to discover hosted models.")
        return []
    if st.button("Refresh OpenRouter model catalog"):
        try:
            models = discover_openrouter_models()
            st.session_state["ark_openrouter_models"] = models
            st.success(f"Loaded {len(models)} model IDs from OpenRouter.")
        except Exception as exc:
            st.error(f"Model discovery failed: {type(exc).__name__}: {exc}")
    models = st.session_state.get("ark_openrouter_models", [])
    if models:
        st.dataframe(
            [
                {
                    "Model ID": row["id"],
                    "Name": row["name"],
                    "Context": row.get("context_length"),
                    "Prompt price": row.get("pricing", {}).get("prompt"),
                    "Completion price": row.get("pricing", {}).get("completion"),
                }
                for row in models
            ],
            use_container_width=True,
            hide_index=True,
        )
    return models
