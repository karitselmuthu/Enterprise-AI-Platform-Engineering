"""Deterministic local hash embedder and Amazon Bedrock Runtime Titan/Cohere embedder."""

from __future__ import annotations

import hashlib
import json
import math
import re
from threading import Lock
from typing import Any, Protocol

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from config.settings import RagSettings

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


class EmbeddingUnavailableError(Exception):
    """Raised when the embedding provider is unavailable (HTTP 503)."""


class Embedder(Protocol):
    """Common interface implemented by DeterministicEmbedder and BedrockEmbedder."""

    def set_available(self, available: bool) -> None: ...

    def is_available(self) -> bool: ...

    def embed(self, text: str) -> tuple[float, ...]: ...


def _tokenize(text: str) -> list[str]:
    tokens = TOKEN_PATTERN.findall(text.lower())
    if len(tokens) < 2:
        return tokens
    bigrams = [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


def _normalize_vector(raw: list[float]) -> tuple[float, ...]:
    norm = math.sqrt(sum(v * v for v in raw))
    if norm == 0.0:
        return tuple(0.0 for _ in raw)
    return tuple(round(v / norm, 6) for v in raw)


class DeterministicEmbedder:
    """Thread-safe feature-hashing embedder simulating Bedrock Titan Embeddings locally."""

    def __init__(self, embedding_dim: int = 64) -> None:
        self._dim = embedding_dim
        self._lock = Lock()
        self._available = True

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def embed(self, text: str) -> tuple[float, ...]:
        """Compute deterministic L2-normalized vector over unigrams and bigrams."""
        if not self.is_available():
            raise EmbeddingUnavailableError("Embedding model endpoint unavailable")

        vec = [0.0] * self._dim
        features = _tokenize(text)
        if not features:
            return tuple(vec)

        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            raw_int = int.from_bytes(digest, "big")
            bucket = raw_int % self._dim
            sign = 1.0 if ((raw_int >> 8) & 1) == 0 else -1.0
            weight = 1.5 if "_" in feat else 1.0
            vec[bucket] += sign * weight

        return _normalize_vector(vec)


class BedrockEmbedder:
    """Amazon Bedrock Runtime invoke_model embedder (Titan Embed v1/v2 & Cohere)."""

    def __init__(self, settings: RagSettings, *, client: Any | None = None) -> None:
        self._settings = settings
        self._model_id = settings.embedding_model_id
        self._dim = settings.embedding_dim
        self._lock = Lock()
        self._available = True
        if client is not None:
            self._client = client
        else:
            kwargs: dict[str, Any] = {"region_name": settings.aws_region}
            if settings.environment == "localstack":
                kwargs["endpoint_url"] = settings.localstack_endpoint
            self._client = boto3.client("bedrock-runtime", **kwargs)

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def embed(self, text: str) -> tuple[float, ...]:
        """Invoke Bedrock Runtime embeddings API and return L2-normalized vector."""
        if not self.is_available():
            raise EmbeddingUnavailableError("Bedrock embedding endpoint unavailable")

        model = self._model_id
        if "cohere" in model.lower():
            payload: dict[str, Any] = {"texts": [text], "input_type": "search_document"}
        elif "titan-embed-text-v2" in model.lower():
            payload = {"inputText": text, "dimensions": self._dim, "normalize": True}
        else:
            payload = {"inputText": text}

        try:
            resp = self._client.invoke_model(
                modelId=model,
                contentType="application/json",
                accept="application/json",
                body=json.dumps(payload),
            )
            raw_body = resp["body"].read() if hasattr(resp["body"], "read") else resp["body"]
            parsed = json.loads(raw_body)
        except (ClientError, BotoCoreError, KeyError, TypeError, ValueError) as exc:
            raise EmbeddingUnavailableError(f"Bedrock embed invoke_model failed: {exc}") from exc

        vec_raw = parsed.get("embedding")
        if vec_raw is None and isinstance(parsed.get("embeddings"), list):
            first = parsed["embeddings"][0]
            vec_raw = first if isinstance(first, list) else parsed["embeddings"]
        if not isinstance(vec_raw, list) or len(vec_raw) != self._dim:
            raise EmbeddingUnavailableError(
                f"Bedrock model '{model}' returned invalid embedding vector length"
            )
        return _normalize_vector([float(x) for x in vec_raw])


def build_embedder(settings: RagSettings, *, client: Any | None = None) -> Embedder:
    """Select BedrockEmbedder or DeterministicEmbedder from validated RagSettings."""
    if settings.embedding_backend == "bedrock":
        return BedrockEmbedder(settings, client=client)
    return DeterministicEmbedder(embedding_dim=settings.embedding_dim)


def cosine_similarity(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Compute cosine similarity over two unit vectors."""
    if len(a) != len(b):
        return 0.0
    score = sum(x * y for x, y in zip(a, b, strict=True))
    return max(0.0, min(1.0, round(score, 4)))
