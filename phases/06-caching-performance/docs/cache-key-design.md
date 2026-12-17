# Cache Key Design — Phase 06 (Caching and Performance Optimization)

## Key Schema
`{tenant_id}:{namespace}:{resource_key}`

- Strict validation (`^[a-zA-Z0-9_.:-]+$`) rejects spaces, newlines, or control characters (`422`) to prevent cache-key injection.
- Prefixing every key with `tenant_id` guarantees tenant A's read (`acme-fin:policy:sla`) can never serve or collide with tenant B's key (`acme-ops:policy:sla`).
- `invalidate_tenant(tenant_id)` safely removes all entries beginning with `"{tenant_id}:"` without scanning or touching unrelated tenants.
