from ark.observatory.rsi_asi_atlas import (
    RISKS,
    SOURCES,
    get_problem,
    problems_for_phase,
    search_problems,
    validate_atlas,
)


def test_atlas_references_and_records_are_valid():
    assert len(RISKS) >= 25
    assert validate_atlas() == ()


def test_every_risk_has_mitigations_limitations_and_open_question():
    for item in RISKS.values():
        assert item.candidate_mitigations
        assert item.mitigation_limitations
        assert item.residual_question
        assert item.evaluation_experiment


def test_every_risk_source_resolves():
    assert SOURCES
    assert all(
        source_id in SOURCES
        for item in RISKS.values()
        for source_id in item.source_ids
    )


def test_phase_filter_includes_shared_risks():
    rsi = problems_for_phase("RSI")
    asi = problems_for_phase("ASI")
    both = problems_for_phase("BOTH")
    assert all(item.phase in {"RSI", "BOTH"} for item in rsi)
    assert all(item.phase in {"ASI", "BOTH"} for item in asi)
    assert len(both) == len(RISKS)
    assert any(item.phase == "BOTH" for item in rsi)
    assert any(item.phase == "BOTH" for item in asi)


def test_phase_filter_rejects_unknown_phase():
    try:
        problems_for_phase("AGI")
    except ValueError as exc:
        assert "RSI, ASI or BOTH" in str(exc)
    else:
        raise AssertionError("invalid phase must be rejected")


def test_search_covers_mitigations_and_failure_modes():
    assert get_problem("reward_hacking").risk_id == "reward_hacking"
    assert search_problems("reward loophole") == (get_problem("reward_hacking"),)
    assert get_problem("unknown_unknowns") in search_problems("unknown failure")


def test_out_of_scope_risks_do_not_claim_ark_components():
    assert all(
        not item.ark_components
        for item in RISKS.values()
        if item.ark_coverage == "out_of_scope"
    )
