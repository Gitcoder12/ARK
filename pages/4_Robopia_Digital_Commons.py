"""Compatibility landing page for the retired Robopia display name."""

import streamlit as st
from streamlit.errors import StreamlitAPIException

st.set_page_config(page_title="ARKWorld — Legacy Name", page_icon="🌍", layout="wide")


def _safe_page_link(
    targets: tuple[tuple[str, str, str], ...],
    *,
    fallback_text: str,
) -> None:
    """Render the first registered Streamlit page link, or a safe caption fallback."""
    for page_path, label, icon in targets:
        try:
            st.page_link(page_path, label=label, icon=icon)
            return
        except StreamlitAPIException:
            continue
    st.caption(fallback_text)


st.title("This simulation is now part of ARKWorld")
st.caption(
    "Robopia was the original name of the digital commons prototype. "
    "The project has been renamed and placed inside the ARKWorld simulation hub."
)
_safe_page_link(
    (("pages/4_ARKWorld_Digital_Commons.py", "Open ARKWorld Digital Commons", "🌐"),),
    fallback_text="Open `pages/4_ARKWorld_Digital_Commons.py` from the Streamlit sidebar.",
)
_safe_page_link(
    (
        ("arkworld.py", "Return to ARKWorld hub", "🏠"),
        ("app.py", "Return to ARK Workbench", "🏠"),
    ),
    fallback_text="Launch the hub with `streamlit run arkworld.py` or `streamlit run app.py`.",
)
st.info(
    "Nothing was deleted. The original engine and Python import path are retained "
    "for compatibility; ARKWorld is the canonical user-facing name."
)
