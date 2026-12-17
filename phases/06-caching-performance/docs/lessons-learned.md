# Lessons Learned — Phase 06

1. **Verify LocalStack service lists before designing around them:** The Phase 06 scaffold listed `dynamodb,ssm,logs`, not `elasticache`. Avoiding the trap of pretending DynamoDB or SSM *is* the application cache led to a far cleaner architecture: honest in-process LRU+TTL locally, SSM/DynamoDB for config & origin, and Terraform ElastiCache Serverless for AWS Sandbox.
2. **Cache-aside invalidation is only as reliable as callers:** Adding an explicit `skip_invalidation: true` fault knob in `PUT /workload/origin` clearly demonstrated how forgotten cache purges serve stale v1 payloads even when origin holds v2.
3. **Single-flight locking prevents thundering herds at negligible complexity:** A per-key lock with double-checked `_lookup()` turned an 8-thread concurrent cold-key burst from 8 origin hits into 1 origin hit + 7 cache hits.
4. **Always compare warm vs. cold metrics separately alongside overall mean:** Overall p95 over 40 requests with 4 cold misses includes the 4 initial cold origin calls (`21.6 ms`), while overall mean dropped `20.671 ms -> 3.521 ms` (`5.87x` speedup) and warm-hit p95 dropped cleanly below `5.0 ms`.
