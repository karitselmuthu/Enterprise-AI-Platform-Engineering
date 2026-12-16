# Performance Results — 01-api-gateway-ingress

Benchmark executed locally on macOS (8 GB RAM) against 1,000 synthetic `workload.jsonl` requests via in-process ASGI `TestClient`:

| Metric | Target (`NFR-001` / `NFR-002`) | Measured Result | Status |
| :--- | :---: | :---: | :---: |
| Sample Size | 1,000 requests | 1,000 requests | Passed |
| Total Elapsed | — | `0.934 s` | — |
| Throughput | `>= 50 req/s` | **`1071.0 req/s`** | Passed |
| P50 Latency | — | `0.869 ms` | — |
| P95 Latency | `< 200.0 ms` | **`1.232 ms`** | Passed |
| P99 Latency | `< 350.0 ms` | **`2.378 ms`** | Passed |

*Note: In-process ASGI benchmarking eliminates network loopback overhead; container and AWS API Gateway latency will add network/TLS hops when benchmarked in those environments.*
