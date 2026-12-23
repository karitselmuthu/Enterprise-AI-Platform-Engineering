"""AWS Lambda entrypoint handling API Gateway HTTP API v2 and Step Functions tasks."""

import hashlib
import json
import os
import time
import uuid
from datetime import UTC, datetime
from typing import Any

import boto3
from botocore.exceptions import ClientError


class TransientTaskError(RuntimeError):
    """Retryable Step Functions task failure."""


class AccessDeniedError(PermissionError):
    """Non-retryable IAM/role failure."""


class InterruptedExecutionError(RuntimeError):
    """Intentional mid-workflow interruption after checkpoint save."""


class StorageUnavailableError(ConnectionError):
    """S3 artifact write failure caught by Step Functions Catch."""


def _table_name() -> str:
    return os.environ["RESILIENCE_DDB_TABLE"]


def _bucket_name() -> str:
    return os.environ["RESILIENCE_S3_BUCKET"]


def _sfn_arn() -> str:
    return os.environ.get("RESILIENCE_SFN_ARN", "")


def _allow_faults() -> bool:
    return os.environ.get("ALLOW_FAULT_INJECTION", "false").lower() == "true"


def _payload_sha(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _response(status: int, body: dict[str, Any], correlation_id: str = "") -> dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    if correlation_id:
        headers["X-Correlation-ID"] = correlation_id
    return {"statusCode": status, "headers": headers, "body": json.dumps(body, default=str)}


def _emit_cw_log(payload: dict[str, Any]) -> None:
    sanitized = {k: v for k, v in payload.items() if k.lower() not in {"token", "secret"}}
    print(json.dumps({"timestamp": datetime.now(UTC).isoformat(), **sanitized}, sort_keys=True))


def _ddb_get(ddb: Any, idempotency_key: str) -> dict[str, Any] | None:
    res = ddb.get_item(TableName=_table_name(), Key={"idempotency_key": {"S": idempotency_key}})
    item = res.get("Item")
    if not item:
        return None
    return json.loads(item["record_json"]["S"])


def _ddb_put(ddb: Any, record: dict[str, Any], *, conditional: bool = False) -> None:
    kwargs: dict[str, Any] = {
        "TableName": _table_name(),
        "Item": {
            "idempotency_key": {"S": record["idempotency_key"]},
            "execution_id": {"S": record["execution_id"]},
            "candidate_id": {"S": record["candidate_id"]},
            "state": {"S": record["state"]},
            "payload_sha256": {"S": record["payload_sha256"]},
            "correlation_id": {"S": record["correlation_id"]},
            "reason_code": {"S": str(record.get("reason_code", "UNKNOWN"))},
            "record_json": {"S": json.dumps(record, sort_keys=True)},
            "expires_at": {"N": str(int(time.time()) + 7 * 86400)},
        },
    }
    if conditional:
        kwargs["ConditionExpression"] = "attribute_not_exists(idempotency_key)"
    ddb.put_item(**kwargs)


def _find_by_execution_id(ddb: Any, execution_id: str) -> dict[str, Any] | None:
    resp = ddb.scan(
        TableName=_table_name(),
        FilterExpression="execution_id = :eid",
        ExpressionAttributeValues={":eid": {"S": execution_id}},
    )
    items = resp.get("Items", [])
    if not items:
        return None
    return json.loads(items[0]["record_json"]["S"])


def _handle_validate_reserve(event: dict[str, Any], ddb: Any) -> dict[str, Any]:
    fault = event.get("fault_scenario", "none")
    if fault == "denied_access" or event.get("caller_role") == "unauthorized-caller":
        raise AccessDeniedError("ACCESS_DENIED: caller lacks release execution role")
    record = _ddb_get(ddb, event["idempotency_key"])
    if record is None:
        raise RuntimeError(f"Missing reserved DynamoDB record for {event['idempotency_key']}")
    if not event.get("resumed"):
        record["state"] = "VALIDATING"
        record["step_transitions"].append("ValidateAndReserve")
        _ddb_put(ddb, record)
    _emit_cw_log(
        {
            "step": "ValidateAndReserve",
            "execution_id": event["execution_id"],
            "correlation_id": event["correlation_id"],
            "state": record["state"],
        }
    )
    return {"validated": True, "resumed": bool(event.get("resumed", False))}


def _handle_execute_task(event: dict[str, Any], ddb: Any) -> dict[str, Any]:
    record = _ddb_get(ddb, event["idempotency_key"])
    assert record is not None
    if event.get("resumed") and record.get("checkpoint", {}).get("task_completed"):
        record["step_transitions"].append("ExecutePipelineTask(skipped_checkpoint)")
        _ddb_put(ddb, record)
        return {"build_id": record["checkpoint"]["build_id"], "skipped_on_resume": True}

    record["attempts"] = int(record.get("attempts", 0)) + 1
    attempt = record["attempts"]
    fault = event.get("fault_scenario", "none")
    fail_attempts = int((event.get("fault_config") or {}).get("fail_attempts", 1))
    record["state"] = "EXECUTING"
    record["step_transitions"].append(f"ExecutePipelineTask(attempt={attempt})")

    if fault == "transient_task_error" and attempt <= fail_attempts:
        record["attempt_history"].append({"attempt": attempt, "status": "TRANSIENT_ERROR"})
        record["last_error"] = "TransientTaskError"
        _ddb_put(ddb, record)
        _emit_cw_log(
            {"step": "ExecutePipelineTask", "attempt": attempt, "error": "TransientTaskError"}
        )
        raise TransientTaskError(f"Transient failure on attempt {attempt}")

    if fault == "exhausted_retries":
        record["attempt_history"].append({"attempt": attempt, "status": "TRANSIENT_ERROR"})
        record["last_error"] = "TransientTaskError"
        _ddb_put(ddb, record)
        _emit_cw_log(
            {"step": "ExecutePipelineTask", "attempt": attempt, "error": "TransientTaskError"}
        )
        raise TransientTaskError(f"Persistent transient failure on attempt {attempt}")

    build_id = f"cb-p16-{uuid.uuid4().hex[:8]}"
    record["side_effect_count"] = int(record.get("side_effect_count", 0)) + 1
    record["attempt_history"].append({"attempt": attempt, "status": "SUCCEEDED"})
    if attempt > 1:
        record["recovered_via_retry"] = True
    record["checkpoint"] = {
        "task_completed": True,
        "build_id": build_id,
        "completed_steps": ["ValidateAndReserve", "ExecutePipelineTask"],
        "next_step": "PersistArtifactToS3",
    }
    _ddb_put(ddb, record)

    if fault == "interrupted_execution":
        raise InterruptedExecutionError("Execution interrupted after task checkpoint persisted")

    return {"build_id": build_id, "attempt": attempt, "skipped_on_resume": False}


def _handle_persist_artifact(event: dict[str, Any], ddb: Any, s3: Any) -> dict[str, Any]:
    fault = event.get("fault_scenario", "none")
    if fault == "artifact_storage_failure":
        raise StorageUnavailableError("ARTIFACT_STORAGE_FAILURE: injected S3 outage")
    if fault == "denied_access":
        raise AccessDeniedError("ACCESS_DENIED: S3 PutObject denied")

    record = _ddb_get(ddb, event["idempotency_key"])
    assert record is not None
    key = f"phase16/{event['candidate_id']}/{event['execution_id']}/manifest.json"
    body = json.dumps(
        {
            "execution_id": event["execution_id"],
            "candidate_id": event["candidate_id"],
            "prompt_version": event["prompt_version"],
            "model_version": event["model_version"],
            "build_id": event["task_result"]["build_id"],
            "artifact_payload": event.get("artifact_payload", {}),
        },
        sort_keys=True,
    ).encode("utf-8")
    digest = hashlib.sha256(body).hexdigest()
    s3.put_object(
        Bucket=_bucket_name(),
        Key=key,
        Body=body,
        ContentType="application/json",
        Metadata={"sha256": digest},
    )
    uri = f"s3://{_bucket_name()}/{key}"
    record["state"] = "PERSISTING_ARTIFACT"
    record["artifact_written"] = True
    record["s3_uri"] = uri
    record["artifact_sha256"] = digest
    record["step_transitions"].append("PersistArtifactToS3")
    _ddb_put(ddb, record)
    _emit_cw_log({"step": "PersistArtifactToS3", "s3_uri": uri, "sha256": digest})
    return {"s3_uri": uri, "artifact_sha256": digest}


def _handle_terminal(event: dict[str, Any], ddb: Any, action: str) -> dict[str, Any]:
    record = _ddb_get(ddb, event["idempotency_key"])
    assert record is not None
    if action == "record_state":
        record["state"] = "COMPLETED"
        record["reason_code"] = "EXECUTION_COMPLETED"
        if event.get("task_result", {}).get("skipped_on_resume"):
            record["resumed_from_checkpoint"] = True
    elif action == "record_interrupted":
        record["state"] = "INTERRUPTED"
        record["reason_code"] = "EXECUTION_INTERRUPTED"
        record["last_error"] = "InterruptedExecutionError"
    elif action == "compensate_fail":
        reason = event.get("reason_code") or "ARTIFACT_STORAGE_FAILURE"
        record["state"] = "FAILED"
        record["reason_code"] = reason
        record["compensation_executed"] = True
        record["last_error"] = reason
    elif action == "handle_denied":
        record["state"] = "FAILED"
        record["reason_code"] = "ACCESS_DENIED"
        record["last_error"] = "AccessDeniedError"
    record["step_transitions"].append(action)
    _ddb_put(ddb, record)
    _emit_cw_log({"step": action, "execution_id": record["execution_id"], "state": record["state"]})
    return record


def _handle_http(event: dict[str, Any], ddb: Any, sfn: Any) -> dict[str, Any]:
    rc = event.get("requestContext", {}).get("http", {})
    method = rc.get("method", "GET")
    path = rc.get("path", "/")
    if method == "GET" and path == "/health":
        return _response(200, {"status": "healthy", "phase": "16-e2e-failure-resilience"})

    if method == "GET" and path.startswith("/resilience/executions/"):
        exec_id = path.rsplit("/", 1)[-1]
        rec = _find_by_execution_id(ddb, exec_id)
        if not rec:
            return _response(404, {"error_code": "EXECUTION_NOT_FOUND", "execution_id": exec_id})
        return _response(200, rec, rec.get("correlation_id", ""))

    if method == "POST" and path.endswith("/resume"):
        exec_id = path.split("/")[-2]
        rec = _find_by_execution_id(ddb, exec_id)
        if not rec:
            return _response(404, {"error_code": "EXECUTION_NOT_FOUND", "execution_id": exec_id})
        body = json.loads(event.get("body") or "{}")
        clear_faults = body.get("clear_faults", True)
        next_fault = "none" if clear_faults else rec.get("fault_scenario", "none")
        rec["fault_scenario"] = next_fault
        rec["resumed"] = True
        _ddb_put(ddb, rec)
        sfn_input = {
            **rec,
            "resumed": True,
            "fault_scenario": next_fault,
            "fault_config": {},
        }
        sfn.start_execution(
            stateMachineArn=_sfn_arn(),
            name=f"{exec_id}-resume-{uuid.uuid4().hex[:6]}",
            input=json.dumps(sfn_input),
        )
        return _response(202, {"execution_id": exec_id, "status": "RESUMED"}, rec["correlation_id"])

    if method == "POST" and path == "/resilience/execute":
        body = json.loads(event.get("body") or "{}")
        fault = body.get("fault_scenario", "none")
        if fault != "none" and not _allow_faults():
            return _response(403, {"error_code": "FAULT_INJECTION_DISABLED"})
        corr_id = body.get("correlation_id") or f"corr-p16-{uuid.uuid4().hex[:8]}"
        payload_sha = _payload_sha(
            {
                "candidate_id": body["candidate_id"],
                "prompt_version": body["prompt_version"],
                "model_version": body["model_version"],
                "artifact_payload": body.get("artifact_payload", {}),
            }
        )
        exec_id = f"exec-{uuid.uuid4().hex[:10]}"
        record = {
            "execution_id": exec_id,
            "candidate_id": body["candidate_id"],
            "prompt_version": body["prompt_version"],
            "model_version": body["model_version"],
            "idempotency_key": body["idempotency_key"],
            "correlation_id": corr_id,
            "payload_sha256": payload_sha,
            "caller_role": body.get("caller_role", "release-operator"),
            "artifact_payload": body.get("artifact_payload", {}),
            "evaluation_metrics": body.get("evaluation_metrics") or {},
            "state": "SUBMITTED",
            "attempts": 0,
            "side_effect_count": 0,
            "recovered_via_retry": False,
            "resumed_from_checkpoint": False,
            "idempotent_replay": False,
            "compensation_executed": False,
            "artifact_written": False,
            "s3_uri": None,
            "artifact_sha256": None,
            "reason_code": "EXECUTION_STARTED",
            "last_error": None,
            "checkpoint": {},
            "attempt_history": [],
            "step_transitions": ["ApiGatewayIngress"],
            "resumed": False,
        }
        try:
            _ddb_put(ddb, record, conditional=True)
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                existing = _ddb_get(ddb, body["idempotency_key"])
                assert existing is not None
                if existing.get("payload_sha256") != payload_sha:
                    return _response(
                        409,
                        {
                            "error_code": "IDEMPOTENCY_CONFLICT",
                            "execution_id": existing["execution_id"],
                        },
                        corr_id,
                    )
                existing["idempotent_replay"] = True
                return _response(200, existing, corr_id)
            raise
        sfn_input = {
            **record,
            "fault_scenario": fault,
            "fault_config": body.get("fault_config") or {"fail_attempts": 1},
        }
        started = sfn.start_execution(
            stateMachineArn=_sfn_arn(),
            name=exec_id,
            input=json.dumps(sfn_input),
        )
        return _response(
            202,
            {
                "execution_id": exec_id,
                "sfn_execution_arn": started["executionArn"],
                "correlation_id": corr_id,
                "state": "SUBMITTED",
            },
            corr_id,
        )

    return _response(404, {"error_code": "NOT_FOUND"})


def lambda_handler(
    event: dict[str, Any],
    _context: Any = None,
    *,
    ddb_client: Any = None,
    s3_client: Any = None,
    sfn_client: Any = None,
) -> dict[str, Any]:
    """Dispatch API Gateway HTTP API v2 requests and Step Functions workflow task steps."""
    ddb = ddb_client or boto3.client("dynamodb")
    s3 = s3_client or boto3.client("s3")
    sfn = sfn_client or boto3.client("stepfunctions")
    if "requestContext" in event and "http" in event["requestContext"]:
        return _handle_http(event, ddb, sfn)

    action = event["action"]
    if action == "validate_reserve":
        return _handle_validate_reserve(event, ddb)
    if action == "execute_task":
        return _handle_execute_task(event, ddb)
    if action == "persist_artifact":
        return _handle_persist_artifact(event, ddb, s3)
    if action in {"record_state", "record_interrupted", "compensate_fail", "handle_denied"}:
        return _handle_terminal(event, ddb, action)
    raise ValueError(f"Unsupported workflow action: {action}")
