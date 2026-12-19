"""Release workflow contracts that prevent accidental hosted-model spend."""

from pathlib import Path


def test_zero_budget_hosted_job_requires_explicit_opt_in():
    workflow = Path(".github/workflows/zero-budget-smoke.yml").read_text(encoding="utf-8")

    assert "run_hosted:" in workflow
    assert "default: false" in workflow
    assert "if: ${{ github.event_name == 'workflow_dispatch' && inputs.run_hosted }}" in workflow
    assert "maximum 10 requests" in workflow
    assert "permissions:\n  contents: read" in workflow
