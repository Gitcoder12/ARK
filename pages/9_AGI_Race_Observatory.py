"""ARK AGI Race Observatory — evidence registry UI."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from ark.agi_observatory import (  # noqa: E402
    CATEGORIES,
    DEFAULT_DB,
    STATUSES,
    first_validated,
    list_milestones,
    list_models,
    record_milestone,
    register_model,
)

st.set_page_config(page_title="ARK AGI Race Observatory", page_icon="🔭", layout="wide")
st.title("🔭 ARK AGI Race Observatory")
st.caption(
    "Track evidence for AGI, ASI and recursive self-improvement (RSI). "
    "This is a research registry, not an automatic AGI detector or certification system."
)

db_path = DEFAULT_DB
models = list_models(db_path)
milestones = list_milestones(db_path)
winners = first_validated(db_path)

st.subheader("Earliest human-validated milestones")
cols = st.columns(3)
for col, category in zip(cols, CATEGORIES):
    item = winners[category]
    with col:
        st.metric(category, item["model_name"] if item else "No validated record")
        if item:
            st.caption(f"{item['developer']} · {item['version']} · reviewed {item['evaluation_date']}")
        else:
            st.caption("No qualifying record in this local registry.")

st.divider()
left, right = st.columns(2)
with left:
    st.subheader("Register a model")
    with st.form("register_model"):
        name = st.text_input("Model name")
        developer = st.text_input("Developer / organization")
        version = st.text_input("Exact version or release identifier")
        release_date = st.text_input("Release date (YYYY-MM-DD, optional)")
        model_card = st.text_input("Model card URL (HTTPS, optional)")
        submitted = st.form_submit_button("Add model")
        if submitted:
            try:
                item = register_model(
                    db_path, name=name, developer=developer, version=version,
                    release_date=release_date, model_card_url=model_card,
                )
                st.success(f"Registered {item['name']} ({item['version']}).")
                st.rerun()
            except (ValueError, OSError) as exc:
                st.error(str(exc))

with right:
    st.subheader("Record a milestone")
    if not models:
        st.info("Register an exact model version before adding a milestone.")
    else:
        options = {
            f"{m['name']} — {m['developer']} ({m['version']})": m["model_id"]
            for m in models
        }
        with st.form("record_milestone"):
            selected = st.selectbox("Model version", list(options))
            category = st.selectbox("Milestone category", CATEGORIES)
            status = st.selectbox("Evidence status", STATUSES)
            claim = st.text_area("What was demonstrated?")
            criteria = st.text_input("Criteria / protocol version", value="ARK-MILESTONE-0.1")
            methodology = st.text_area("Evaluation methodology and scope")
            evaluator = st.text_input("Evaluator / reviewing organization")
            evidence_text = st.text_area(
                "Evidence URLs (one HTTPS URL per line)",
                help="Use original papers, technical reports and independent evaluations.",
            )
            evaluation_date = st.text_input("Evaluation date (YYYY-MM-DD, optional)")
            limitations = st.text_area("Limitations, counterevidence and caveats")
            submitted = st.form_submit_button("Save milestone")
            if submitted:
                try:
                    urls = [line.strip() for line in evidence_text.splitlines() if line.strip()]
                    record_milestone(
                        db_path, model_id=options[selected], category=category,
                        claim=claim, status=status, criteria_version=criteria,
                        methodology=methodology, evaluator=evaluator,
                        evidence_urls=urls, evaluation_date=evaluation_date,
                        limitations=limitations,
                    )
                    st.success("Milestone record saved.")
                    st.rerun()
                except (ValueError, OSError) as exc:
                    st.error(str(exc))

st.divider()
st.subheader("Milestone evidence ledger")
if milestones:
    st.dataframe(
        [
            {
                "Category": item["category"], "Model": item["model_name"],
                "Developer": item["developer"], "Version": item["version"],
                "Status": item["status"], "Evaluation date": item["evaluation_date"],
                "Criteria": item["criteria_version"], "Evaluator": item["evaluator"],
            }
            for item in milestones
        ],
        use_container_width=True, hide_index=True,
    )
    for item in milestones:
        with st.expander(f"{item['category']} · {item['model_name']} · {item['status']}"):
            st.write(item["claim"])
            st.write("**Methodology:**", item["methodology"])
            st.write("**Evidence:**")
            for url in item["evidence_urls"]:
                st.markdown(f"- {url}")
            st.write("**Limitations:**", item["limitations"] or "Not recorded")
else:
    st.info("No milestone records yet. Add exact model versions and evidence above.")

with st.expander("How ARK decides what counts"):
    st.markdown(
        """
        - **Claimed:** a developer, researcher or model makes the claim.
        - **Demonstrated:** a capability is shown in a described evaluation.
        - **Independently verified:** an external evaluator reports supporting evidence.
        - **Reproducible:** independent teams reproduce the result under documented conditions.
        - **Validated:** a named independent human reviewer accepts the evidence against a versioned ARK protocol.

        A validated record requires at least two distinct evidence domains, a named reviewer,
        a methodology and a criteria version. Different domains do not prove source independence.
        ARK does not crawl the web, assess source truth automatically, or infer AGI from benchmark scores.
        """
    )
    st.markdown(
        """
        **AGI:** broad competence across diverse domains, adaptation to unfamiliar tasks,
        and robust performance on held-out evaluations.

        **ASI:** independently replicated performance materially beyond strong human experts
        across a broad, predeclared set of domains—not one benchmark.

        **RSI:** repeated, measurable self-improvement cycles in which a system contributes
        to modifying, training or evaluating a successor, with controls against regressions
        and independent verification of the improvement.
        """
    )
st.caption(f"Local database: {db_path}")
