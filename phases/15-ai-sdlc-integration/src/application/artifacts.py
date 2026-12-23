"""Immutable versioned artifact manifest management backed by S3 / LocalStack."""

import hashlib
import json
import uuid
from typing import Any

from handlers.localstack_clients import LocalPlatformAdapter

from application.contracts import ArtifactManifest


class ImmutableArtifactError(ValueError):
    """Raised when attempting to overwrite an immutable manifest with mismatched checksum."""


class MalformedArtifactError(ValueError):
    """Raised when candidate artifact payload or manifest integrity fails validation."""


class ArtifactStore:
    """Stores, hashes, versions, and verifies candidate artifact manifests."""

    def __init__(self, adapter: LocalPlatformAdapter) -> None:
        self.adapter = adapter
        self._manifests: dict[str, ArtifactManifest] = {}
        self._manifest_keys: dict[str, str] = {}

    def store_manifest(
        self,
        *,
        candidate_id: str,
        prompt_version: str,
        model_version: str,
        build_id: str,
        payload: dict[str, Any],
        simulate_malformed: bool = False,
        simulate_storage_unavailable: bool = False,
        simulate_access_denied: bool = False,
    ) -> ArtifactManifest:
        """Persist immutable artifact payload + manifest and verify digest."""
        if simulate_malformed or not isinstance(payload, dict) or not payload:
            raise MalformedArtifactError(
                "MALFORMED_ARTIFACT: candidate artifact payload is missing or malformed"
            )

        canonical = json.dumps(
            {
                "candidate_id": candidate_id,
                "prompt_version": prompt_version,
                "model_version": model_version,
                "build_id": build_id,
                "payload": payload,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()

        artifact_key = f"candidates/{candidate_id}/{build_id}/artifact.json"
        if artifact_key in self._manifests:
            existing = self._manifests[artifact_key]
            if existing.sha256_checksum != digest:
                raise ImmutableArtifactError(
                    f"IMMUTABLE_ARTIFACT_VIOLATION: {artifact_key} already finalized"
                )
            return existing

        s3_uri = self.adapter.put_s3_object(
            key=artifact_key,
            data=canonical,
            simulate_unavailable=simulate_storage_unavailable,
            simulate_access_denied=simulate_access_denied,
        )
        evidence_uri = (
            f"s3://{self.adapter.bucket_name}/candidates/{candidate_id}/{build_id}/eval.json"
        )
        manifest = ArtifactManifest(
            manifest_id=f"man-{uuid.uuid4().hex[:10]}",
            candidate_id=candidate_id,
            prompt_version=prompt_version,
            model_version=model_version,
            build_id=build_id,
            sha256_checksum=digest,
            s3_uri=s3_uri,
            evaluation_evidence_uri=evidence_uri,
        )
        self._manifests[artifact_key] = manifest
        self._manifest_keys[manifest.manifest_id] = artifact_key
        return manifest

    def verify_integrity(self, manifest_id: str) -> bool:
        """Re-read artifact bytes from S3 and validate SHA-256 digest."""
        key = self._manifest_keys.get(manifest_id)
        if not key or key not in self._manifests:
            raise MalformedArtifactError(f"MALFORMED_ARTIFACT: unknown manifest '{manifest_id}'")
        manifest = self._manifests[key]
        raw = self.adapter.get_s3_object(key=key)
        actual = hashlib.sha256(raw).hexdigest()
        if actual != manifest.sha256_checksum:
            raise MalformedArtifactError(f"MALFORMED_ARTIFACT: checksum mismatch for {manifest_id}")
        return True
