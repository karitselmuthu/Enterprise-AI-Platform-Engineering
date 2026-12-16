# Reference Application

A simple enterprise service request application used as the vertical slice across all 15 architectural phases.

## Purpose

- Provides a consistent workload (`ServiceRequest` -> `ServiceResponse`) so each infrastructure and AI layer can be verified end-to-end.
- Keeps business logic intentionally lightweight so failure injection, failover, cost, and performance tests measure platform behavior cleanly.
