"""Deterministic Work Intake (triage) pipeline integrating ordering.py rules."""

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any

from application import ordering

VAGUE_ACCEPTANCE_MARKERS = ("fast", "user friendly", "robust", "looks good", "tbd", "improve")


class RegisterTamperedError(ValueError):
    """Raised when imported issue register hash diverges prior to readiness/prioritize/scope."""


@dataclass(frozen=True)
class TriageResult:
    """Consolidated result of import -> readiness -> prioritize -> scope."""

    register_sha256: str
    readiness_scores: dict[str, int]
    readiness_status: dict[str, str]
    ordered_rows: list[list[str]]
    corrections: list[str]
    repair_needed: bool
    repair_reasons: list[str]
    approved_scope: list[str]
    triage_plan_md: str


def hash_register(issues: list[dict[str, Any]]) -> str:
    """Compute canonical SHA-256 over the imported issue register."""
    canonical = json.dumps(issues, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def parse_plan_rows(text: str) -> list[list[str]]:
    """Extract markdown pipe-table data rows under '## Proposed order'."""
    match = re.search(r"(?ms)^## Proposed order[^\n]*\n(.*?)(?=^## |\Z)", text)
    if not match:
        return []
    rows: list[list[str]] = []
    for raw in match.group(1).splitlines():
        stripped = raw.strip()
        if not stripped.startswith("|"):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if not cells or all(set(c) <= {"-", ":"} for c in cells):
            continue
        if cells[0].lower() == "rank":
            continue
        rows.append(cells)
    return rows


def render_plan_markdown(rows: list[list[str]]) -> str:
    """Format a canonical triage plan document around '## Proposed order'."""
    lines = [
        "# Triage Plan",
        "",
        "## Proposed order",
        ordering.HEADER,
        "|" + "---|" * 6,
    ]
    for row in rows:
        lines.append("| " + " | ".join(c.strip() for c in row) + " |")
    lines.append("")
    lines.append("Status: Draft pending product-owner review")
    return "\n".join(lines) + "\n"


def score_issue_readiness(issue: dict[str, Any]) -> tuple[int, str, list[str]]:
    """Score one issue out of 100 by fixed deterministic criteria."""
    score = 0
    missing: list[str] = []

    if str(issue.get("title", "")).strip():
        score += 10
    else:
        missing.append("title")

    desc = str(issue.get("description", "")).strip()
    if len(desc) >= 15:
        score += 15
    else:
        missing.append("description")

    acc = str(issue.get("acceptance", "")).strip()
    acc_lower = acc.lower()
    vague = any(marker in acc_lower for marker in VAGUE_ACCEPTANCE_MARKERS)
    if acc and not vague:
        score += 30
    else:
        missing.append("testable acceptance criteria")

    if str(issue.get("scope", "")).strip():
        score += 15
    else:
        missing.append("scope")

    deps = issue.get("dependencies")
    if isinstance(deps, list):
        score += 10
    else:
        missing.append("dependencies")

    if str(issue.get("requester", "")).strip():
        score += 10
    else:
        missing.append("requester")

    open_q = issue.get("open_questions", [])
    if not open_q:
        score += 10
    else:
        missing.append("open questions resolved")

    has_testable_acc = "testable acceptance criteria" not in missing
    status = "Ready" if score >= 80 and has_testable_acc else "Needs detail"
    return score, status, missing


def check_remaining_gaps(
    rows: list[list[str]], ids: list[str], deps: dict[str, list[str]], status: dict[str, str]
) -> list[str]:
    """Identify content gaps code cannot fix (missing rows, unknown IDs, bad decision)."""
    gaps: list[str] = []
    if not rows:
        return ["Proposed order table is empty"]
    known = set(ids)
    seen: list[str] = []
    for row in rows:
        if len(row) < 6:
            gaps.append("Row has fewer than 6 columns")
            continue
        iid = ordering._id(row[1])
        dec = ordering._decision(row[2])
        if iid not in known:
            gaps.append(f"Unknown issue ID: {iid}")
        if dec not in ordering.TIER:
            gaps.append(f"Invalid decision for {iid}: {row[2]}")
        if not row[3].strip():
            gaps.append(f"Empty rationale ('Why') for {iid}")
        seen.append(iid)

    missing = [iid for iid in ids if iid not in seen]
    if missing:
        gaps.append(f"Missing register issues: {', '.join(missing)}")
    loop = ordering.cycles(deps, ids)
    for row in rows:
        if len(row) < 6:
            continue
        iid = ordering._id(row[1])
        dec = ordering._decision(row[2])
        if iid in loop and dec in ("start now", "next"):
            gaps.append(f"{iid} is in a cycle")
        if status.get(iid) != "Ready" and dec in ("start now", "next"):
            gaps.append(f"{iid} is not Ready")
    return gaps


class TriageService:
    """Runs import -> readiness -> prioritize (ordering.py) -> scope safely."""

    @staticmethod
    def run_triage(
        *,
        issues: list[dict[str, Any]],
        proposed_rows: list[list[str]],
        sre_followups: list[dict[str, Any]] | None = None,
        expected_register_sha256: str | None = None,
    ) -> TriageResult:
        merged = list(issues)
        for idx, item in enumerate(sre_followups or [], 1):
            merged.append(
                {
                    "id": item.get("id") or f"SRE-{idx:03d}",
                    "title": item.get("title", "SRE remediation follow-up"),
                    "description": item.get(
                        "description", "Incident follow-up item from SRE review"
                    ),
                    "acceptance": "",  # SRE follow-ups arrive without acceptance criteria
                    "scope": item.get("scope", "Platform operations"),
                    "dependencies": item.get("dependencies", []),
                    "requester": "sre-incident-review",
                    "open_questions": ["Define testable acceptance criteria for SRE remediation"],
                }
            )

        reg_hash = hash_register(merged)
        if expected_register_sha256 and expected_register_sha256 != reg_hash:
            raise RegisterTamperedError("REGISTER_TAMPERED: issue register changed after import")

        ids = [str(i["id"]) for i in merged]
        deps = {str(i["id"]): [str(d) for d in i.get("dependencies", [])] for i in merged}
        scores: dict[str, int] = {}
        statuses: dict[str, str] = {}
        for issue in merged:
            sc, st, _ = score_issue_readiness(issue)
            iid = str(issue["id"])
            scores[iid] = sc
            statuses[iid] = st

        draft_rows = proposed_rows or [
            [
                str(idx),
                iid,
                "Start now" if statuses[iid] == "Ready" else "Needs detail first",
                "Aligned to SLA backlog",
                ", ".join(deps[iid]) or "none",
                "-",
            ]
            for idx, iid in enumerate(ids, 1)
        ]
        # Append any SRE follow-ups missing from initial proposed_rows when running --sre-review
        draft_ids = {ordering._id(r[1]) for r in draft_rows if len(r) >= 2}
        for issue in merged:
            iid = str(issue["id"])
            if iid not in draft_ids and sre_followups:
                draft_rows.append(
                    [
                        str(len(draft_rows) + 1),
                        iid,
                        "Start now",
                        "SRE follow-up intake",
                        "none",
                        "-",
                    ]
                )

        source_doc = render_plan_markdown(draft_rows)
        ordered, notes = ordering.reorder(draft_rows, ids, statuses, deps)
        final_rows = ordered if ordered is not None else draft_rows
        final_doc = (
            ordering.apply(source_doc, final_rows, notes) if ordered is not None else source_doc
        )

        gaps = check_remaining_gaps(final_rows, ids, deps, statuses)
        approved = [
            ordering._id(r[1])
            for r in final_rows
            if len(r) >= 6
            and statuses.get(ordering._id(r[1])) == "Ready"
            and ordering._decision(r[2]) == "start now"
            and not gaps
        ]

        return TriageResult(
            register_sha256=reg_hash,
            readiness_scores=scores,
            readiness_status=statuses,
            ordered_rows=final_rows,
            corrections=list(dict.fromkeys(notes)),
            repair_needed=bool(gaps),
            repair_reasons=gaps,
            approved_scope=approved,
            triage_plan_md=final_doc,
        )
