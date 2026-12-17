# Known Limitations — Phase 06

1. **Single-process in-memory cache locally:** `memory-lru` operates per Uvicorn worker process rather than shared across multiple replicas; multi-instance deployments require external Valkey/Redis (ElastiCache Serverless).
2. **Lazy expiration on read:** Expired keys remain in memory until accessed or displaced by LRU eviction; dedicated background reaper threads were omitted to keep worker threads lightweight on 8 GB Macs.
3. **No live AWS ElastiCache sandbox run executed locally:** ElastiCache Serverless Terraform resource is gated (`enable_aws_elasticache = false` by default) because LocalStack Community 3.8 does not emulate ElastiCache.
4. **Offline Semgrep rule fetch:** `semgrep` inside the offline terminal sandbox exits `2` (`WARN`); full `p/default` Semgrep SAST runs in GitHub Actions CI.
