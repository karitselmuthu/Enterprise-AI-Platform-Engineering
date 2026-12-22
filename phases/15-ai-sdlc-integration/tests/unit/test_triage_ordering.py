"""Unit tests for code-owned Work Intake ordering, readiness scoring, and settings."""

import random

import pytest
from application import ordering as O
from application.triage_service import RegisterTamperedError, TriageService
from config.settings import AiSdlcConfigError, load_sdlc_settings


@pytest.mark.unit
def test_settings_load_and_reject_invalid_eval_score() -> None:
    cfg = load_sdlc_settings(env_overrides={"SDLC_PORT": "8015", "SDLC_MIN_EVAL_SCORE": "0.75"})
    assert cfg.phase_name == "15-ai-sdlc-integration"
    assert cfg.port == 8015
    assert cfg.min_eval_score == 0.75
    with pytest.raises(AiSdlcConfigError):
        load_sdlc_settings(env_overrides={"SDLC_MIN_EVAL_SCORE": "1.5"})


@pytest.mark.unit
def test_ordering_guards_empty_table_and_unjudgeable_rows() -> None:
    assert O.reorder([], ["SHOP-1"], {"SHOP-1": "Ready"}, {"SHOP-1": []}) == (None, [])
    bad_rows = [["1", "UNKNOWN-99", "Start now", "why", "none", "-"]]
    assert O.reorder(bad_rows, ["SHOP-1"], {"SHOP-1": "Ready"}, {"SHOP-1": []}) == (None, [])


@pytest.mark.unit
def test_ordering_fixes_dependents_duplicates_cycles_and_urgency() -> None:
    ids = ["I-1", "I-2", "I-3", "C-1", "C-2"]
    status = {"I-1": "Ready", "I-2": "Ready", "I-3": "Needs detail", "C-1": "Ready", "C-2": "Ready"}
    deps = {"I-1": [], "I-2": ["I-1"], "I-3": [], "C-1": ["C-2"], "C-2": ["C-1"]}
    draft = [
        ["1", "I-2", "Start now", "dep above prereq", "I-1", "-"],
        ["2", "I-2", "Defer", "duplicate", "I-1", "-"],
        ["3", "I-1", "Next", "prereq", "none", "-"],
        ["4", "I-3", "Start now", "not ready", "none", "-"],
        ["5", "C-1", "Start now", "cycle a", "C-2", "-"],
        ["6", "C-2", "Next", "cycle b", "C-1", "-"],
    ]
    out, notes = O.reorder(draft, ids, status, deps)
    assert out is not None
    assert [r[1] for r in out].count("I-2") == 1
    by_id = {r[1]: r for r in out}
    assert int(by_id["I-1"][0]) < int(by_id["I-2"][0])
    assert by_id["I-2"][2] == "Next"  # inherited from I-1 (Next)
    assert by_id["I-3"][2] == "Needs detail first"
    assert by_id["C-1"][2] == "Needs detail first" and "Dependency cycle" in by_id["C-1"][5]
    assert by_id["C-2"][2] == "Needs detail first" and "Dependency cycle" in by_id["C-2"][5]
    assert any("duplicate" in n or "listed more than once" in n for n in notes)


@pytest.mark.unit
def test_random_registers_always_satisfy_ordering_invariants() -> None:
    rng = random.Random(15)
    for _ in range(300):
        n = rng.randint(1, 10)
        reg = [f"I-{k}" for k in range(n)]
        deps = {i: rng.sample(reg, rng.randint(0, min(2, n))) for i in reg}
        status = {i: rng.choice(["Ready", "Ready", "Needs detail", "Not ready"]) for i in reg}
        table = [
            [
                str(k + 1),
                i,
                rng.choice(["Start now", "Next", "Defer", "Needs detail first"]),
                "w",
                ",".join(deps[i]) or "none",
                "-",
            ]
            for k, i in enumerate(rng.sample(reg, n))
        ]
        out, _ = O.reorder(table, reg, status, deps)
        assert out is not None
        loop = O.cycles(deps, reg)
        pos = {r[1]: int(r[0]) for r in out}
        assert sorted(pos.values()) == list(range(1, n + 1))
        for r in out:
            i, dec = r[1], r[2]
            assert not (dec in ("Start now", "Next") and (status[i] != "Ready" or i in loop))
            for d in deps[i]:
                if d != i and not (i in loop and d in loop):
                    assert pos[d] < pos[i]


@pytest.mark.unit
def test_triage_register_tamper_detection() -> None:
    issue = [
        {
            "id": "SHOP-1",
            "title": "Guest checkout",
            "description": "Allow guest users to pay cleanly with card.",
            "acceptance": "Payment succeeds without account.",
            "scope": "Checkout",
            "dependencies": [],
            "requester": "PO",
        }
    ]
    res = TriageService.run_triage(issues=issue, proposed_rows=[])
    assert res.approved_scope == ["SHOP-1"]
    assert res.repair_needed is False
    with pytest.raises(RegisterTamperedError):
        TriageService.run_triage(
            issues=issue,
            proposed_rows=[],
            expected_register_sha256="0" * 64,
        )
