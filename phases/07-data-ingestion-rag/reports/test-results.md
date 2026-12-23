# Test Results — Phase 07 Data Ingestion, Enterprise Knowledge and RAG

- **Command:** `./phases/07-data-ingestion-rag/scripts/validate.sh`
- **Lint (`ruff check`):** All checks passed (`0` errors).
- **Test Execution (`pytest`):** **21 passed, 0 failed, 0 skipped** (`reports/junit.xml` refreshed with OpenSearch `2.13` `lucene` k-NN pre-filter, write-before-delete `_delete_by_query` across restarts, `(1 + cos) / 2` `cosinesimil` cutoff, and Bedrock Titan embedder coverage).
- **Statement Coverage:** **93%** total across `phases/07-data-ingestion-rag/src` (`885` statements, `64` missed — `coverage.xml` refreshed)
  - `application/main.py`: `100%`
  - `application/models.py`: `100%`
  - `application/ingestion_service.py`: `99%`
  - `application/retrieval_service.py`: `98%`
  - `handlers/chunker.py`: `97%`
  - `application/router.py`: `96%`
  - `handlers/parser.py`: `96%`
  - `handlers/vector_store.py`: `92%`
  - `config/settings.py`: `86%`
  - `handlers/embedder.py`: `81%`
- **DevSecOps Scan (`./scripts/devsecops-scan.sh --phase 07-data-ingestion-rag`):** `ruff` PASS, `gitleaks` PASS (`0` leaks), `trivy fs` CRITICAL=`0` HIGH=`0` MEDIUM=`0`, `trivy config` CRITICAL=`0` HIGH=`0` MEDIUM=`0`, `checkov` `passed=32 failed=1`, `semgrep` WARN (offline sandbox).
