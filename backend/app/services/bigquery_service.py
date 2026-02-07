from __future__ import annotations

import json
import logging
from datetime import date, datetime
from statistics import quantiles
from typing import Any

from google.cloud import bigquery

from app.models.schemas import DocumentChunk, DocumentRecord, FeedbackRequest, QueryLogRecord

logger = logging.getLogger(__name__)


class BigQueryService:
    def __init__(self, project_id: str, dataset_id: str, use_bigquery: bool) -> None:
        self._project_id = project_id
        self._dataset_id = dataset_id
        self._use_bigquery = use_bigquery and bool(project_id)
        self._client: bigquery.Client | None = None

        self._documents: dict[str, dict[str, Any]] = {}
        self._chunks: dict[str, dict[str, Any]] = {}
        self._query_logs: list[dict[str, Any]] = []
        self._feedback: list[dict[str, Any]] = []

        if self._use_bigquery:
            try:
                self._client = bigquery.Client(project=project_id)
            except Exception as exc:
                logger.warning("BigQuery client init failed, using memory mode: %s", exc)
                self._client = None

    def save_document(self, document: DocumentRecord) -> None:
        row = document.model_dump(mode="json")
        self._documents[document.document_id] = row

        if self._client:
            self._insert_rows("documents", [row])

    def save_chunks(self, chunks: list[DocumentChunk]) -> None:
        rows = []
        for chunk in chunks:
            row = {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "source_uri": chunk.source_uri,
                "text": chunk.text,
                "text_preview": chunk.text[:1000],
                "metadata_json": json.dumps(chunk.metadata),
                "rbac_tags_json": json.dumps(chunk.rbac_tags),
                "embedding": chunk.embedding or [],
            }
            self._chunks[chunk.chunk_id] = {
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "source_uri": chunk.source_uri,
                "text": chunk.text,
                "metadata": chunk.metadata,
                "rbac_tags": chunk.rbac_tags,
            }
            rows.append(row)

        if self._client and rows:
            self._insert_rows("chunks_metadata", rows)

    def get_chunk_rows(self, chunk_ids: list[str]) -> list[dict[str, Any]]:
        if not chunk_ids:
            return []

        if self._client:
            try:
                query = f"""
                SELECT
                  chunk_id,
                  document_id,
                  source_uri,
                  text,
                  text_preview,
                  metadata_json,
                  rbac_tags_json
                FROM `{self._project_id}.{self._dataset_id}.chunks_metadata`
                WHERE chunk_id IN UNNEST(@chunk_ids)
                """
                job_config = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ArrayQueryParameter("chunk_ids", "STRING", chunk_ids)
                    ]
                )
                rows = self._client.query(query, job_config=job_config).result()
                parsed: list[dict[str, Any]] = []
                for row in rows:
                    parsed.append(
                        {
                            "chunk_id": row["chunk_id"],
                            "document_id": row["document_id"],
                            "source_uri": row["source_uri"],
                            "text": row["text"] or row["text_preview"],
                            "metadata": json.loads(row["metadata_json"] or "{}"),
                            "rbac_tags": json.loads(row["rbac_tags_json"] or "[]"),
                        }
                    )
                if parsed:
                    return parsed
            except Exception as exc:
                logger.warning("Chunk metadata query failed, falling back to memory: %s", exc)

        return [self._chunks[item] for item in chunk_ids if item in self._chunks]

    def find_chunks_by_document(self, document_id: str, limit: int = 20) -> list[dict[str, Any]]:
        if self._client:
            try:
                query = f"""
                SELECT chunk_id, document_id, source_uri, text, text_preview, metadata_json, rbac_tags_json
                FROM `{self._project_id}.{self._dataset_id}.chunks_metadata`
                WHERE document_id = @document_id
                LIMIT @limit
                """
                job_config = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("document_id", "STRING", document_id),
                        bigquery.ScalarQueryParameter("limit", "INT64", limit),
                    ]
                )
                rows = self._client.query(query, job_config=job_config).result()
                return [
                    {
                        "chunk_id": row["chunk_id"],
                        "document_id": row["document_id"],
                        "source_uri": row["source_uri"],
                        "text": row["text"] or row["text_preview"],
                        "metadata": json.loads(row["metadata_json"] or "{}"),
                        "rbac_tags": json.loads(row["rbac_tags_json"] or "[]"),
                    }
                    for row in rows
                ]
            except Exception as exc:
                logger.warning("Document chunk query failed, falling back to memory: %s", exc)

        values = [row for row in self._chunks.values() if row["document_id"] == document_id]
        return values[:limit]

    def find_document_by_source_uri(self, source_uri: str) -> dict[str, Any] | None:
        if self._client:
            try:
                query = f"""
                SELECT document_id, source_uri, doc_type, owner, metadata, rbac_tags, created_at
                FROM `{self._project_id}.{self._dataset_id}.documents`
                WHERE source_uri = @source_uri
                LIMIT 1
                """
                job_config = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("source_uri", "STRING", source_uri)
                    ]
                )
                rows = list(self._client.query(query, job_config=job_config).result())
                if rows:
                    row = rows[0]
                    return {
                        "document_id": row["document_id"],
                        "source_uri": row["source_uri"],
                        "doc_type": row["doc_type"],
                        "owner": row["owner"],
                        "metadata": row["metadata"] or {},
                        "rbac_tags": row["rbac_tags"] or [],
                        "created_at": row["created_at"],
                    }
            except Exception as exc:
                logger.warning("Document lookup by source_uri failed: %s", exc)

        for row in self._documents.values():
            if row["source_uri"] == source_uri:
                return row
        return None

    def list_documents(self, limit: int = 100) -> list[dict[str, Any]]:
        if self._client:
            try:
                query = f"""
                SELECT document_id, source_uri, doc_type, owner, metadata, rbac_tags, created_at
                FROM `{self._project_id}.{self._dataset_id}.documents`
                ORDER BY created_at DESC
                LIMIT @limit
                """
                job_config = bigquery.QueryJobConfig(
                    query_parameters=[
                        bigquery.ScalarQueryParameter("limit", "INT64", limit)
                    ]
                )
                rows = self._client.query(query, job_config=job_config).result()
                return [
                    {
                        "document_id": row["document_id"],
                        "source_uri": row["source_uri"],
                        "doc_type": row["doc_type"],
                        "owner": row["owner"],
                        "metadata": row["metadata"] or {},
                        "rbac_tags": row["rbac_tags"] or [],
                        "created_at": row["created_at"],
                    }
                    for row in rows
                ]
            except Exception as exc:
                logger.warning("List documents failed, falling back to memory: %s", exc)

        return sorted(
            list(self._documents.values()),
            key=lambda x: x.get("created_at", datetime.min),
            reverse=True,
        )[:limit]

    def save_query_log(self, record: QueryLogRecord) -> None:
        row = record.model_dump(mode="json")
        self._query_logs.append(row)

        if self._client:
            self._insert_rows("query_logs", [row])

    def save_feedback(self, feedback_id: str, request: FeedbackRequest) -> None:
        row = {
            "feedback_id": feedback_id,
            **request.model_dump(mode="json"),
            "created_at": datetime.utcnow().isoformat(),
        }
        self._feedback.append(row)
        if self._client:
            self._insert_rows("feedback_events", [row])

    def eval_metrics(self, start_date: date, end_date: date) -> dict[str, Any]:
        logs = [
            row
            for row in self._query_logs
            if start_date
            <= (
                datetime.fromisoformat(row["created_at"]).date()
                if isinstance(row.get("created_at"), str)
                else row["created_at"].date()
            )
            <= end_date
        ]

        if not logs:
            return {
                "retrieval_precision_at_k": 0.0,
                "groundedness": 0.0,
                "p95_latency_ms": 0.0,
                "cost_per_100_queries_usd": 0.0,
                "sample_size": 0,
            }

        precision = sum(1.0 if row["citations"] else 0.0 for row in logs) / len(logs)
        groundedness = sum(float(row["groundedness"]) for row in logs) / len(logs)
        latencies = [float(row["latency_ms"]) for row in logs]
        if len(latencies) >= 20:
            p95 = quantiles(latencies, n=20)[18]
        else:
            p95 = max(latencies)

        total_cost = sum(float(row["estimated_cost_usd"]) for row in logs)
        cost_per_100 = (total_cost / len(logs)) * 100.0

        return {
            "retrieval_precision_at_k": round(precision, 4),
            "groundedness": round(groundedness, 4),
            "p95_latency_ms": round(p95, 2),
            "cost_per_100_queries_usd": round(cost_per_100, 4),
            "sample_size": len(logs),
        }

    def _insert_rows(self, table_name: str, rows: list[dict[str, Any]]) -> None:
        if not self._client:
            return
        table_ref = f"{self._project_id}.{self._dataset_id}.{table_name}"
        try:
            errors = self._client.insert_rows_json(table=table_ref, json_rows=rows)
            if errors:
                logger.warning("BigQuery insert errors on %s: %s", table_name, errors)
        except Exception as exc:
            logger.warning("BigQuery insert failed for %s: %s", table_name, exc)
