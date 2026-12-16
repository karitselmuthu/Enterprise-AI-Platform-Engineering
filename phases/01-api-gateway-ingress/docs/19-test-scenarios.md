# 19 — Test Scenarios Catalogue

> **Phase:** `01-api-gateway-ingress`  
> **Generator:** `scripts/generate-test-data.py` · **Manifest:** `fixtures/manifest.json`

| Dataset File | Record Count | Purpose |
| :--- | :---: | :--- |
| `fixtures/valid/requests.jsonl` | 100 | Normal business operations across all 4 categories |
| `fixtures/invalid/requests.jsonl` | 50 | Missing/invalid fields, bad categories, extra fields, malformed JSON |
| `fixtures/boundary/requests.jsonl` | 50 | Min/max lengths (1 char vs 64/65 chars) |
| `fixtures/synthetic/users.json` | 30 | Valid, missing header, bad scheme, expired, bad sig, wrong issuer |
| `fixtures/synthetic/roles.json` | 30 | Role & scope authorization combinations |
| `fixtures/synthetic/failures.json` | 40 | `FI-001` through `FI-008` controlled failure scenarios |
| `fixtures/synthetic/workload.jsonl` | 1,150 | 1,000 performance + 50 duplicate + 100 concurrent burst |
| **Total** | **1,450** | Deterministic reproducible validation dataset |
