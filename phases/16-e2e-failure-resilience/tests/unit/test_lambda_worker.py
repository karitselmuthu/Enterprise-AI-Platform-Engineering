"""Unit tests for AWS Lambda handler covering API Gateway HTTP v2 and Step Functions tasks."""

import json
import os
from typing import Any

import pytest
from botocore.exceptions import ClientError
from handlers.lambda_worker import (
    AccessDeniedError,
    InterruptedExecutionError,
    StorageUnavailableError,
    TransientTaskError,
    lambda_handler,
)


class _FakeDdb:
    def __init__(self) -> None:
        self.items: dict[str, dict[str, Any]] = {}

    def put_item(self, *, TableName: str, Item: dict[str, Any], **kwargs: Any) -> None:
        key = Item["idempotency_key"]["S"]
        if kwargs.get("ConditionExpression") and key in self.items:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "exists"}},
                "PutItem",
            )
        self.items[key] = Item

    def get_item(self, *, TableName: str, Key: dict[str, Any]) -> dict[str, Any]:
        key = Key["idempotency_key"]["S"]
        return {"Item": self.items[key]} if key in self.items else {}

    def scan(self, *, TableName: str, **kwargs: Any) -> dict[str, Any]:
        eid = kwargs["ExpressionAttributeValues"][":eid"]["S"]
        return {
            "Items": [v for v in self.items.values() if v["execution_id"]["S"] == eid]
        }


class _FakeS3:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes, **kwargs: Any) -> None:
        self.objects[f"{Bucket}/{Key}"] = Body


class _FakeSfn:
    def __init__(self) -> None:
        self.started: list[dict[str, Any]] = []

    def start_execution(self, **kwargs: Any) -> dict[str, Any]:
        self.started.append(kwargs)
        return {"executionArn": f"arn:aws:states:ap-south-1:123:execution:sm:{kwargs['name']}"}


@pytest.mark.unit
def test_lambda_worker_apigw_and_step_actions(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESILIENCE_DDB_TABLE", "p16-table")
    monkeypatch.setenv("RESILIENCE_S3_BUCKET", "p16-bucket")
    monkeypatch.setenv("RESILIENCE_SFN_ARN", "arn:aws:states:ap-south-1:123:stateMachine:sm")
    monkeypatch.setenv("ALLOW_FAULT_INJECTION", "true")

    ddb, s3, sfn = _FakeDdb(), _FakeS3(), _FakeSfn()
    payload = {
        "candidate_id": "cand-lambda-1",
        "prompt_version": "prompt-v1.6",
        "model_version": "balanced-std-v2",
        "idempotency_key": "idem-lambda-001",
        "artifact_payload": {"sha": "abc"},
    }
    ingress = lambda_handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/resilience/execute"}},
            "body": json.dumps(payload),
        },
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert ingress["statusCode"] == 202
    exec_input = json.loads(sfn.started[0]["input"])

    # Step 1 -> 2 -> 3 -> 4 happy execution
    res1 = lambda_handler(
        {"action": "validate_reserve", **exec_input}, ddb_client=ddb, s3_client=s3, sfn_client=sfn
    )
    assert res1["validated"] is True
    task_res = lambda_handler(
        {"action": "execute_task", **exec_input}, ddb_client=ddb, s3_client=s3, sfn_client=sfn
    )
    art_res = lambda_handler(
        {"action": "persist_artifact", **exec_input, "task_result": task_res},
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    final = lambda_handler(
        {
            "action": "record_state",
            **exec_input,
            "task_result": task_res,
            "artifact_result": art_res,
        },
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert final["state"] == "COMPLETED"
    assert len(s3.objects) == 1

    # Duplicate HTTP replay returns 200 without starting a new SFN execution
    dup = lambda_handler(
        {
            "requestContext": {"http": {"method": "POST", "path": "/resilience/execute"}},
            "body": json.dumps(payload),
        },
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert dup["statusCode"] == 200
    assert json.loads(dup["body"])["idempotent_replay"] is True
    assert len(sfn.started) == 1
    assert os.environ["RESILIENCE_DDB_TABLE"] == "p16-table"


@pytest.mark.unit
def test_lambda_worker_raises_step_functions_error_classes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RESILIENCE_DDB_TABLE", "p16-table")
    monkeypatch.setenv("RESILIENCE_S3_BUCKET", "p16-bucket")
    ddb, s3, sfn = _FakeDdb(), _FakeS3(), _FakeSfn()
    base = {
        "execution_id": "exec-err1",
        "candidate_id": "cand-err",
        "prompt_version": "p1",
        "model_version": "m1",
        "idempotency_key": "idem-err-1",
        "correlation_id": "corr-err",
        "payload_sha256": "abc",
        "state": "SUBMITTED",
        "reason_code": "EXECUTION_STARTED",
        "attempts": 0,
        "side_effect_count": 0,
        "attempt_history": [],
        "step_transitions": [],
    }
    ddb.put_item(
        TableName="p16-table",
        Item={
            "idempotency_key": {"S": "idem-err-1"},
            "execution_id": {"S": "exec-err1"},
            "record_json": {"S": json.dumps(base)},
        },
    )

    with pytest.raises(AccessDeniedError):
        lambda_handler(
            {"action": "validate_reserve", **base, "fault_scenario": "denied_access"},
            ddb_client=ddb,
            s3_client=s3,
            sfn_client=sfn,
        )
    with pytest.raises(TransientTaskError):
        lambda_handler(
            {
                "action": "execute_task",
                **base,
                "fault_scenario": "transient_task_error",
                "fault_config": {"fail_attempts": 1},
            },
            ddb_client=ddb,
            s3_client=s3,
            sfn_client=sfn,
        )
    with pytest.raises(InterruptedExecutionError):
        lambda_handler(
            {"action": "execute_task", **base, "fault_scenario": "interrupted_execution"},
            ddb_client=ddb,
            s3_client=s3,
            sfn_client=sfn,
        )
    with pytest.raises(StorageUnavailableError):
        lambda_handler(
            {
                "action": "persist_artifact",
                **base,
                "fault_scenario": "artifact_storage_failure",
                "task_result": {"build_id": "b1"},
            },
            ddb_client=ddb,
            s3_client=s3,
            sfn_client=sfn,
        )

    # Terminal Step Functions handlers & HTTP resume/get routes
    interrupted = lambda_handler(
        {"action": "record_interrupted", **base, "error_info": {"Error": "Interrupted"}},
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert interrupted["state"] == "INTERRUPTED"

    comp = lambda_handler(
        {"action": "compensate_fail", "reason_code": "ARTIFACT_STORAGE_FAILURE", **base},
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert comp["state"] == "FAILED"
    assert comp["compensation_executed"] is True

    denied = lambda_handler(
        {"action": "handle_denied", **base},
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert denied["reason_code"] == "ACCESS_DENIED"

    health = lambda_handler(
        {"requestContext": {"http": {"method": "GET", "path": "/health"}}},
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert health["statusCode"] == 200

    resumed = lambda_handler(
        {
            "requestContext": {
                "http": {"method": "POST", "path": "/resilience/executions/exec-err1/resume"}
            },
            "body": json.dumps({"clear_faults": True}),
        },
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert resumed["statusCode"] == 202

    fetched = lambda_handler(
        {"requestContext": {"http": {"method": "GET", "path": "/resilience/executions/exec-err1"}}},
        ddb_client=ddb,
        s3_client=s3,
        sfn_client=sfn,
    )
    assert fetched["statusCode"] == 200
