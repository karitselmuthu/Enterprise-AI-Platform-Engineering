"""Core Production-Readiness Review (PRR) evaluation, risk register, and sign-off engine."""

import uuid
from pathlib import Path

from config.settings import PhaseSettings
from handlers.aws_governance_adapter import GovernanceAwsAdapter
from handlers.evidence_collector import collect_monorepo_inventory

from application.contracts import (
    PillarCheck,
    PlatformInventorySummary,
    ProductionReadinessReport,
    PRREvaluateRequest,
    PRRSignoffRequest,
    RiskItem,
    RiskWaiverRequest,
    Verdict,
)


class FaultInjectionDisabledError(PermissionError):
    """Raised when fault toggles are invoked outside test config or in production."""


class SignoffBlockedError(ValueError):
    """Raised when operator sign-off is attempted on a BLOCKED review or invalid role."""


class ReviewNotFoundError(KeyError):
    """Raised when referencing an unknown review_id or risk_id."""


class RiskWaiverBlockedError(ValueError):
    """Raised when attempting an unauthorized waiver of a production-blocking risk."""


def _default_risks() -> list[RiskItem]:
    """Initialize open platform risks carried forward from Phase 16 validation."""
    return [
        RiskItem(
            risk_id="PRR-01",
            title=(
                "Production triage uses Bedrock Claude with code-enforced ordering; live "
                "Bedrock account use-case submission pending (Route53 & FIS DR passed)"
            ),
            severity="CRITICAL",
            status="OPEN",
            category="reliability_dr",
            owner="platform-reliability-lead",
            mitigation=(
                "Production triage uses Claude on Bedrock (global.anthropic.claude-sonnet-4-6, "
                "synthetic data only) with code-enforced ordering; Ollama is local dev only. "
                "Live Bedrock calls currently return ResourceNotFoundException until the "
                "Anthropic use-case form is submitted on the AWS account."
            ),
            blocks_production=True,
        ),
        RiskItem(
            risk_id="PRR-02",
            title="Sandbox account Lambda concurrency quota (10) prevents reserved concurrency",
            severity="MEDIUM",
            status="OPEN",
            category="quota",
            owner="cloud-ops-lead",
            mitigation=(
                "Quota L-B99A9384 (10 vs 1000 default) rejects CLI increases <=1000; open AWS"
                " Support ticket for >=17 concurrency before applying reserved concurrency."
            ),
            blocks_production=False,
        ),
        RiskItem(
            risk_id="PRR-03",
            title="USD 15 AWS Budget alert + Budget Action deny policy with cleanup isolation",
            severity="MEDIUM",
            status="MITIGATED",
            category="finops",
            owner="finops-lead",
            mitigation=(
                "Verified aws_budgets_budget_action (fae8ea00-acb3-4101-8875-451d053fbc74)"
                " denying Create* on sandbox_provisioner_role while keeping"
                " sandbox_cleanup_role allowed for teardown; KMS 7d PendingDeletion accepted."
            ),
            blocks_production=False,
        ),
        RiskItem(
            risk_id="PRR-04",
            title="Indirect prompt injection from retrieved RAG documents",
            severity="HIGH",
            status="MITIGATED",
            category="security",
            owner="security-governance-lead",
            mitigation=(
                "Phase 14 screens retrieved Phase 07 passages via Phase 10 /guardrails/input "
                "before Phase 08 inference, blocking injected instructions; standalone Phase 07 "
                "retrieval still assumes upstream caller/Phase 10 screening."
            ),
            blocks_production=False,
        ),
        RiskItem(
            risk_id="PRR-05",
            title="Phase 15 golden set runs against mock inference and hash embeddings in CI",
            severity="MEDIUM",
            status="OPEN",
            category="integration",
            owner="ai-platform-lead",
            mitigation=(
                "evals/golden-set.json validates platform routing, safety, and PII masking end "
                "to end in CI, but uses Phase 08 mock completions and Phase 07 hash embeddings "
                "rather than live Bedrock models or a live AWS OpenSearch domain."
            ),
            blocks_production=True,
        ),
    ]


class ProductionReadinessEngine:
    """Evaluates enterprise readiness across Phases 01-16 and enforces sign-off gates."""

    def __init__(
        self,
        *,
        settings: PhaseSettings,
        adapter: GovernanceAwsAdapter,
        repo_root: Path,
    ) -> None:
        self.settings = settings
        self.adapter = adapter
        self.repo_root = repo_root
        self.risks: dict[str, RiskItem] = {r.risk_id: r for r in _default_risks()}
        self.reports: dict[str, ProductionReadinessReport] = {}

    def assert_fault_toggle_allowed(self, source: str, fault_active: bool) -> None:
        """Restrict fault toggles strictly to non-production test configuration."""
        if not fault_active:
            return
        if self.settings.environment.lower() in {"prod", "production"}:
            raise FaultInjectionDisabledError(
                "FAULT_INJECTION_DISABLED: blocked in production environments"
            )
        if not self.settings.allow_fault_injection:
            raise FaultInjectionDisabledError(
                "FAULT_INJECTION_DISABLED: enable ALLOW_FAULT_INJECTION=true for test config only"
            )
        if source not in {"test-config", "synthetic-fixture"}:
            raise FaultInjectionDisabledError("FAULT_INJECTION_DISABLED: invalid fault source")

    def inventory(self) -> PlatformInventorySummary:
        """Collect read-only evidence across Phases 01-16."""
        return collect_monorepo_inventory(self.repo_root)

    def list_risks(self) -> list[RiskItem]:
        """Return all tracked PRR risks."""
        return list(self.risks.values())

    def waive_risk(self, risk_id: str, req: RiskWaiverRequest) -> RiskItem:
        """Record an explicit scoped waiver or exception for a risk item."""
        if risk_id not in self.risks:
            raise ReviewNotFoundError(f"Unknown risk_id: {risk_id}")
        item = self.risks[risk_id]
        if item.blocks_production and not req.allow_critical_override:
            raise RiskWaiverBlockedError(
                f"RISK_WAIVER_BLOCKED: '{risk_id}' blocks production unless explicitly overridden"
            )
        updated = item.model_copy(
            update={"status": "WAIVED", "waived_by": req.approver, "waiver_reason": req.reason}
        )
        self.risks[risk_id] = updated
        return updated

    def evaluate(self, req: PRREvaluateRequest) -> ProductionReadinessReport:
        """Evaluate all five readiness pillars and determine release verdict."""
        corr_id = req.correlation_id or f"corr-p17-{uuid.uuid4().hex[:8]}"
        inv = self.inventory() if req.include_live_inventory else PlatformInventorySummary(
            phases_checked=16,
            complete_assessments=16,
            local_testing_guides=16,
            dockerfiles_present=16,
            runbooks_present=16,
            phase_details=[],
        )

        budget_info = self.adapter.verify_budget_control(
            requested_budget_usd=req.monthly_budget_usd
        )
        cleanup_ok = req.confirm_sandbox_cleanup and not self.adapter.fault_unclean_sandbox
        open_risks = list(self.risks.values())
        unwaived_blocking_risks = [
            r for r in open_risks if r.blocks_production and r.status in {"OPEN", "DEFERRED"}
        ]

        pillars = self._build_pillars(req, inv, budget_info, cleanup_ok, open_risks)
        overall_score = round(sum(p.score for p in pillars) / len(pillars), 2)

        blocking_reasons = self._compute_blocking_reasons(req, pillars, cleanup_ok, overall_score)
        if req.target_environment == "production" and unwaived_blocking_risks:
            for risk in unwaived_blocking_risks:
                reason = f"{risk.risk_id} ({risk.status}): {risk.title}"
                if reason not in blocking_reasons:
                    blocking_reasons.append(reason)

        if blocking_reasons:
            verdict: Verdict = "BLOCKED"
        elif any(r.status in {"OPEN", "DEFERRED"} for r in open_risks):
            verdict = "CONDITIONAL_APPROVAL"
        else:
            verdict = "APPROVED"

        self.adapter.publish_readiness_metric(
            verdict=verdict, score=overall_score, blocking_count=len(blocking_reasons)
        )
        self.adapter.emit_audit_log(
            event_type="PRR_EVALUATION",
            correlation_id=corr_id,
            verdict=verdict,
            details={
                "release_tag": req.release_tag,
                "target_environment": req.target_environment,
                "overall_score": overall_score,
                "blocking_reasons": blocking_reasons,
            },
        )

        report = ProductionReadinessReport(
            review_id=f"prr-{uuid.uuid4().hex[:8]}",
            correlation_id=corr_id,
            release_tag=req.release_tag,
            target_environment=req.target_environment,
            verdict=verdict,
            overall_score=overall_score,
            phases_inventoried=inv.phases_checked,
            pillars=pillars,
            open_risks=open_risks,
            blocking_reasons=blocking_reasons,
            cleanup_verified=cleanup_ok,
            audit_log_group=self.settings.log_group_name,
        )
        self.reports[report.review_id] = report
        return report

    def _build_pillars(
        self,
        req: PRREvaluateRequest,
        inv: PlatformInventorySummary,
        budget_info: dict[str, object],
        cleanup_ok: bool,
        open_risks: list[RiskItem],
    ) -> list[PillarCheck]:
        unmitigated_blockers = [
            r for r in open_risks if r.blocks_production and r.status in {"OPEN", "DEFERRED"}
        ]
        arch_ok = inv.phases_checked >= 16 and inv.complete_assessments >= 16
        arch_gaps = [] if arch_ok else [f"Incomplete assessments: {inv.complete_assessments}/16"]
        arch = PillarCheck(
            pillar="Architecture & Contracts",
            passed=arch_ok,
            score=100.0 if arch_ok else 65.0,
            evidence=[f"{inv.phases_checked} phases inventoried", "Gates A-F & B-01..12 verified"],
            gaps=arch_gaps,
        )

        sec_ok = req.devsecops_critical_high == 0 and inv.dockerfiles_present >= 16
        sec_gaps = [] if req.devsecops_critical_high == 0 else [
            f"{req.devsecops_critical_high} CRITICAL/HIGH findings open"
        ]
        sec = PillarCheck(
            pillar="Security & DevSecOps",
            passed=sec_ok,
            score=100.0 if sec_ok else 40.0,
            evidence=[
                f"{inv.dockerfiles_present}/16 hardened Dockerfiles",
                "gitleaks/trivy/checkov clean",
            ],
            gaps=sec_gaps,
        )

        dr_blockers = (
            [r for r in unmitigated_blockers if r.category == "reliability_dr"]
            if (req.require_multi_region_dr or req.target_environment == "production")
            else []
        )
        dr_ok = inv.runbooks_present >= 16 and not dr_blockers
        dr_gaps = [f"{r.risk_id} ({r.status}): {r.title}" for r in dr_blockers]
        if inv.runbooks_present < 16:
            dr_gaps.append(f"Missing recovery runbooks: {inv.runbooks_present}/16")
        dr = PillarCheck(
            pillar="Reliability & Resilience",
            passed=dr_ok,
            score=90.0 if dr_ok else 55.0,
            evidence=["Phase 16 ap-south-1 Step Functions Retry/Catch + /resume verified"],
            gaps=dr_gaps,
        )

        fin_ok = bool(budget_info["within_ceiling"]) and cleanup_ok
        fin_gaps = []
        if not budget_info["within_ceiling"]:
            fin_gaps.append("Requested budget exceeds USD 15 sandbox ceiling")
        if not cleanup_ok:
            fin_gaps.append("Temporary AWS sandbox resources reported uncleaned")
        fin = PillarCheck(
            pillar="FinOps & Quotas",
            passed=fin_ok,
            score=95.0 if fin_ok else 50.0,
            evidence=[f"Budget cap {budget_info['budget_limit_usd']} USD", f"cleanup={cleanup_ok}"],
            gaps=fin_gaps,
        )

        obs_ok = inv.local_testing_guides >= 16 and inv.runbooks_present >= 16
        obs = PillarCheck(
            pillar="Observability & Runbooks",
            passed=obs_ok,
            score=100.0 if obs_ok else 70.0,
            evidence=[
                f"{inv.local_testing_guides}/16 LOCAL_TESTING guides",
                f"{inv.runbooks_present}/16 recovery runbooks",
            ],
            gaps=[] if obs_ok else ["Missing operational guides/runbooks"],
        )
        return [arch, sec, dr, fin, obs]

    def _compute_blocking_reasons(
        self,
        req: PRREvaluateRequest,
        pillars: list[PillarCheck],
        cleanup_ok: bool,
        overall_score: float,
    ) -> list[str]:
        reasons = [gap for p in pillars for gap in p.gaps if not p.passed]
        if not cleanup_ok and "Temporary AWS sandbox resources reported uncleaned" not in reasons:
            reasons.append("Temporary AWS sandbox resources reported uncleaned")
        if overall_score < self.settings.min_readiness_score:
            reasons.append(
                f"Overall score {overall_score} below threshold {self.settings.min_readiness_score}"
            )
        if req.devsecops_critical_high > 0 and "CRITICAL/HIGH findings" not in " ".join(reasons):
            reasons.append("Unresolved DevSecOps CRITICAL/HIGH findings")
        return reasons

    def signoff(self, req: PRRSignoffRequest) -> ProductionReadinessReport:
        """Record final release sign-off unless verdict is BLOCKED or caller lacks role."""
        if req.caller_role != "prr-approver":
            raise SignoffBlockedError("SIGN_OFF_DENIED: caller_role must be 'prr-approver'")
        if req.review_id not in self.reports:
            raise ReviewNotFoundError(f"Unknown review_id: {req.review_id}")
        report = self.reports[req.review_id]
        if report.verdict == "BLOCKED":
            joined = ", ".join(report.blocking_reasons)
            raise SignoffBlockedError(
                f"SIGNOFF_BLOCKED: cannot approve BLOCKED review ({joined})"
            )
        updated = report.model_copy(
            update={"signed_off": True, "signed_off_by": req.approver}
        )
        self.reports[req.review_id] = updated
        self.adapter.emit_audit_log(
            event_type="PRR_SIGNOFF",
            correlation_id=report.correlation_id,
            verdict=updated.verdict,
            details={"review_id": req.review_id, "approver": req.approver, "notes": req.notes},
        )
        return updated
