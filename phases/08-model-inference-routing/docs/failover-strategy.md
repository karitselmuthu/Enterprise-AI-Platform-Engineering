# Failover Strategy — Phase 08

1. **Ordered Approved Fallback Chain (`routing-policy.yaml`):**
   - `reasoning-pro` fails -> transitions to `balanced-std`, then `fast-lite`.
   - `balanced-std` fails -> transitions to `fast-lite`.
   - `fast-lite` fails -> transitions to `balanced-std`.
2. **FallbackOpt-Out (`allow_fallback=false`):** Latency- or quality-strict callers can disallow downgrading so primary failures surface explicitly (`429`/`503`/`504`/`502`).
3. **Readiness Protection:** `/ready` monitors live availability across configured tiers and flips to `503 not_ready` if zero models remain healthy.
