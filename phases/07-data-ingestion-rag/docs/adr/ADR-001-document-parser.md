# ADR-001: Pure-Python Document Parsers & Sliding-Window Chunker

- **Status:** Accepted
- **Context:** Enterprise RAG requires predictable parsing across `text/plain`, `text/markdown`, and `application/json` documents under an 8 GB Mac memory budget without heavy binary OCR or JVM engines.
- **Decision:** Implement a deterministic pure-Python `ParserAdapter` with strict size/UTF-8/JSON validation plus configurable character-window chunking (`chunk_size_chars=320`, `chunk_overlap_chars=64`).
- **Trade-offs:** Binary PDF/OCR parsing is deferred until needed in dedicated ETL workers; validation, boundary behavior, and chunk provenance remain 100% deterministic locally and in CI.
