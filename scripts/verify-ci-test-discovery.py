"""Verify pytest discovers all deterministic test files and categories across every phase."""

from __future__ import annotations

import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_ALL_PHASES = {
    "unit",
    "integration",
    "negative",
    "edge_cases",
    "failure_injection",
    "failover",
    "recovery",
}
FORBIDDEN_LEGACY_DIRS = {"edge_case", "edge-case", "failure-injection"}


def _collect_nodeids(cmd: list[str], extra_pythonpath: str) -> list[str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = extra_pythonpath
    proc = subprocess.run(
        cmd,
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    nodeids: list[str] = []
    for line in proc.stdout.splitlines():
        stripped = line.strip()
        if "::" in stripped and stripped.startswith(
            ("phases/", "shared/", "reference-app/", "tests/")
        ):
            nodeids.append(stripped)
    return nodeids


def main() -> int:
    failures: list[str] = []
    phase_dirs = sorted(p for p in (ROOT / "phases").iterdir() if p.is_dir())

    print("=== Deterministic Test Discovery & Category Report ===")
    for phase_dir in phase_dirs:
        rel_phase = phase_dir.relative_to(ROOT).as_posix()
        tests_root = phase_dir / "tests"
        for child in tests_root.iterdir():
            if child.is_dir() and child.name in FORBIDDEN_LEGACY_DIRS:
                failures.append(
                    f"{rel_phase}: legacy non-standard test folder exists: {child.name}"
                )

        py_files = sorted(
            p for p in tests_root.rglob("test_*.py") if "__pycache__" not in p.parts
        )
        pythonpath = f"{ROOT / 'shared/src'}:{ROOT / 'reference-app/src'}:{phase_dir / 'src'}"

        det_nodes = _collect_nodeids(
            [
                sys.executable,
                "-m",
                "pytest",
                f"{rel_phase}/tests",
                "-m",
                "not aws_sandbox",
                "-q",
                "--collect-only",
            ],
            pythonpath,
        )
        all_nodes = _collect_nodeids(
            [sys.executable, "-m", "pytest", f"{rel_phase}/tests", "-q", "--collect-only"],
            pythonpath,
        )
        deselected = len(all_nodes) - len(det_nodes)

        by_cat: dict[str, int] = defaultdict(int)
        by_file: dict[str, int] = defaultdict(int)
        for node in det_nodes:
            rel_node = node.split("::", 1)[0]
            by_file[rel_node] += 1
            parts = Path(rel_node).parts
            # phases/<phase>/tests/<category>/...
            if len(parts) >= 4:
                by_cat[parts[3]] += 1

        aws_only_files = {node.split("::", 1)[0] for node in all_nodes} - set(by_file)
        for py_file in py_files:
            rel_file = py_file.relative_to(ROOT).as_posix()
            if by_file.get(rel_file, 0) == 0 and rel_file not in aws_only_files:
                failures.append(f"{rel_phase}: test file collected 0 tests: {rel_file}")

        expected = set(REQUIRED_ALL_PHASES)
        if phase_dir.name == "11-observability-agentops":
            expected.add("evaluation")
        if phase_dir.name != "02-compute-runtime":
            expected.update({"performance", "security"})

        missing_cats = sorted(cat for cat in expected if by_cat.get(cat, 0) == 0)
        if missing_cats:
            cats = ", ".join(missing_cats)
            failures.append(
                f"{rel_phase}: expected test categories collected 0 tests: {cats}"
            )

        summary = ", ".join(f"{k}={v}" for k, v in sorted(by_cat.items()))
        print(
            f"- {phase_dir.name}: total={len(det_nodes)} "
            f"(aws_sandbox_deselected={deselected}) [{summary}]"
        )

    if failures:
        print("\nDISCOVERY ERRORS:", file=sys.stderr)
        for err in failures:
            print(f"  * {err}", file=sys.stderr)
        return 1

    print("All phase test categories verified cleanly.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
