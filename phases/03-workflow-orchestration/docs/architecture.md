# Architecture — Phase 03 (Workflow Orchestration)

## Overview

Phase 03 decouples **workflow orchestration** from individual task logic and ingress routing. Every execution follows an explicit, checkpointed state machine aligned with Amazon States Language (`workflows/service-request.asl.json`).

## Workflow State Machine

![Workflow State Machine](diagrams/workflow-state-machine.svg)

Source: [workflow-state-machine.html](diagrams/workflow-state-machine.html)

## Local Orchestrator Architecture

![Local Orchestration Architecture](diagrams/local-orchestration.svg)

Source: [local-orchestration.html](diagrams/local-orchestration.html)

## AWS Step Functions & LocalStack Target

![AWS Step Functions Architecture](diagrams/aws-step-functions.svg)

Source: [aws-step-functions.html](diagrams/aws-step-functions.html)
