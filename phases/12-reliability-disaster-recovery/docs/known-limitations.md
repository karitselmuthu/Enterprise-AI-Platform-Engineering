# Known Limitations — Phase 12 (`12-reliability-disaster-recovery`)

- Local tests simulate regional failover routing and S3/DynamoDB replication timings in-process; genuine AWS cross-region Route53 DNS TTL propagation delays and DynamoDB Global Tables replication lag must be benchmarked in an AWS Sandbox.
