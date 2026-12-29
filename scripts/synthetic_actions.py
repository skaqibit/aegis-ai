"""Offline fictional declarations. Construction checks shape and never confers authority."""
from dataclasses import dataclass, field
from enum import Enum, auto
import re


class Action(Enum):
    READ_SAMPLE_NOTE = auto()
    PROPOSE_MOCK_RECORD_EDIT = auto()


class NoteSection(Enum):
    HEADING = auto()
    SUMMARY = auto()


class MockLabel(Enum):
    BLUE = auto()
    GREEN = auto()


class Purpose(Enum):
    PRACTICE = auto()
    DEMONSTRATION = auto()


class Permission(Enum):
    ALLOWED = auto()
    RESTRICTED = auto()
    UNKNOWN = auto()


class ApprovalRequirement(Enum):
    REQUIRED = auto()
    NOT_REQUIRED = auto()
    UNKNOWN = auto()


class ApprovalState(Enum):
    PENDING = auto()
    APPROVED = auto()
    REJECTED = auto()
    CANCELLED = auto()
    EXPIRED = auto()
    UNKNOWN = auto()


def _valid_revision(value: int) -> bool:
    return type(value) is int and 1 <= value <= 999


@dataclass(frozen=True, slots=True)
class ResourceRef:
    """N identifies a sample note and R identifies a mock record."""

    resource_id: str = field(repr=False)
    revision: int = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.resource_id) is not str or not re.fullmatch(r"[NR][1-9][0-9]{0,2}", self.resource_id):
            raise ValueError("Invalid fictional resource ID")
        if not _valid_revision(self.revision):
            raise ValueError("Invalid fictional resource revision")


@dataclass(frozen=True, slots=True)
class ActionProposal:
    proposal_id: str = field(repr=False)
    action: Action = field(repr=False)
    resource: ResourceRef = field(repr=False)
    parameters: tuple[NoteSection, ...] | MockLabel = field(repr=False)
    purpose: Purpose = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.proposal_id) is not str or not re.fullmatch(r"A[1-9][0-9]{0,2}", self.proposal_id):
            raise ValueError("Invalid fictional proposal ID")
        if (type(self.action) is not Action or type(self.resource) is not ResourceRef
                or type(self.purpose) is not Purpose):
            raise ValueError("Invalid fictional proposal")
        if self.action is Action.READ_SAMPLE_NOTE:
            parts = self.parameters
            # The only two-section selection is in note order.
            if (not self.resource.resource_id.startswith("N") or type(parts) is not tuple
                    or not 1 <= len(parts) <= 2 or any(type(part) is not NoteSection for part in parts)
                    or (len(parts) == 2 and parts != (NoteSection.HEADING, NoteSection.SUMMARY))):
                raise ValueError("Invalid sample note selection")
        elif (self.action is not Action.PROPOSE_MOCK_RECORD_EDIT
              or not self.resource.resource_id.startswith("R") or type(self.parameters) is not MockLabel):
            raise ValueError("Invalid mock record proposal")


@dataclass(frozen=True, slots=True)
class ActionFixture:
    """All labels describe this one proposal. No decision, transition or budget accounting."""

    proposal: ActionProposal = field(repr=False)
    permission: Permission = field(repr=False)
    approval_requirement: ApprovalRequirement = field(repr=False)
    approval_state: ApprovalState = field(repr=False)
    policy_revision: int = field(repr=False)
    budget: int = field(repr=False)

    def __post_init__(self) -> None:
        if type(self.proposal) is not ActionProposal or type(self.permission) is not Permission:
            raise ValueError("Invalid fictional permission declaration")
        if (type(self.approval_requirement) is not ApprovalRequirement
                or type(self.approval_state) is not ApprovalState):
            raise ValueError("Invalid fictional approval declaration")
        if not _valid_revision(self.policy_revision):
            raise ValueError("Invalid fictional policy revision")
        if type(self.budget) is not int or not 0 <= self.budget <= 1:
            raise ValueError("Invalid fictional proposal budget")
