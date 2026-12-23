"""Rollback manager restoring active candidate versions to previous known-good state."""

from application.contracts import PromotionRecord


class RollbackFailedError(RuntimeError):
    """Raised when rollback cannot restore a previous known-good version."""


class RollbackManager:
    """Handles explicit and automated rollbacks across promoted versions."""

    def rollback(
        self,
        *,
        active_version: str,
        version_history: list[str],
        candidate_id: str,
        target_version: str | None = None,
        reason: str = "Promotion rollback",
        simulate_failure: bool = False,
    ) -> PromotionRecord:
        """Restore active_version to prior known-good candidate or raise RollbackFailedError."""
        if simulate_failure:
            raise RollbackFailedError(
                f"ROLLBACK_FAILED: simulated failure restoring '{active_version}'"
            )

        candidates = [v for v in version_history if v != active_version]
        if target_version:
            if target_version not in version_history:
                raise RollbackFailedError(
                    f"ROLLBACK_FAILED: unknown target_version '{target_version}'"
                )
            restored = target_version
        else:
            if not candidates:
                raise RollbackFailedError(
                    f"ROLLBACK_FAILED: no previous known-good version before '{active_version}'"
                )
            restored = candidates[-1]

        return PromotionRecord(
            candidate_id=candidate_id,
            version_tag=restored,
            decision="ROLLED_BACK",
            active_version=restored,
            previous_version=active_version,
            rolled_back=True,
            reason_code=f"ROLLED_BACK:{reason[:48]}",
        )
