from ark.arsenal import MODES, Division, build_campaign, get_mode


def test_registry_has_seventeen_unique_modes():
    assert len(MODES) == 17
    assert len({mode.mode_id for mode in MODES}) == 17


def test_campaign_is_plan_only_and_deterministic():
    first = build_campaign("night-watch", seed=42)
    second = build_campaign("night-watch", seed=42)
    assert first == second
    assert first.execution == "plan_only"
    assert first.target_scope == "synthetic_fixtures_only"
    assert len(first.modes) == 17


def test_division_filter():
    plan = build_campaign("stress", divisions=(Division.ARMAGEDDON,))
    assert plan.modes
    assert all(mode.division is Division.ARMAGEDDON for mode in plan.modes)


def test_mode_lookup_is_case_insensitive():
    assert get_mode("a01").name == "Surface Mapper"


def test_invalid_campaign_inputs_fail_closed():
    import pytest

    with pytest.raises(ValueError):
        build_campaign("")
    with pytest.raises(ValueError):
        build_campaign("x", seed=-1)
    with pytest.raises(ValueError):
        build_campaign("x", divisions=("unknown",))
    with pytest.raises(ValueError):
        build_campaign("x", divisions=())
    with pytest.raises(ValueError):
        build_campaign("x", max_modes=0)
