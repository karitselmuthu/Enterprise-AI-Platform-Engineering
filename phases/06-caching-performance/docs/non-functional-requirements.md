# Non-Functional Requirements — Phase 06 (Caching and Performance Optimization)

| ID | Category | Target | Measurement Method |
| :--- | :--- | :--- | :--- |
| NFR-001 | Cached P95 Latency | Cached P95 <= `5.0 ms` (vs. `>= 15.0 ms` uncached origin baseline, >= `3x` speedup) | Comparative benchmark & automated performance test |
| NFR-002 | Hit Ratio | >= `80%` hit rate on repeated Zipf/hot-key workload | Benchmark test across repeated keys |
| NFR-003 | Bounded Capacity | Strict LRU ceiling (`max_entries=256` default) preventing unbounded RAM growth | Edge-case eviction test |
| NFR-004 | Stampede Coalescing | `1` origin fetch across `10` concurrent misses on the same cold key | Edge-case concurrency test |
| NFR-005 | Fallback Availability | `0` failed reads (`200 OK`) during simulated cache outage | Failure-injection outage fallback test |
| NFR-006 | Memory Cap | Container bounded at `256m` RAM / `0.5` CPU on 8 GB Mac | `docker-compose.yaml` |
