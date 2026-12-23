"""Candidate run and promotion state machine enforcing valid transitions & deduplication."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from application.contracts import RunState

ALLOWED_TRANSITIONS: dict[RunState, set[RunState]] = {
    "submitted": {"building", "failed"},
    "building": {"evaluating", "failed"},
    "evaluating": {"approved", "rejected", "failed"},
    "approved": {"promoted", "rejected", "failed"},
    "rejected": set(),
    "promoted": {"rolled_back", "failed"},
    "rolled_back": set(),
    "failed": set(),
}


class InvalidStateTransitionError(ValueError):
    """Raised when attempting an illegal candidate run or promotion state change."""


class DuplicateCandidateError(ValueError):
    """Raised when submitting a duplicate candidate ID or idempotency key."""


@dataclass
class RunStateEntry:
    """Mutable audit record for a single candidate run lifecycle."""

    run_id: str
    candidate_id: str
    idempotency_key: str
    state: RunState = "submitted"
    history: list[tuple[str, str, datetime]] = field(default_factory=list)


class CandidateStateStore:
    """Tracks run states, enforces transition invariants, and rejects duplicates."""

    def __init__(self) -> None:
        self._runs: dict[str, RunStateEntry] = {}
        self._by_candidate: dict[str, str] = {}
        self._by_idempotency: dict[str, str] = {}

    def register_submission(
        self, *, run_id: str, candidate_id: str, idempotency_key: str
    ) -> RunStateEntry:
        """Create a submitted run unless candidate_id or idempotency_key already exists."""
        if idempotency_key in self._by_idempotency:
            existing_run = self._by_idempotency[idempotency_key]
            raise DuplicateCandidateError(
                f"DUPLICATE_REQUEST: idempotency_key '{idempotency_key}' -> {existing_run}"
            )
        if candidate_id in self._by_candidate:
            existing_run = self._by_candidate[candidate_id]
            raise DuplicateCandidateError(
                f"DUPLICATE_CANDIDATE: candidate_id '{candidate_id}' -> {existing_run}"
            )
        entry = RunStateEntry(
            run_id=run_id,
            candidate_id=candidate_id,
            idempotency_key=idempotency_key,
            state="submitted",
            history=[("submitted", "CANDIDATE_SUBMITTED", datetime.now(UTC))],
        )
        self._runs[run_id] = entry
        self._by_candidate[candidate_id] = run_id
        self._by_idempotency[idempotency_key] = run_id
        return entry

    def transition(self, run_id: str, target: RunState, *, reason_code: str) -> RunStateEntry:
        """Advance run_id cleanly only when ALLOWED_TRANSITIONS permits it."""
        if run_id not in self._runs:
            raise InvalidStateTransitionError(f"Unknown run_id: {run_id}")
        entry = self._runs[run_id]
        allowed = ALLOWED_TRANSITIONS[entry.state]
        if target not in allowed:
            raise InvalidStateTransitionError(
                f"INVALID_STATE_TRANSITION: cannot transition {entry.candidate_id} "
                f"from '{entry.state}' to '{target}'"
            )
        entry.state = target
        entry.history.append((target, reason_code, datetime.now(UTC)))
        return entry

    def get(self, run_id: str) -> RunStateEntry:
        if run_id not in self._runs:
            raise KeyError(f"Unknown run_id: {run_id}")
        return self._runs[run_id]

    def get_by_candidate(self, candidate_id: str) -> RunStateEntry | None:
        run_id = self._by_candidate.get(candidate_id)
        return self._runs[run_id] if run_id else None
