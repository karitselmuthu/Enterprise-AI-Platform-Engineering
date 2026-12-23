"""Read-only evidence collector scanning built Phases 01-16 artifacts safely."""

from pathlib import Path
from typing import Any

from application.contracts import PlatformInventorySummary


def collect_monorepo_inventory(repo_root: Path) -> PlatformInventorySummary:
    """Inspect Phases 01-16 readiness artifacts without modifying upstream layers."""
    phases_dir = repo_root / "phases"
    details: list[dict[str, Any]] = []
    complete_assessments = 0
    local_testing_guides = 0
    dockerfiles_present = 0
    runbooks_present = 0

    for phase_dir in sorted(phases_dir.iterdir()):
        if not phase_dir.is_dir():
            continue
        name = phase_dir.name
        if not name[:2].isdigit() or int(name[:2]) > 16:
            continue

        has_readme = (phase_dir / "README.md").is_file()
        has_local_testing = (phase_dir / "LOCAL_TESTING.md").is_file()
        has_dockerfile = (phase_dir / "Dockerfile").is_file()
        has_runbook = (phase_dir / "docs" / "recovery-runbook.md").is_file()
        assessment_path = phase_dir / "reports" / "phase-assessment.md"
        assessment_text = assessment_path.read_text("utf-8") if assessment_path.is_file() else ""
        assessment_ready = any(
            marker in assessment_text
            for marker in ("- [x]", "Local Validated", "PASSED")
        )

        complete_assessments += int(assessment_ready)
        local_testing_guides += int(has_local_testing)
        dockerfiles_present += int(has_dockerfile)
        runbooks_present += int(has_runbook)

        details.append(
            {
                "phase": name,
                "readme": has_readme,
                "local_testing": has_local_testing,
                "dockerfile": has_dockerfile,
                "runbook": has_runbook,
                "assessment_checked": assessment_ready,
            }
        )

    return PlatformInventorySummary(
        phases_checked=len(details),
        complete_assessments=complete_assessments,
        local_testing_guides=local_testing_guides,
        dockerfiles_present=dockerfiles_present,
        runbooks_present=runbooks_present,
        phase_details=details,
    )
