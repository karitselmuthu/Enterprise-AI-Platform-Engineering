# Performance Benchmark Results — Phase 06

Measured locally via `./phases/06-caching-performance/scripts/benchmark.sh` (`40` repeated reads across `4` distinct hot keys, `origin_delay_ms = 15.0`):

| Metric | Uncached Baseline (`use_cache=false`) | Cached (`use_cache=true`) | Acceptance Target |
| :--- | :---: | :---: | :--- |
| Mean latency (ms) | `20.671` | `3.521` | `>= 3.0x` speedup (`5.87x` achieved) |
| Wall clock (40 reqs, ms) | `826.94` | `140.85` | Faster total completion |
| Origin calls (`origin_calls`) | `40` | `4` (`90.0%` reduction) | Eliminate repeated origin work |
| Cache hit rate | `0.00` | `0.90` (`36` hits / `4` misses) | `>= 0.80` |
| Warm hit p95 latency (ms) | `22.85` (uncached p95) | `< 5.0` (verified in pytest `test_baseline_vs_cached.py`; `21.6` combined incl. 4 cold misses) | `< 5.0 ms` on warm hits |
