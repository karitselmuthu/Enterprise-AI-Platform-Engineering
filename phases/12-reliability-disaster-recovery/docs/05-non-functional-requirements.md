# Step 04 — Non-Functional Requirements (`12-reliability-disaster-recovery`)

| ID | Target | Metric |
|---|---|---|
| `NFR-12-001` | Recovery Time Objective (`RTO`) | `< 5.0 seconds` locally (`rto_seconds`) |
| `NFR-12-002` | Recovery Point Objective (`RPO`) | `< 1.0 second` snapshot lag (`rpo_seconds`) |
| `NFR-12-003` | Backup integrity | `100%` SHA-256 verification before restore |
| `NFR-12-004` | Resource budget | Container cap `256 MB` RAM / `0.5` CPU |
