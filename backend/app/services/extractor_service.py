from __future__ import annotations

import json
from typing import Any

from jsonschema import ValidationError, validate

from app.models.schemas import Citation, ExtractRequest, ExtractResponse, FieldCitation
from app.services.bigquery_service import BigQueryService
from app.services.gemini_service import GeminiService
from app.services.schema_registry_service import SchemaRegistryService


class ExtractorService:
    def __init__(
        self,
        schema_registry: SchemaRegistryService,
        gemini_service: GeminiService,
        bigquery_service: BigQueryService,
    ) -> None:
        self._schema_registry = schema_registry
        self._gemini_service = gemini_service
        self._bigquery_service = bigquery_service

    def extract(self, request: ExtractRequest) -> ExtractResponse:
        schema = self._schema_registry.get_schema(request.schema_id)
        chunk_rows = self._load_source_chunks(request)
        source_text = "\n\n".join(row.get("text", "") for row in chunk_rows)

        retries = 0
        validation_status = "failed"
        payload: dict[str, Any] = {}
        previous_payload = None

        while retries <= 2:
            raw = self._gemini_service.extract_json(
                text=source_text,
                schema=schema,
                strict=request.strict,
                repair_payload=previous_payload,
            )
            try:
                payload = json.loads(raw)
                validate(instance=payload, schema=schema)
                validation_status = "valid" if retries == 0 else "repaired"
                break
            except (json.JSONDecodeError, ValidationError):
                previous_payload = raw
                retries += 1
                if not request.strict:
                    break

        citations = self._build_field_citations(payload, chunk_rows)

        return ExtractResponse(
            json_payload=payload,
            validation_status=validation_status,
            field_citations=citations,
            retries=retries,
        )

    def _load_source_chunks(self, request: ExtractRequest) -> list[dict[str, Any]]:
        if request.document_id:
            rows = self._bigquery_service.find_chunks_by_document(request.document_id, limit=20)
            if rows:
                return rows

        if request.source_uri:
            doc = self._bigquery_service.find_document_by_source_uri(request.source_uri)
            if doc:
                rows = self._bigquery_service.find_chunks_by_document(doc["document_id"], limit=20)
                if rows:
                    return rows

        return []

    def _build_field_citations(
        self,
        payload: dict[str, Any],
        chunk_rows: list[dict[str, Any]],
    ) -> list[FieldCitation]:
        if not chunk_rows:
            return []

        first = chunk_rows[0]
        base_citation = Citation(
            chunk_id=str(first["chunk_id"]),
            document_id=str(first["document_id"]),
            source_uri=str(first["source_uri"]),
            snippet=str(first.get("text", ""))[:300],
            page=(first.get("metadata") or {}).get("page"),
            section=(first.get("metadata") or {}).get("section"),
        )

        return [FieldCitation(field=key, citation=base_citation) for key in payload.keys()]