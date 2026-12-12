"""Contract tests for the optional RepoForge integration."""

from ark.arsenal import Division, build_campaign
from ark.integrations.repoforge import CONTRACT_VERSION, to_repoforge_request


def test_campaign_serializes_to_stable_repoforge_contract():
    plan = build_campaign(
        "integration-smoke",
        seed=17,
        divisions=(Division.ARCHER, Division.ARMADA),
    )

    request = to_repoforge_request(plan)

    assert request["contract"] == "ark-repoforge"
    assert request["contract_version"] == CONTRACT_VERSION == "1.0"
    assert request["request_id"] == "integration-smoke"
    assert request["execution"] == "plan_only"
    assert request["scope"] == "synthetic_fixtures_only"
    assert request["seed"] == 17
    assert request["divisions"] == ["archer", "armada"]
    assert [mode["mode_id"] for mode in request["modes"]] == [
        mode.mode_id for mode in plan.modes
    ]


def test_contract_is_json_serializable():
    import json

    request = to_repoforge_request(build_campaign("json-smoke"))
    assert json.loads(json.dumps(request))["contract"] == "ark-repoforge"
