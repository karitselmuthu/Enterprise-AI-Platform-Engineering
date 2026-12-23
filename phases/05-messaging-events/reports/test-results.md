# Test Results — Phase 05 (Messaging and Event Processing)

**Commands:** `./phases/05-messaging-events/scripts/validate.sh` and `uv run pytest tests/boundary -v`

| Check | Result |
| :--- | :--- |
| `ruff check` (`src/`, `tests/`, repo-wide) | All checks passed (`0` errors) |
| `pytest` Phase 05 deterministic suite (`-m "not aws_sandbox"`) | **25 passed**, `1 aws_sandbox` deselected (`junit.xml` refreshed) |
| Statement Coverage (`src/`) | **87%** (`1005` statements, `131` missed — `coverage.xml` refreshed) |
| Level-2 Boundary Suite (`tests/boundary`) | **6 passed** (`0.45s`, including **B-04 `03 + 05`** and **B-05 `04 + 05`**) |
| DevSecOps (`./scripts/devsecops-scan.sh --phase 05-messaging-events`) | `ruff` PASS, `gitleaks` PASS (`0` leaks), `trivy fs` `0` C/H/M, `trivy config` `0` C/H/M, `checkov` `28 passed / 1 failed`; `semgrep` offline warning (runs online in CI) |

Machine-readable artifacts: [junit.xml](junit.xml) · [coverage.xml](coverage.xml)
