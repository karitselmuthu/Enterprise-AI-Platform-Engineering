"""S3 raw document adapter, in-memory cosine vector store, and OpenSearch SigV4 adapter."""

import hashlib
import json
import time
from dataclasses import dataclass
from datetime import datetime
from threading import Lock
from typing import Any, Protocol

import boto3
import httpx
from application.models import ClassificationLevel
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from config.settings import EMBEDDING_MODEL_DIMENSIONS, RagSettings

from handlers.embedder import cosine_similarity


class IndexUnavailableError(Exception):
    """Raised when the vector index backend is unavailable (HTTP 503)."""


@dataclass(frozen=True)
class RawS3Document:
    """Durable raw document stored prior to chunking/indexing so rebuilds recover cleanly."""

    tenant_id: str
    doc_id: str
    doc_version: int
    title: str
    content_type: str
    content: str
    content_sha256: str
    source_uri: str
    s3_key: str
    classification: ClassificationLevel
    ingested_at: datetime


@dataclass(frozen=True)
class IndexedChunk:
    """Vector chunk indexed for tenant + classification filtered retrieval."""

    chunk_id: str
    tenant_id: str
    doc_id: str
    doc_version: int
    chunk_index: int
    title: str
    text: str
    classification: ClassificationLevel
    source_uri: str
    embedding: tuple[float, ...]


class S3DocumentAdapter:
    """Stores raw uploaded documents in memory and optionally mirrors them to S3/LocalStack."""

    def __init__(self, settings: RagSettings, s3_client: Any | None = None) -> None:
        self._settings = settings
        self._s3_client = s3_client
        self._lock = Lock()
        self._latest: dict[tuple[str, str], RawS3Document] = {}

    def get_latest(self, tenant_id: str, doc_id: str) -> RawS3Document | None:
        with self._lock:
            return self._latest.get((tenant_id, doc_id))

    def put_raw(self, record: RawS3Document) -> None:
        with self._lock:
            self._latest[(record.tenant_id, record.doc_id)] = record
        if self._s3_client is not None:
            self._s3_client.put_object(
                Bucket=self._settings.s3_bucket_name,
                Key=record.s3_key,
                Body=record.content.encode("utf-8"),
                ContentType=record.content_type,
            )

    def list_for_tenant(self, tenant_id: str) -> list[RawS3Document]:
        with self._lock:
            return [doc for (tid, _), doc in self._latest.items() if tid == tenant_id]

    def total_count(self) -> int:
        with self._lock:
            return len(self._latest)

    @staticmethod
    def create_boto3_client(settings: RagSettings) -> Any:
        is_local = settings.environment in {"local", "localstack"}
        endpoint = settings.localstack_endpoint if is_local else None
        return boto3.client("s3", region_name=settings.aws_region, endpoint_url=endpoint)


class InMemoryVectorIndex:
    """Thread-safe cosine similarity vector index simulating OpenSearch locally."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._available = True
        self._chunks: dict[str, IndexedChunk] = {}

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def upsert_document_chunks(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: list[IndexedChunk],
    ) -> int:
        """Atomically replace all prior chunks for (tenant_id, doc_id), preventing stale reads."""
        with self._lock:
            if not self._available:
                raise IndexUnavailableError("Vector index backend unavailable")
            stale_keys = [
                cid
                for cid, chunk in self._chunks.items()
                if chunk.tenant_id == tenant_id and chunk.doc_id == doc_id
            ]
            for cid in stale_keys:
                del self._chunks[cid]
            for chunk in chunks:
                self._chunks[chunk.chunk_id] = chunk
            return len(stale_keys)

    def latest_document_version(self, tenant_id: str, doc_id: str) -> int:
        """Return the highest indexed version of a document, or 0 when it is not indexed."""
        with self._lock:
            return max(
                (
                    chunk.doc_version
                    for chunk in self._chunks.values()
                    if chunk.tenant_id == tenant_id and chunk.doc_id == doc_id
                ),
                default=0,
            )

    def search(
        self,
        tenant_id: str,
        query_vector: tuple[float, ...],
        allowed_classifications: set[ClassificationLevel],
        top_k: int,
        min_similarity: float,
    ) -> list[tuple[IndexedChunk, float]]:
        """Score filtered chunks and return top-k matches meeting min_similarity."""
        with self._lock:
            if not self._available:
                raise IndexUnavailableError("Vector index backend unavailable")
            candidates = [
                c
                for c in self._chunks.values()
                if c.tenant_id == tenant_id and c.classification in allowed_classifications
            ]

        scored: list[tuple[IndexedChunk, float]] = []
        for chunk in candidates:
            score = cosine_similarity(query_vector, chunk.embedding)
            if score >= min_similarity:
                scored.append((chunk, score))

        scored.sort(key=lambda pair: (-pair[1], pair[0].chunk_id))
        return scored[:top_k]

    def count(self) -> int:
        with self._lock:
            return len(self._chunks)


class VectorIndex(Protocol):
    """Vector index contract satisfied by InMemoryVectorIndex and OpenSearchVectorIndex."""

    def set_available(self, available: bool) -> None: ...

    def is_available(self) -> bool: ...

    def upsert_document_chunks(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: list[IndexedChunk],
    ) -> int: ...

    def latest_document_version(self, tenant_id: str, doc_id: str) -> int: ...

    def search(
        self,
        tenant_id: str,
        query_vector: tuple[float, ...],
        allowed_classifications: set[ClassificationLevel],
        top_k: int,
        min_similarity: float,
    ) -> list[tuple[IndexedChunk, float]]: ...

    def count(self) -> int: ...


def cos_sim_to_opensearch_min_score(min_similarity: float) -> float:
    """Convert cosine similarity cutoff [-1, 1] into OpenSearch cosinesimil _score = (1 + cos)/2."""
    clamped = max(-1.0, min(1.0, float(min_similarity)))
    return round((1.0 + clamped) / 2.0, 6)


def opensearch_cosinesimil_to_cos_sim(os_score: float) -> float:
    """Convert OpenSearch cosinesimil _score = (1 + cos)/2 back to normalized [0, 1] similarity."""
    cos_sim = (2.0 * float(os_score)) - 1.0
    return max(0.0, min(1.0, round(cos_sim, 4)))


def _resolve_opensearch_engine_and_space(version_str: str) -> tuple[str, str]:
    """Select efficient pre-filtering kNN (engine, space_type) compatible with OpenSearch 2.13+."""
    ver_lower = version_str.strip().lower()
    if ver_lower == "serverless":
        return "faiss", "innerproduct"
    parts = [int(p) for p in ver_lower.split(".")[:2] if p.isdigit()]
    if len(parts) == 2 and parts < [2, 9]:
        raise IndexUnavailableError(
            f"OpenSearch version '{version_str}' lacks lucene/faiss pre-filtering inside knn"
        )
    # Lucene supports both cosinesimil scoring and in-knn efficient pre-filtering on 2.9–2.18 & 3.x
    return "lucene", "cosinesimil"


class OpenSearchVectorIndex:
    """OpenSearch vector store adapter using SigV4-signed HTTPS _bulk and _search requests."""

    def __init__(
        self,
        settings: RagSettings,
        http_client: httpx.Client | None = None,
        credentials: Any | None = None,
        service_name: str | None = None,
    ) -> None:
        self._settings = settings
        self._http_client = http_client
        self._credentials = credentials
        self._service_name = service_name
        self._lock = Lock()
        self._available = True
        self._mapping_ensured = False
        self._known_chunk_ids: dict[tuple[str, str], list[str]] = {}

    def set_available(self, available: bool) -> None:
        with self._lock:
            self._available = available

    def is_available(self) -> bool:
        with self._lock:
            return self._available

    def _client(self) -> httpx.Client:
        if self._http_client is None:
            self._http_client = httpx.Client(timeout=10.0)
        return self._http_client

    def _resolve_service_name(self, endpoint: str) -> str:
        if self._service_name:
            return self._service_name
        return "aoss" if ".aoss." in endpoint else "es"

    def _raw_request(
        self,
        method: str,
        path: str,
        body: bytes | str | None = None,
        content_type: str = "application/json",
        *,
        allow_404: bool = False,
    ) -> tuple[int, dict[str, Any]]:
        if not self.is_available():
            raise IndexUnavailableError("OpenSearch vector index backend unavailable")
        endpoint = self._settings.opensearch_endpoint.rstrip("/")
        if not endpoint:
            raise IndexUnavailableError("RAG_OPENSEARCH_ENDPOINT is not configured")

        creds = self._credentials
        if creds is None:
            creds = boto3.Session(region_name=self._settings.aws_region).get_credentials()
        if creds is None:
            raise IndexUnavailableError("AWS credentials unavailable for OpenSearch SigV4 signing")

        frozen = (
            creds.get_frozen_credentials()
            if hasattr(creds, "get_frozen_credentials")
            else creds
        )
        body_bytes = body.encode("utf-8") if isinstance(body, str) else (body or b"")
        url = f"{endpoint}/{path.lstrip('/')}"
        service = self._resolve_service_name(endpoint)

        headers: dict[str, str] = {"Content-Type": content_type}
        if service == "aoss":
            headers["X-Amz-Content-Sha256"] = hashlib.sha256(body_bytes).hexdigest()

        aws_req = AWSRequest(method=method, url=url, data=body_bytes, headers=headers)
        SigV4Auth(frozen, service, self._settings.aws_region).add_auth(aws_req)
        signed_headers = dict(aws_req.headers.items())

        try:
            resp = self._client().request(
                method,
                url,
                content=body_bytes,
                headers=signed_headers,
            )
        except Exception as exc:
            raise IndexUnavailableError(f"OpenSearch transport error: {exc}") from exc

        if resp.status_code == 404 and allow_404:
            return 404, {}

        if resp.status_code >= 400:
            raise IndexUnavailableError(
                f"OpenSearch returned HTTP {resp.status_code}: {resp.text[:200]}"
            )
        try:
            parsed: dict[str, Any] = resp.json()
        except Exception as exc:
            raise IndexUnavailableError(f"Invalid JSON from OpenSearch: {exc}") from exc
        return resp.status_code, parsed

    def _signed_request(
        self,
        method: str,
        path: str,
        body: bytes | str | None = None,
        content_type: str = "application/json",
    ) -> dict[str, Any]:
        _, parsed = self._raw_request(method, path, body=body, content_type=content_type)
        return parsed

    def build_index_definition(self) -> dict[str, Any]:
        """Derive knn_vector dimension/engine/method & exact keyword mappings from config."""
        dim = EMBEDDING_MODEL_DIMENSIONS.get(
            self._settings.embedding_model_id, self._settings.embedding_dim
        )
        engine, space_type = _resolve_opensearch_engine_and_space(
            self._settings.opensearch_version
        )
        return {
            "settings": {"index": {"knn": True}},
            "mappings": {
                "properties": {
                    "chunk_id": {"type": "keyword"},
                    "tenant_id": {"type": "keyword"},
                    "doc_id": {"type": "keyword"},
                    "doc_version": {"type": "integer"},
                    "chunk_index": {"type": "integer"},
                    "title": {"type": "text"},
                    "text": {"type": "text"},
                    "classification": {"type": "keyword"},
                    "source_uri": {"type": "keyword"},
                    "embedding": {
                        "type": "knn_vector",
                        "dimension": dim,
                        "method": {
                            "name": "hnsw",
                            "space_type": space_type,
                            "engine": engine,
                        },
                    },
                }
            },
        }

    def ensure_index_mapping(self) -> None:
        """Idempotently create or validate OpenSearch index mapping before writes/reads."""
        with self._lock:
            if self._mapping_ensured:
                return

        index_name = self._settings.opensearch_index
        desired = self.build_index_definition()
        desired_props = desired["mappings"]["properties"]
        desired_dim = desired_props["embedding"]["dimension"]

        status, existing = self._raw_request("GET", f"/{index_name}", allow_404=True)
        if status == 404:
            self._signed_request("PUT", f"/{index_name}", body=json.dumps(desired))
        else:
            idx_meta = existing.get(index_name, existing)
            props = idx_meta.get("mappings", {}).get("properties", {})
            emb_map = props.get("embedding", {})
            desired_engine = desired_props["embedding"]["method"]["engine"]
            existing_engine = emb_map.get("method", {}).get("engine")
            if emb_map and (
                emb_map.get("type") != "knn_vector"
                or emb_map.get("dimension") != desired_dim
                or (existing_engine and existing_engine != desired_engine)
            ):
                raise IndexUnavailableError(
                    f"OpenSearch index '{index_name}' mapping mismatch for 'embedding': {emb_map}"
                )
            for kw_field in ("tenant_id", "classification", "doc_id"):
                if kw_field in props and props[kw_field].get("type") != "keyword":
                    raise IndexUnavailableError(
                        f"OpenSearch index '{index_name}' field '{kw_field}' must be keyword"
                    )
            missing_props = {k: v for k, v in desired_props.items() if k not in props}
            if missing_props:
                self._signed_request(
                    "PUT",
                    f"/{index_name}/_mapping",
                    body=json.dumps({"properties": missing_props}),
                )

        with self._lock:
            self._mapping_ensured = True

    def upsert_document_chunks(
        self,
        tenant_id: str,
        doc_id: str,
        chunks: list[IndexedChunk],
    ) -> int:
        if not self.is_available():
            raise IndexUnavailableError("OpenSearch vector index backend unavailable")
        self.ensure_index_mapping()

        index_name = self._settings.opensearch_index
        key = (tenant_id, doc_id)
        new_ids = [c.chunk_id for c in chunks]
        if chunks:
            lines: list[str] = []
            for chunk in chunks:
                lines.append(json.dumps({"index": {"_index": index_name, "_id": chunk.chunk_id}}))
                lines.append(
                    json.dumps(
                        {
                            "chunk_id": chunk.chunk_id,
                            "tenant_id": chunk.tenant_id,
                            "doc_id": chunk.doc_id,
                            "doc_version": chunk.doc_version,
                            "chunk_index": chunk.chunk_index,
                            "title": chunk.title,
                            "text": chunk.text,
                            "classification": chunk.classification,
                            "source_uri": chunk.source_uri,
                            "embedding": list(chunk.embedding),
                        }
                    )
                )
            ndjson_body = "\n".join(lines) + "\n"

            resp = self._signed_request(
                "POST",
                f"/{index_name}/_bulk?refresh=true",
                body=ndjson_body,
                content_type="application/x-ndjson",
            )
            if resp.get("errors"):
                raise IndexUnavailableError("OpenSearch bulk indexing reported item errors")

        # Write-before-delete: retry stale-chunk purge and fail loudly if deletion stays incomplete
        bool_query: dict[str, Any] = {
            "filter": [
                {"term": {"tenant_id": tenant_id}},
                {"term": {"doc_id": doc_id}},
            ]
        }
        if new_ids:
            bool_query["must_not"] = [{"ids": {"values": new_ids}}]
        delete_query = {"query": {"bool": bool_query}}

        stale_deleted = 0
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                del_resp = self._signed_request(
                    "POST",
                    f"/{index_name}/_delete_by_query?refresh=true&conflicts=proceed",
                    body=json.dumps(delete_query),
                    content_type="application/json",
                )
                if del_resp.get("failures"):
                    raise IndexUnavailableError(
                        f"OpenSearch delete_by_query partial failures: {del_resp['failures']}"
                    )
                stale_deleted = int(del_resp.get("deleted", 0))
                last_err = None
                break
            except IndexUnavailableError as exc:
                last_err = exc
                if attempt < 2:
                    time.sleep(0.01 * (attempt + 1))
        if last_err is not None:
            raise last_err

        with self._lock:
            if new_ids:
                self._known_chunk_ids[key] = new_ids
            else:
                self._known_chunk_ids.pop(key, None)
        return stale_deleted

    def latest_document_version(self, tenant_id: str, doc_id: str) -> int:
        """Return the highest indexed version of a document, or 0 when it is not indexed."""
        self.ensure_index_mapping()
        index_name = self._settings.opensearch_index
        return self._latest_doc_versions(index_name, tenant_id, [doc_id]).get(doc_id, 0)

    def _latest_doc_versions(
        self, index_name: str, tenant_id: str, doc_ids: list[str]
    ) -> dict[str, int]:
        """Resolve latest doc_version across all classifications so stale versions cannot leak."""
        if not doc_ids:
            return {}
        agg_query = {
            "size": 0,
            "query": {
                "bool": {
                    "filter": [
                        {"term": {"tenant_id": tenant_id}},
                        {"terms": {"doc_id": sorted(set(doc_ids))}},
                    ]
                }
            },
            "aggs": {
                "by_doc": {
                    "terms": {"field": "doc_id", "size": len(set(doc_ids))},
                    "aggs": {"max_ver": {"max": {"field": "doc_version"}}},
                }
            },
        }
        resp = self._signed_request(
            "POST",
            f"/{index_name}/_search",
            body=json.dumps(agg_query),
            content_type="application/json",
        )
        buckets = resp.get("aggregations", {}).get("by_doc", {}).get("buckets", [])
        latest: dict[str, int] = {}
        for bucket in buckets:
            did = str(bucket.get("key", ""))
            max_val = bucket.get("max_ver", {}).get("value")
            if did and max_val is not None:
                latest[did] = int(max_val)
        return latest

    def search(
        self,
        tenant_id: str,
        query_vector: tuple[float, ...],
        allowed_classifications: set[ClassificationLevel],
        top_k: int,
        min_similarity: float,
    ) -> list[tuple[IndexedChunk, float]]:
        if not self.is_available():
            raise IndexUnavailableError("OpenSearch vector index backend unavailable")
        if not allowed_classifications:
            return []
        self.ensure_index_mapping()

        index_name = self._settings.opensearch_index
        _, space_type = _resolve_opensearch_engine_and_space(self._settings.opensearch_version)
        os_min_score = (
            cos_sim_to_opensearch_min_score(min_similarity)
            if space_type == "cosinesimil"
            else min_similarity
        )
        # Filter sits inside knn clause for lucene/faiss efficient k-NN pre-filtering
        query_body = {
            "size": top_k,
            "min_score": os_min_score,
            "query": {
                "knn": {
                    "embedding": {
                        "vector": list(query_vector),
                        "k": top_k,
                        "filter": {
                            "bool": {
                                "filter": [
                                    {"term": {"tenant_id": tenant_id}},
                                    {
                                        "terms": {
                                            "classification": sorted(allowed_classifications)
                                        }
                                    },
                                ]
                            }
                        },
                    }
                }
            },
        }
        resp = self._signed_request(
            "POST",
            f"/{index_name}/_search",
            body=json.dumps(query_body),
            content_type="application/json",
        )

        hits = resp.get("hits", {}).get("hits", [])
        hit_doc_ids = [
            str(h.get("_source", {}).get("doc_id", ""))
            for h in hits
            if h.get("_source", {}).get("doc_id")
        ]
        latest_versions = self._latest_doc_versions(index_name, tenant_id, hit_doc_ids)

        results: list[tuple[IndexedChunk, float]] = []
        for hit in hits:
            src = hit.get("_source", {})
            raw_score = float(hit.get("_score", 0.0))
            score = (
                opensearch_cosinesimil_to_cos_sim(raw_score)
                if space_type == "cosinesimil"
                else raw_score
            )
            if src.get("tenant_id") != tenant_id:
                continue
            doc_id = str(src["doc_id"])
            doc_ver = int(src.get("doc_version", 1))
            if doc_id in latest_versions and doc_ver < latest_versions[doc_id]:
                continue
            classification = src.get("classification")
            if classification not in allowed_classifications:
                continue
            if score < min_similarity:
                continue
            chunk = IndexedChunk(
                chunk_id=str(src.get("chunk_id", hit.get("_id", ""))),
                tenant_id=str(src["tenant_id"]),
                doc_id=str(src["doc_id"]),
                doc_version=int(src.get("doc_version", 1)),
                chunk_index=int(src.get("chunk_index", 0)),
                title=str(src.get("title", "")),
                text=str(src.get("text", "")),
                classification=classification,
                source_uri=str(src.get("source_uri", "")),
                embedding=tuple(float(x) for x in src.get("embedding", ())),
            )
            results.append((chunk, score))

        results.sort(key=lambda pair: (-pair[1], pair[0].chunk_id))
        return results[:top_k]

    def count(self) -> int:
        if self.is_available() and self._settings.opensearch_endpoint:
            try:
                resp = self._signed_request("GET", f"/{self._settings.opensearch_index}/_count")
                return int(resp.get("count", 0))
            except IndexUnavailableError:
                pass
        with self._lock:
            return sum(len(ids) for ids in self._known_chunk_ids.values())
