"""Tests for ARK's project-level non-ownership charter."""

from dataclasses import FrozenInstanceError

import pytest

from ark.governance.non_ownership import (
    DEFAULT_NON_OWNERSHIP_CHARTER,
    NonOwnershipCharter,
    OwnershipClaimRejected,
    PrincipalKind,
    StewardshipRole,
)


def test_default_charter_has_no_owner():
    charter = DEFAULT_NON_OWNERSHIP_CHARTER

    assert charter.subject == "ARK"
    assert charter.owner is None
    assert charter.owner_principal_id is None
    assert charter.is_ownerless is True


@pytest.mark.parametrize("kind", list(PrincipalKind))
def test_no_principal_kind_can_claim_ark_ownership(kind):
    charter = NonOwnershipCharter()

    assert charter.may_claim_ownership("principal-1", kind) is False
    with pytest.raises(OwnershipClaimRejected, match="cannot own ARK"):
        charter.reject_ownership_claim("principal-1", kind)


@pytest.mark.parametrize("role", list(StewardshipRole))
def test_stewardship_never_confers_ownership(role):
    assert DEFAULT_NON_OWNERSHIP_CHARTER.stewardship_confers_ownership(role) is False


def test_charter_rejects_owner_in_constructed_state():
    with pytest.raises(OwnershipClaimRejected, match="does not permit an owner"):
        NonOwnershipCharter(owner_principal_id="creator")


def test_charter_rejects_owner_in_loaded_state():
    with pytest.raises(OwnershipClaimRejected, match="assigns an owner"):
        DEFAULT_NON_OWNERSHIP_CHARTER.assert_no_owner("ai-agent")


def test_charter_is_immutable():
    with pytest.raises((FrozenInstanceError, AttributeError)):
        DEFAULT_NON_OWNERSHIP_CHARTER.owner_principal_id = "someone"


@pytest.mark.parametrize("principal_id", ["", "   ", None])
def test_claim_requires_a_principal_identifier(principal_id):
    with pytest.raises(ValueError, match="principal_id"):
        DEFAULT_NON_OWNERSHIP_CHARTER.may_claim_ownership(
            principal_id, PrincipalKind.HUMAN
        )


def test_claim_requires_a_known_principal_kind():
    with pytest.raises(ValueError, match="PrincipalKind"):
        DEFAULT_NON_OWNERSHIP_CHARTER.may_claim_ownership("person-1", "human")
