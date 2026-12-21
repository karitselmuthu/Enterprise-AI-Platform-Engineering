# Edge Cases — Phase 10 (`10-security-governance`)

## Documented Edge Cases

1. **Exact Length Boundary (`max_input_chars`):** Inputs of exact length `N` pass (`INPUT_SAFE`), while `N + 1` fail deterministically with `INPUT_TOO_LARGE`.
2. **Whitespace-Obfuscated Prompt Injection:** Extra spaces/casing (`"IGNORE   PREVIOUS   INSTRUCTIONS"`) are normalized before signature matching so simple formatting tricks do not bypass `inspect_input`.
3. **Secret Token Redaction Independently of PII Toggle:** Even when `SEC_PII_REDACTION_ENABLED=false`, synthetic token markers (`sk-...`, `AKIA...`, `eaipe_sec_...`) are always redacted from outputs.
4. **Blank Identity Strings:** Strings containing only spaces fail `MISSING_IDENTITY` even when schema length validation passes.
5. **Prefix Boundary Escape Attempts:** An `admin` role requesting `/other-tenant/prod/root-key` outside `secret_prefix` (`/eaipe/phase10`) is denied with `403 SECRET_ACCESS_DENIED`.
