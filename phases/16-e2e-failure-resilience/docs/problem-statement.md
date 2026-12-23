# Problem Statement — End-to-End Failure and Resilience Validation

> **Question answered:** Why do we need this layer?

## Overview

Validating individual layers in isolation (Phases `01–13`) and happy-path integration (`Gates E–F`, Phases `14–15`) proves that components work under cooperative inputs, but does not verify how **API Gateway, Lambda, Step Functions, DynamoDB, S3, and CloudWatch Logs** behave together under realistic distributed failures.

Phase 16 exercises six concrete failure modes against the Phase 15 candidate workflow contract without exposing production or shared resources:

1. **Transient Task Error (`transient_task_error`)** — temporary compute/task errors must recover via bounded Step Functions retries without duplicating side effects.
2. **Exhausted Retries (`exhausted_retries`)** — persistent failures must stop cleanly after max attempts and enter an explicit `FAILED` terminal state with audit evidence.
3. **Duplicate Request (`duplicate_request`)** — repeated calls sharing an `idempotency_key` must return the original outcome or reject conflicting payloads (`409`) without re-executing tasks or overwriting S3 artifacts.
4. **Interrupted Execution (`interrupted_execution`)** — mid-workflow interruption after a DynamoDB checkpoint must allow safe `/resume` completion without re-running completed tasks.
5. **Artifact Storage Failure (`artifact_storage_failure`)** — S3 write failure must trigger Step Functions `Catch` compensation cleanly and allow checkpoint recovery once storage returns.
6. **Denied Access (`denied_access`)** — unauthorized callers or IAM failures must fail closed immediately with zero retries and zero secret leakage in CloudWatch Logs.
