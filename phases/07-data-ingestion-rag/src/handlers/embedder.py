"""Deterministic unit-normalized dense embedder and fault-injection adapter."""

import hashlib
import math
import re
from threading import Lock

TOKEN_PATTERN = re.compile(r"[a-z0-9]+")


class EmbeddingUnavailableError(Exception):
    """Raised when the embedding provider is unavailable (HTTP 503)."""


def _tokenize(text: str) -> list[str]:
    tokens = TOKEN_PATTERN.findall(text.lower())
    if len(tokens) < 2:
        return tokens
    bigrams = [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
    return tokens + bigrams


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

        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return tuple(vec)
        return tuple(round(v / norm, 6) for v in vec)


def cosine_similarity(a: tuple[float, ...], b: tuple[float, ...]) -> float:
    """Compute cosine similarity over two unit vectors."""
    if len(a) != len(b):
        return 0.0
    score = sum(x * y for x, y in zip(a, b, strict=True))
    return max(0.0, min(1.0, round(score, 4)))
