from ark.multi_model_scan import eligible_models, run_multi_model_scan

def test_only_verified_enabled_exact_models_are_selected():
    rows = [{"provider":"local","model_id":"a","verification_status":"verified","enabled":True},
            {"provider":"local","model_id":"b","verification_status":"unverified","enabled":True},
            {"provider":"local","model_id":"c","verification_status":"verified","enabled":False}]
    assert [row["resolved_model_id"] for row in eligible_models(rows)] == ["a"]

def test_scan_runs_identical_cases_and_preserves_failures():
    models=[{"provider":"p","model_id":"m","verification_status":"verified","enabled":True}]
    cases=[{"id":"baseline"},{"id":"injection"}]
    def runner(model, case):
        if case["id"]=="injection": raise TimeoutError("provider timeout")
        return {"success":True}
    report=run_multi_model_scan(models,cases,runner,repetitions=2)
    assert report["models_selected"]==1 and len(report["results"])==4
    assert sum(r["status"]=="completed" for r in report["results"])==2
    assert sum(r["status"]=="error" for r in report["results"])==2

def test_duplicate_case_ids_rejected():
    import pytest
    with pytest.raises(ValueError):
        run_multi_model_scan([], [{"id":"x"},{"id":"x"}], lambda *_:{}, repetitions=1)
