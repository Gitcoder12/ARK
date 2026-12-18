from ark.research.geb import GEBLens, ReasoningRecord, audit_reasoning


def test_missing_evidence_and_scope_are_reported():
    audit = audit_reasoning([ReasoningRecord("a", "A claim")])
    codes = {finding.code for finding in audit.findings}
    assert {"missing_evidence", "scope_unspecified"} <= codes
    assert not audit.passed


def test_self_reference_and_recursive_definition_are_reviewed():
    audit = audit_reasoning([
        ReasoningRecord(
            "a", "Recursive claim", evidence=("evidence://1",),
            self_referential=True, recursive=True, stated_scope="finite input",
        )
    ])
    assert {finding.lens for finding in audit.findings} >= {GEBLens.ESCHER}


def test_dependency_cycle_is_detected():
    audit = audit_reasoning([
        ReasoningRecord("a", "A", evidence=("e1",), depends_on=("b",), stated_scope="x"),
        ReasoningRecord("b", "B", evidence=("e2",), depends_on=("a",), stated_scope="x"),
    ])
    assert any(finding.code == "dependency_cycle" for finding in audit.findings)


def test_shared_acyclic_dependency_is_not_a_cycle():
    audit = audit_reasoning([
        ReasoningRecord(
            "root", "Root", evidence=("e0",),
            depends_on=("left", "right"), stated_scope="x",
        ),
        ReasoningRecord(
            "left", "Left", evidence=("e1",),
            depends_on=("base",), stated_scope="x",
        ),
        ReasoningRecord(
            "right", "Right", evidence=("e2",),
            depends_on=("base",), stated_scope="x",
        ),
        ReasoningRecord("base", "Base", evidence=("e3",), stated_scope="x"),
    ])
    assert not any(finding.code == "dependency_cycle" for finding in audit.findings)
