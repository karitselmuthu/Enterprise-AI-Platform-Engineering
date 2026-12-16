# Lessons Learned — Compute and Runtime

> **Question answered:** What did practical implementation teach us?

1. **Separate `/health` from `/ready`:** Returning `503` on `/ready` (while keeping `/health=200`) during `SIGTERM` draining prevents orchestrators from killing a container while it finishes active requests.
2. **Test real OS signals in a subprocess:** `FastAPI TestClient` runs in worker threads where `signal.signal()` cannot register; running a subprocess `SIGTERM` test (`test_live_subprocess_sigterm_exits_cleanly`) proved real signal handling and clean exit (`0`).
3. **Fail fast on invalid config:** Rejecting invalid ports, zero concurrency, or negative timeouts at import/startup prevents silent runtime misbehavior.
4. **Non-blocking concurrency bounds prevent OOM cascades:** Failing fast with `503 CONCURRENCY_LIMIT_EXCEEDED` keeps latency flat (`0.708 ms` P95) and memory (`51.75 MB`) well under the `256 MB` container cap.
