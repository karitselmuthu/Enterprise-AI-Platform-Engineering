"""Fail-fast YAML and environment configuration for Phase 07 Data Ingestion & RAG."""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


class RagConfigError(ValueError):
    """Raised when Phase 07 RAG configuration fails validation."""


PHASE_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAG_CONFIG = PHASE_ROOT / "config" / "rag-targets.yaml"

EMBEDDING_MODEL_DIMENSIONS: dict[str, int] = {
    "deterministic-hash-64": 64,
    "amazon.titan-embed-text-v2:0": 1024,
    "amazon.titan-embed-text-v1": 1536,
    "cohere.embed-english-v3": 1024,
}


@dataclass(frozen=True)
class RagSettings:
    """Validated runtime settings for 07-data-ingestion-rag."""

    phase_name: str = "07-data-ingestion-rag"
    environment: str = "local"
    host: str = "127.0.0.1"
    port: int = 8007
    embedding_backend: str = "hash"
    embedding_model_id: str = "deterministic-hash-64"
    embedding_dim: int = 64
    max_file_bytes: int = 262144
    chunk_size_chars: int = 320
    chunk_overlap_chars: int = 64
    default_top_k: int = 3
    min_similarity: float = 0.15
    vector_backend: str = "memory"
    opensearch_endpoint: str = ""
    opensearch_index: str = "eaipe-phase07-chunks"
    opensearch_version: str = "2.13"
    s3_bucket_name: str = "eaipe-phase07-documents-local"
    enable_s3_mirror: bool = False
    fail_closed_on_index_error: bool = True
    ingest_p95_latency_ms: float = 100.0
    retrieve_p95_latency_ms: float = 50.0
    memory_limit_mb: int = 256
    aws_region: str = "us-east-1"
    localstack_endpoint: str = "http://localhost:4566"


PhaseSettings = RagSettings


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise RagConfigError(f"Missing RAG config file: {path}")
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise RagConfigError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(loaded, dict):
        raise RagConfigError(f"RAG config root in {path} must be a mapping")
    return loaded


def _parse_bool(raw: Any, field: str) -> bool:
    if isinstance(raw, bool):
        return raw
    text = str(raw).strip().lower()
    if text in {"1", "true", "yes", "on"}:
        return True
    if text in {"0", "false", "no", "off"}:
        return False
    raise RagConfigError(f"Invalid boolean value for {field}: {raw!r}")


def _validate(settings: RagSettings) -> RagSettings:
    if not 1 <= settings.port <= 65535:
        raise RagConfigError(f"Invalid port: {settings.port}")
    if settings.embedding_dim < 8:
        raise RagConfigError("embedding_dim must be >= 8")
    if settings.max_file_bytes <= 0:
        raise RagConfigError("max_file_bytes must be positive")
    if settings.chunk_size_chars <= 0:
        raise RagConfigError("chunk_size_chars must be positive")
    if not 0 <= settings.chunk_overlap_chars < settings.chunk_size_chars:
        raise RagConfigError("chunk_overlap_chars must satisfy 0 <= overlap < chunk_size_chars")
    if settings.default_top_k <= 0:
        raise RagConfigError("default_top_k must be positive")
    if not 0.0 <= settings.min_similarity <= 1.0:
        raise RagConfigError("min_similarity must be between 0.0 and 1.0")
    if settings.embedding_backend not in {"hash", "bedrock"}:
        raise RagConfigError(f"Unsupported embedding_backend: {settings.embedding_backend}")
    if (
        settings.embedding_backend == "bedrock"
        and settings.embedding_model_id == "deterministic-hash-64"
    ):
        raise RagConfigError(
            "RAG_EMBEDDING_MODEL_ID must specify a Bedrock embedding model when "
            "RAG_EMBEDDING_BACKEND='bedrock'"
        )
    if settings.vector_backend not in {"memory", "opensearch"}:
        raise RagConfigError(f"Unsupported vector_backend: {settings.vector_backend}")
    if not settings.opensearch_index.strip():
        raise RagConfigError("opensearch_index must not be empty")
    expected_dim = EMBEDDING_MODEL_DIMENSIONS.get(settings.embedding_model_id)
    if expected_dim is not None and settings.embedding_dim != expected_dim:
        raise RagConfigError(
            f"embedding_dim ({settings.embedding_dim}) conflicts with embedding_model_id "
            f"'{settings.embedding_model_id}' ({expected_dim})"
        )
    if settings.memory_limit_mb <= 0:
        raise RagConfigError("memory_limit_mb must be positive")
    return settings


def load_rag_settings(
    config_path: Path | None = None,
    env_overrides: dict[str, str] | None = None,
) -> RagSettings:
    """Load RagSettings from YAML with RAG_* environment overrides."""
    env = env_overrides if env_overrides is not None else dict(os.environ)
    raw = _read_yaml(config_path or DEFAULT_RAG_CONFIG)
    rag = raw.get("rag", {})
    targets = raw.get("targets", {})

    try:
        port = int(env.get("RAG_PORT", rag.get("port", 8007)))
        emb_model = str(
            env.get(
                "RAG_EMBEDDING_MODEL_ID",
                rag.get("embedding_model_id", "deterministic-hash-64"),
            )
        ).strip()
        derived_dim = EMBEDDING_MODEL_DIMENSIONS.get(emb_model, 64)
        if "RAG_EMBEDDING_DIM" in env:
            emb_dim = int(env["RAG_EMBEDDING_DIM"])
        elif emb_model in EMBEDDING_MODEL_DIMENSIONS:
            emb_dim = derived_dim
        else:
            emb_dim = int(rag.get("embedding_dim", derived_dim))
        max_bytes = int(env.get("RAG_MAX_FILE_BYTES", rag.get("max_file_bytes", 262144)))
        chunk_size = int(env.get("RAG_CHUNK_SIZE_CHARS", rag.get("chunk_size_chars", 320)))
        overlap = int(env.get("RAG_CHUNK_OVERLAP_CHARS", rag.get("chunk_overlap_chars", 64)))
        top_k = int(env.get("RAG_DEFAULT_TOP_K", rag.get("default_top_k", 3)))
        min_sim = float(env.get("RAG_MIN_SIMILARITY", rag.get("min_similarity", 0.15)))
        ing_p95 = float(env.get("RAG_INGEST_P95_MS", targets.get("ingest_p95_latency_ms", 100.0)))
        ret_p95 = float(
            env.get("RAG_RETRIEVE_P95_MS", targets.get("retrieve_p95_latency_ms", 50.0))
        )
        mem_mb = int(env.get("RAG_MEMORY_LIMIT_MB", targets.get("memory_limit_mb", 256)))
    except (TypeError, ValueError) as exc:
        raise RagConfigError(f"Invalid numeric RAG override: {exc}") from exc

    fail_closed = _parse_bool(
        env.get("RAG_FAIL_CLOSED", rag.get("fail_closed_on_index_error", True)),
        "RAG_FAIL_CLOSED",
    )
    enable_s3_mirror = _parse_bool(
        env.get("RAG_ENABLE_S3_MIRROR", rag.get("enable_s3_mirror", False)),
        "RAG_ENABLE_S3_MIRROR",
    )

    settings = RagSettings(
        environment=env.get("PLATFORM_ENV", rag.get("environment", "local")),
        host=env.get("RAG_HOST", rag.get("host", "127.0.0.1")),
        port=port,
        embedding_backend=str(
            env.get("RAG_EMBEDDING_BACKEND", rag.get("embedding_backend", "hash"))
        ).lower(),
        embedding_model_id=emb_model,
        embedding_dim=emb_dim,
        max_file_bytes=max_bytes,
        chunk_size_chars=chunk_size,
        chunk_overlap_chars=overlap,
        default_top_k=top_k,
        min_similarity=min_sim,
        vector_backend=str(
            env.get("RAG_VECTOR_BACKEND", rag.get("vector_backend", "memory"))
        ).lower(),
        opensearch_endpoint=str(
            env.get("RAG_OPENSEARCH_ENDPOINT", rag.get("opensearch_endpoint", ""))
        ).rstrip("/"),
        opensearch_index=str(
            env.get("RAG_OPENSEARCH_INDEX", rag.get("opensearch_index", "eaipe-phase07-chunks"))
        ),
        opensearch_version=str(
            env.get("RAG_OPENSEARCH_VERSION", rag.get("opensearch_version", "2.13"))
        ).strip(),
        s3_bucket_name=env.get(
            "RAG_S3_BUCKET", rag.get("s3_bucket_name", "eaipe-phase07-documents-local")
        ),
        enable_s3_mirror=enable_s3_mirror,
        fail_closed_on_index_error=fail_closed,
        ingest_p95_latency_ms=ing_p95,
        retrieve_p95_latency_ms=ret_p95,
        memory_limit_mb=mem_mb,
        aws_region=env.get("AWS_DEFAULT_REGION", "us-east-1"),
        localstack_endpoint=env.get("LOCALSTACK_ENDPOINT", "http://localhost:4566"),
    )
    return _validate(settings)
