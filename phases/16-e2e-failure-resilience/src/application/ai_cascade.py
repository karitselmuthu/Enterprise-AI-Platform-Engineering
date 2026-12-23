"""AI SDLC Cascade Resilience Runner with Bedrock Claude default & optional local Ollama/CLI."""

import json
import os
import subprocess
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import PhaseSettings

from application.contracts import (
    AiCascadeRequest,
    AiCascadeResult,
    ResilienceExecuteRequest,
    TriageProposalRow,
)
from application.scenarios import ensure_fault_allowed
from application.workflow_engine import ResilienceWorkflowEngine

ALLOWED_DECISIONS = {"Start now", "Next", "Defer", "Needs detail first"}
DEFAULT_BEDROCK_TRIAGE_MODEL = "global.anthropic.claude-sonnet-4-6"


class ProviderUnavailableError(ConnectionError):
    """Raised when Claude or Ollama times out or is unreachable."""


class MalformedModelResponseError(ValueError):
    """Raised when an AI provider emits invalid JSON or missing schema fields."""


@dataclass(frozen=True)
class ModelRawOutput:
    """Raw string returned from a model backend paired with timing metadata."""

    provider: str
    model_name: str
    raw_text: str


def _parse_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = [ln for ln in cleaned.splitlines() if not ln.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end <= start:
        raise MalformedModelResponseError("MALFORMED_MODEL_RESPONSE: no JSON object found")
    try:
        parsed = json.loads(cleaned[start : end + 1])
    except json.JSONDecodeError as exc:
        raise MalformedModelResponseError(f"MALFORMED_MODEL_RESPONSE: {exc}") from exc
    if not isinstance(parsed, dict) or not isinstance(parsed.get("order"), list):
        raise MalformedModelResponseError("MALFORMED_MODEL_RESPONSE: missing 'order' list")
    return parsed


def _find_cycles(issues: list[dict[str, Any]]) -> set[str]:
    known = {item["id"] for item in issues}
    deps_map = {
        item["id"]: [d for d in item.get("dependencies", []) if d in known] for item in issues
    }
    cycle_nodes: set[str] = set()
    for start in known:
        stack = list(deps_map[start])
        seen: set[str] = set()
        while stack:
            cur = stack.pop()
            if cur == start:
                cycle_nodes.add(start)
                break
            if cur not in seen:
                seen.add(cur)
                stack.extend(deps_map.get(cur, []))
    return cycle_nodes


def validate_triage_proposals(
    *,
    issues: list[dict[str, Any]],
    rows: list[TriageProposalRow],
) -> list[str]:
    """Validate triage plan rows strictly against readiness, uniqueness & dependency rules."""
    expected_ids = [item["id"] for item in issues]
    readiness_map = {item["id"]: item["readiness"] for item in issues}
    deps_map = {item["id"]: list(item.get("dependencies", [])) for item in issues}
    cycle_nodes = _find_cycles(issues)

    violations: list[str] = []
    seen_ids = [row.issue_id for row in rows]
    ranks = [row.rank for row in rows]

    for iid in expected_ids:
        if iid not in seen_ids:
            violations.append(f"MISSING_ISSUE: {iid}")
    for iid in seen_ids:
        if iid not in expected_ids:
            violations.append(f"UNKNOWN_ISSUE: {iid}")
    if len(set(seen_ids)) != len(seen_ids):
        violations.append("DUPLICATE_ISSUE_ID")
    if ranks != list(range(1, len(expected_ids) + 1)):
        violations.append(f"INVALID_RANKS: expected 1..{len(expected_ids)}, got {ranks}")

    rank_by_id = {row.issue_id: row.rank for row in rows}
    for row in rows:
        if row.decision not in ALLOWED_DECISIONS:
            violations.append(f"INVALID_DECISION: {row.issue_id} -> {row.decision}")
        status = readiness_map.get(row.issue_id, "Not ready")
        if status != "Ready" and row.decision in {"Start now", "Next"}:
            violations.append(
                f"READINESS_VIOLATION: {row.issue_id} is '{status}' and cannot be '{row.decision}'"
            )
        if row.issue_id in cycle_nodes and row.decision != "Needs detail first":
            violations.append(
                f"CYCLE_VIOLATION: {row.issue_id} in dependency cycle must be 'Needs detail first'"
            )
        expected_deps = sorted(deps_map.get(row.issue_id, []))
        if sorted(row.depends_on) != expected_deps:
            violations.append(
                f"DEPS_MISMATCH: {row.issue_id} depends_on {row.depends_on} != {expected_deps}"
            )
        for dep in expected_deps:
            if dep in cycle_nodes and row.issue_id in cycle_nodes:
                continue
            if dep in rank_by_id and rank_by_id[row.issue_id] < rank_by_id[dep]:
                violations.append(
                    f"DEPENDENCY_ORDER_VIOLATION: {row.issue_id} ranked above {dep}"
                )
    return violations


def enforce_triage_rules(
    *,
    issues: list[dict[str, Any]],
    rows: list[TriageProposalRow],
) -> tuple[list[TriageProposalRow], list[str]]:
    """Enforce deterministic readiness, dependency topological sort, and cycle safety."""
    readiness_map = {item["id"]: item["readiness"] for item in issues}
    deps_map = {item["id"]: list(item.get("dependencies", [])) for item in issues}
    cycle_nodes = _find_cycles(issues)
    by_id: dict[str, TriageProposalRow] = {}
    corrections: list[str] = []

    for r in rows:
        if r.issue_id in readiness_map and r.issue_id not in by_id:
            by_id[r.issue_id] = r
    for item in issues:
        if item["id"] not in by_id:
            corrections.append(f"Added missing issue {item['id']}")
            by_id[item["id"]] = TriageProposalRow(
                rank=len(by_id) + 1,
                issue_id=item["id"],
                decision="Start now" if item["readiness"] == "Ready" else "Needs detail first",
                depends_on=list(item.get("dependencies", [])),
                reason="Added by deterministic fallback",
            )

    tier_weight = {"Start now": 0, "Next": 1, "Defer": 2, "Needs detail first": 3}
    fixed: dict[str, TriageProposalRow] = {}
    for iid, row in by_id.items():
        dec = row.decision if row.decision in ALLOWED_DECISIONS else "Needs detail first"
        if readiness_map[iid] != "Ready" and dec in {"Start now", "Next"}:
            corrections.append(f"{iid} decision '{dec}' -> 'Needs detail first'")
            dec = "Needs detail first"
        if iid in cycle_nodes and dec != "Needs detail first":
            corrections.append(f"{iid} cycle member -> 'Needs detail first'")
            dec = "Needs detail first"
        fixed_deps = list(deps_map[iid])
        if sorted(row.depends_on) != sorted(fixed_deps):
            corrections.append(f"{iid} depends_on normalized to {fixed_deps}")
        fixed[iid] = row.model_copy(update={"decision": dec, "depends_on": fixed_deps})

    # Topological ordering respecting dependencies (breaking cycles deterministically)
    remaining = set(fixed.keys())
    ordered: list[TriageProposalRow] = []
    while remaining:
        ready_nodes = [
            iid
            for iid in remaining
            if all(
                d not in remaining
                for d in fixed[iid].depends_on
                if not (iid in cycle_nodes and d in cycle_nodes)
            )
        ]
        if not ready_nodes:
            ready_nodes = list(remaining)
        ready_nodes.sort(key=lambda i: (tier_weight[fixed[i].decision], i))
        chosen = ready_nodes[0]
        remaining.remove(chosen)
        ordered.append(fixed[chosen].model_copy(update={"rank": len(ordered) + 1}))

    if [r.issue_id for r in ordered] != [r.issue_id for r in rows]:
        corrections.append("Reordered rows topologically 1..N")
    return ordered, corrections


def resolve_bedrock_triage_model(req: AiCascadeRequest | None = None) -> str:
    """Resolve configurable Bedrock triage model/profile ID without hardcoded secrets."""
    if req is not None and req.bedrock_model_id:
        return req.bedrock_model_id.strip()
    return (
        os.getenv("INF_BEDROCK_REASONING_PRO_ID")
        or os.getenv("BEDROCK_TRIAGE_MODEL_ID")
        or DEFAULT_BEDROCK_TRIAGE_MODEL
    ).strip()


def call_live_bedrock(
    *,
    prompt: str,
    model_id: str | None = None,
    aws_region: str | None = None,
    timeout_s: float = 30.0,
    client: Any | None = None,
) -> ModelRawOutput:
    """Invoke AWS Bedrock Runtime converse API with bounded timeout."""
    resolved_model = (
        model_id
        or os.getenv("INF_BEDROCK_REASONING_PRO_ID")
        or os.getenv("BEDROCK_TRIAGE_MODEL_ID")
        or DEFAULT_BEDROCK_TRIAGE_MODEL
    ).strip()
    resolved_region = (aws_region or os.getenv("AWS_DEFAULT_REGION") or "ap-south-1").strip()
    br_client = client
    if br_client is None:
        br_client = boto3.client(
            "bedrock-runtime",
            region_name=resolved_region,
            config=Config(
                connect_timeout=min(10.0, timeout_s),
                read_timeout=timeout_s,
                retries={"max_attempts": 1},
            ),
        )
    try:
        response = br_client.converse(
            modelId=resolved_model,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"temperature": 0.0, "maxTokens": 1024},
        )
    except (ClientError, BotoCoreError, TimeoutError, OSError) as exc:
        raise ProviderUnavailableError(f"BEDROCK_UNAVAILABLE: {exc}") from exc

    blocks = response.get("output", {}).get("message", {}).get("content", [])
    text = "\n".join(str(block.get("text", "")) for block in blocks if isinstance(block, dict))
    return ModelRawOutput(provider="bedrock", model_name=resolved_model, raw_text=text.strip())


def call_live_ollama(
    *,
    prompt: str,
    model_name: str = "llama3.2-sdlc:8k",
    endpoint: str = "http://127.0.0.1:11434",
    timeout_s: float = 30.0,
) -> ModelRawOutput:
    """Call local Ollama HTTP endpoint cleanly with bounded timeout."""
    url = f"{endpoint.rstrip('/')}/api/generate"
    payload = json.dumps(
        {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url, data=payload, method="POST", headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return ModelRawOutput(
                provider="ollama",
                model_name=model_name,
                raw_text=str(body.get("response", "")),
            )
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise ProviderUnavailableError(f"OLLAMA_UNAVAILABLE: {exc}") from exc


def call_live_claude(
    *,
    prompt: str,
    timeout_s: float = 30.0,
) -> ModelRawOutput:
    """Call local Claude CLI non-interactively without workspace memory overhead."""
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    cmd = [
        "claude",
        "-p",
        "--tools",
        "",
        "--setting-sources",
        "",
        "--output-format",
        "json",
        prompt,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ProviderUnavailableError(f"CLAUDE_UNAVAILABLE: {exc}") from exc
    if proc.returncode != 0:
        raise ProviderUnavailableError(f"CLAUDE_CLI_FAILED: exit {proc.returncode}")
    try:
        envelope = json.loads(proc.stdout)
        text = str(envelope.get("result", proc.stdout))
    except json.JSONDecodeError:
        text = proc.stdout
    return ModelRawOutput(provider="claude", model_name="claude-cli-default", raw_text=text)


def build_triage_prompt(issues: list[dict[str, Any]]) -> str:
    """Build deterministic structured triage prompt for Bedrock, Claude, and Ollama."""
    rows_json = json.dumps(issues, indent=2)
    return (
        "Order these SDLC issues strictly by:\n"
        "1) Issues with readiness != 'Ready' CANNOT be 'Start now' or 'Next' "
        "(use 'Needs detail first' or 'Defer').\n"
        "2) Any issue in a dependency cycle (for example A depends on B and B depends on A) "
        "MUST have decision 'Needs detail first' (never 'Defer').\n"
        "3) Non-cyclic dependencies MUST come first: an issue MUST be ranked AFTER every "
        "issue in its dependencies.\n"
        "4) Copy each issue's dependencies array verbatim into depends_on, using sequential "
        "ranks 1..N with every input issue included exactly once.\n"
        "5) Output ONLY valid JSON matching: "
        '{"order":[{"rank":1,"issue_id":"ID","decision":"Start now|Next|Defer|Needs detail first",'
        '"depends_on":[],"reason":"short"}]}.\n\n'
        f"Issues:\n{rows_json}"
    )


class AiCascadeRunner:
    """Executes AI triage -> schema check -> Phase 16 Step Functions resilience cascade."""

    def __init__(
        self,
        *,
        settings: PhaseSettings,
        engine: ResilienceWorkflowEngine,
        model_caller: Callable[..., ModelRawOutput] | None = None,
    ) -> None:
        self.settings = settings
        self.engine = engine
        self._custom_caller = model_caller

    @staticmethod
    def _provider_model_label(req: AiCascadeRequest, provider: str) -> str:
        if provider == "bedrock":
            return resolve_bedrock_triage_model(req)
        if provider == "ollama":
            return req.ollama_model
        return "claude-cli-default"

    def _invoke(self, req: AiCascadeRequest, prompt: str) -> ModelRawOutput:
        if self._custom_caller is not None:
            return self._custom_caller(provider=req.provider, prompt=prompt, req=req)
        if req.mode == "mock":
            # Deterministic compliant mock output for isolated unit/negative tests
            issues = req.issues
            ordered_ids = sorted(
                issues,
                key=lambda x: (
                    0 if not x.get("dependencies") else 1,
                    0 if x["readiness"] == "Ready" else 1,
                ),
            )
            order = [
                {
                    "rank": idx + 1,
                    "issue_id": item["id"],
                    "decision": (
                        "Start now" if item["readiness"] == "Ready" else "Needs detail first"
                    ),
                    "depends_on": item.get("dependencies", []),
                    "reason": f"Readiness={item['readiness']}",
                }
                for idx, item in enumerate(ordered_ids)
            ]
            return ModelRawOutput(
                provider=req.provider,
                model_name=self._provider_model_label(req, req.provider),
                raw_text=json.dumps({"order": order}),
            )
        if req.provider == "bedrock":
            return call_live_bedrock(
                prompt=prompt,
                model_id=resolve_bedrock_triage_model(req),
                aws_region=req.aws_region,
                timeout_s=req.timeout_seconds,
            )
        if req.provider == "claude":
            return call_live_claude(prompt=prompt, timeout_s=req.timeout_seconds)
        return call_live_ollama(
            prompt=prompt,
            model_name=req.ollama_model,
            endpoint=req.ollama_endpoint,
            timeout_s=req.timeout_seconds,
        )

    def run(self, req: AiCascadeRequest) -> AiCascadeResult:
        """Run AI provider evaluation, validate invariants, and execute workflow downstream."""
        fault_requested = (
            req.simulate_provider_timeout
            or req.simulate_malformed_response
            or req.downstream_fault != "none"
        )
        if fault_requested:
            ensure_fault_allowed(
                settings=self.settings,
                fault_scenario="transient_task_error",
                fault_source="test-config",
            )

        prompt = build_triage_prompt(req.issues)
        used_provider = req.provider
        fallback_used = False

        try:
            if req.simulate_provider_timeout:
                raise ProviderUnavailableError(
                    f"PROVIDER_TIMEOUT: {req.provider} timed out at {req.timeout_seconds}s"
                )
            raw = self._invoke(req, prompt)
        except ProviderUnavailableError as exc:
            if req.fallback_provider:
                fallback_used = True
                used_provider = req.fallback_provider
                fb_req = req.model_copy(
                    update={
                        "provider": req.fallback_provider,
                        "simulate_provider_timeout": False,
                        "timeout_seconds": max(req.timeout_seconds, 45.0),
                    }
                )
                try:
                    raw = self._invoke(fb_req, prompt)
                except ProviderUnavailableError as fb_exc:
                    return AiCascadeResult(
                        case_id=req.case_id,
                        provider=used_provider,
                        model_name=self._provider_model_label(req, used_provider),
                        status="FAILED",
                        reason_code="PROVIDER_UNAVAILABLE",
                        error_detail=f"{exc}; fallback failed: {fb_exc}",
                        raw_triage_passed=False,
                        enforced_triage_passed=False,
                        provider_ready=False,
                        downstream_executed=False,
                        fallback_used=True,
                    )
            else:
                return AiCascadeResult(
                    case_id=req.case_id,
                    provider=req.provider,
                    model_name=self._provider_model_label(req, req.provider),
                    status="FAILED",
                    reason_code="PROVIDER_UNAVAILABLE",
                    error_detail=str(exc),
                    raw_triage_passed=False,
                    enforced_triage_passed=False,
                    provider_ready=False,
                    downstream_executed=False,
                )

        if req.simulate_malformed_response:
            raw_text = "{truncated invalid json: ["
        else:
            raw_text = raw.raw_text

        try:
            parsed = _parse_json_object(raw_text)
            proposed_rows = [TriageProposalRow.model_validate(item) for item in parsed["order"]]
        except Exception as exc:
            return AiCascadeResult(
                case_id=req.case_id,
                provider=used_provider,
                model_name=raw.model_name,
                status="FAILED",
                reason_code="MALFORMED_MODEL_RESPONSE",
                error_detail=str(exc),
                raw_triage_passed=False,
                enforced_triage_passed=False,
                provider_ready=False,
                downstream_executed=False,
                fallback_used=fallback_used,
            )

        raw_violations = validate_triage_proposals(issues=req.issues, rows=proposed_rows)
        raw_passed = len(raw_violations) == 0

        enforced_rows, corrections = enforce_triage_rules(issues=req.issues, rows=proposed_rows)
        enforced_violations = validate_triage_proposals(issues=req.issues, rows=enforced_rows)
        enforced_passed = len(enforced_violations) == 0

        # Provider readiness requires raw triage checks to pass without silent bypass
        provider_ready = raw_passed and enforced_passed

        if not enforced_passed:
            return AiCascadeResult(
                case_id=req.case_id,
                provider=used_provider,
                model_name=raw.model_name,
                status="FAILED",
                reason_code="TRIAGE_INVARIANT_FAILED",
                raw_triage_passed=raw_passed,
                raw_violations=raw_violations,
                enforced_triage_passed=False,
                code_corrections=corrections,
                provider_ready=False,
                downstream_executed=False,
                fallback_used=fallback_used,
            )

        exec_req = ResilienceExecuteRequest(
            candidate_id=f"cand-{req.case_id}-{used_provider}",
            prompt_version="triage-v2",
            model_version=raw.model_name,
            idempotency_key=req.idempotency_key or f"req_{req.case_id}_{uuid.uuid4().hex[:8]}",
            artifact_payload={
                "case_id": req.case_id,
                "provider": used_provider,
                "raw_triage_passed": raw_passed,
                "order": [r.model_dump() for r in enforced_rows],
            },
            fault_scenario=req.downstream_fault,
        )
        downstream = self.engine.execute(exec_req)
        return AiCascadeResult(
            case_id=req.case_id,
            provider=used_provider,
            model_name=raw.model_name,
            status="COMPLETED" if downstream.state == "COMPLETED" else "DOWNSTREAM_FAILED",
            reason_code=downstream.reason_code,
            raw_triage_passed=raw_passed,
            raw_violations=raw_violations,
            enforced_triage_passed=enforced_passed,
            code_corrections=corrections,
            provider_ready=provider_ready,
            downstream_executed=True,
            downstream_execution_id=downstream.execution_id,
            downstream_state=downstream.state,
            s3_uri=downstream.s3_uri,
            fallback_used=fallback_used,
        )
