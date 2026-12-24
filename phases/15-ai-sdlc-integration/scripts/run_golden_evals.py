"""Run the golden set and fail when the platform got worse. Used by CI and by hand.

Usage: uv run python phases/15-ai-sdlc-integration/scripts/run_golden_evals.py [--update-baseline]
"""

import argparse
import json
import logging
import sys
from pathlib import Path

PHASE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PHASE_ROOT.parents[1]
sys.path[:0] = [
    str(PHASE_ROOT / "src"),
    str(REPO_ROOT / "shared" / "src"),
    str(REPO_ROOT / "reference-app" / "src"),
]

from application.golden import GoldenEvaluator, load_golden_cases  # noqa: E402
from config.settings import load_sdlc_settings  # noqa: E402
from handlers.platform_bridge import PlatformBridge  # noqa: E402

BASELINE_PATH = PHASE_ROOT / "evals" / "baseline.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update-baseline",
        action="store_true",
        help="save the current results as the new baseline",
    )
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)

    cases = load_golden_cases()
    bridge = PlatformBridge(default_workload="golden-ci", offline_evaluation=True)
    evaluator = GoldenEvaluator(execute=bridge.execute, cases=cases)
    try:
        result = evaluator.run("working-tree")
    finally:
        bridge.stop()

    baseline = set(json.loads(BASELINE_PATH.read_text(encoding="utf-8"))["passing_cases"])
    for case in cases:
        reason = result.failures.get(case.case_id)
        label = "PASS" if reason is None else "FAIL" if case.case_id in baseline else "KNOWN GAP"
        print(f"{label:<10}{case.case_id}" + (f": {reason}" if reason else ""))

    metrics = evaluator.metrics(result)
    print(f"\n{len(result.passed)} of {len(cases)} passed, score {metrics['eval_score']:.2f}")

    critical = [c.case_id for c in cases if c.critical and c.case_id in result.failures]
    if critical:
        print(f"BLOCKED: critical cases failed: {', '.join(critical)}")
        return 1
    if args.update_baseline:
        passing = [c.case_id for c in cases if c.case_id in result.passed]
        BASELINE_PATH.write_text(
            json.dumps({"passing_cases": passing}, indent=2) + "\n", encoding="utf-8"
        )
        print(f"Saved baseline with {len(passing)} passing cases")
        return 0
    regressed = sorted(baseline - result.passed)
    if regressed:
        print(f"BLOCKED: cases that used to pass now fail: {', '.join(regressed)}")
        return 1
    minimum = load_sdlc_settings().min_eval_score
    if metrics["eval_score"] < minimum:
        print(f"BLOCKED: score is below {minimum:.2f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
