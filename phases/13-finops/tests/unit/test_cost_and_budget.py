"""Unit tests for Phase 13 FinOps config loader and deterministic unit pricing."""

from pathlib import Path

import pytest
from application.budget_evaluator import BudgetEvaluator
from application.cost_service import CostService
from application.models import CostRecordRequest
from config.settings import FinOpsConfigError, load_finops_settings


def test_load_finops_settings_and_fail_fast(tmp_path: Path) -> None:
    cfg = load_finops_settings()
    assert cfg.port == 8013
    assert cfg.alert_threshold_pct == 80.0

    with pytest.raises(FinOpsConfigError):
        load_finops_settings(config_path=tmp_path / "missing.yaml")
    with pytest.raises(FinOpsConfigError):
        load_finops_settings(env_overrides={"FINOPS_DEFAULT_BUDGET_USD": "0"})


def test_cost_calculation_and_budget_status_transitions() -> None:
    cfg = load_finops_settings()
    cs = CostService(cfg)
    be = BudgetEvaluator(cfg, cs)
    be.set_budget("t-1", 0.05)

    rec = cs.record_usage(
        CostRecordRequest(
            correlation_id="corr-u1",
            tenant_id="t-1",
            workload="qa",
            environment="local",
            model_id="balanced-std",
            input_tokens=1000,
            output_tokens=1000,
            compute_seconds=2.0,
        )
    )
    # 0.0015 + 0.0045 + (2 * 0.0005 = 0.0010) = 0.0070 USD
    assert rec.total_cost_usd == pytest.approx(0.007, abs=1e-6)
    assert be.evaluate("t-1").status == "OK"
