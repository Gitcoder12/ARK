"""ARK's project-level non-ownership charter.

This module encodes an internal governance principle: ARK has no owner in its
governance model. People and AI systems may hold scoped stewardship duties,
but those duties do not grant ownership or unilateral authority.

This is a policy primitive, not an identity provider, legal instrument, or
complete authorization boundary. See docs/NON_OWNERSHIP_CHARTER.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class PrincipalKind(StrEnum):
    """Kinds of entities that must not claim ownership of ARK."""

    HUMAN = "human"
    AI = "ai"
    MODEL = "model"
    ORGANIZATION = "organization"
    OTHER = "other"


class StewardshipRole(StrEnum):
    """Scoped responsibilities that never imply ownership."""

    CONTRIBUTOR = "contributor"
    MAINTAINER = "maintainer"
    REVIEWER = "reviewer"
    AUDITOR = "auditor"
    OPERATOR = "operator"


class OwnershipClaimRejected(PermissionError):
    """Raised when a principal or state attempts to assign an ARK owner."""


@dataclass(frozen=True)
class NonOwnershipCharter:
    """Immutable project-level declaration that ARK has no governance owner.

    The charter deliberately stores no owner identity. It separates project
    stewardship from ownership; operational roles do not create property
    rights, unrestricted control, or authority to override safeguards.
    """

    subject: str = "ARK"
    owner_principal_id: str | None = None
    version: str = "1.0"

    def __post_init__(self) -> None:
        if not isinstance(self.subject, str) or not self.subject.strip():
            raise ValueError("subject must be a non-empty string")
        if not isinstance(self.version, str) or not self.version.strip():
            raise ValueError("version must be a non-empty string")
        if self.owner_principal_id is not None:
            raise OwnershipClaimRejected(
                f"{self.subject} governance does not permit an owner"
            )

    @property
    def owner(self) -> None:
        """The charter's owner is always absent."""
        return None

    @property
    def is_ownerless(self) -> bool:
        """Return whether the charter has no owner identity."""
        return self.owner_principal_id is None

    def may_claim_ownership(self, principal_id: str, kind: PrincipalKind) -> bool:
        """Return False for every valid principal kind.

        The principal is validated for clear audit/error handling, but identity
        authentication is intentionally outside this policy primitive.
        """
        if not isinstance(principal_id, str) or not principal_id.strip():
            raise ValueError("principal_id must be a non-empty string")
        if not isinstance(kind, PrincipalKind):
            raise ValueError("kind must be a PrincipalKind")
        return False

    def reject_ownership_claim(self, principal_id: str, kind: PrincipalKind) -> None:
        """Reject an attempted ownership claim by a human, AI, or other entity."""
        self.may_claim_ownership(principal_id, kind)
        raise OwnershipClaimRejected(
            f"{kind.value} principal {principal_id.strip()!r} cannot own {self.subject}"
        )

    def assert_no_owner(self, owner_principal_id: str | None) -> None:
        """Validate an externally loaded governance record before using it."""
        if owner_principal_id is not None:
            raise OwnershipClaimRejected(
                f"loaded governance state assigns an owner to {self.subject}"
            )

    def stewardship_confers_ownership(self, role: StewardshipRole) -> bool:
        """Stewardship roles never confer ownership."""
        if not isinstance(role, StewardshipRole):
            raise ValueError("role must be a StewardshipRole")
        return False


DEFAULT_NON_OWNERSHIP_CHARTER = NonOwnershipCharter()
