from __future__ import annotations

import logging
from datetime import datetime
from uuid import uuid4

from app.models.schemas import DocumentRecord, IngestRequest, IngestStatusResponse
from app.services.bigquery_service import BigQueryService
from app.services.chunking_service import ChunkingService
from app.services.document_ai_service import DocumentAIService
from app.services.embedding_service import EmbeddingService
from app.services.vector_search_service import VertexVectorSearchService

logger = logging.getLogger(__name__)


class IngestionService:
    def __init__(
        self,
        document_ai_service: DocumentAIService,
        chunking_service: ChunkingService,
        embedding_service: EmbeddingService,
        vector_service: VertexVectorSearchService,
        bigquery_service: BigQueryService,
    ) -> None:
        self._document_ai_service = document_ai_service
        self._chunking_service = chunking_service
        self._embedding_service = embedding_service
        self._vector_service = vector_service
        self._bigquery_service = bigquery_service

        self._jobs: dict[str, IngestStatusResponse] = {}

    def ingest(self, request: IngestRequest) -> IngestStatusResponse:
        job_id = str(uuid4())
        document_id = request.metadata.get("document_id") or str(uuid4())

        self._jobs[job_id] = IngestStatusResponse(
            job_id=job_id,
            document_id=document_id,
            status="processing",
            stage="parsing",
            processed_chunks=0,
        )

        try:
            parsed = self._document_ai_service.parse(request.source_uri, request.doc_type)
            self._jobs[job_id].stage = "chunking"

            document = DocumentRecord(
                document_id=document_id,
                source_uri=request.source_uri,
                doc_type=request.doc_type,
                metadata={**request.metadata, **parsed.metadata},
                rbac_tags=request.rbac_tags,
                created_at=datetime.utcnow(),
            )
            self._bigquery_service.save_document(document)

            chunks = self._chunking_service.chunk_text(
                document_id=document_id,
                source_uri=request.source_uri,
                text=parsed.text,
                metadata=document.metadata,
                rbac_tags=request.rbac_tags,
            )

            if chunks:
                embeddings = self._embedding_service.embed_texts([chunk.text for chunk in chunks])
                for chunk, embedding in zip(chunks, embeddings):
                    chunk.embedding = embedding

            self._jobs[job_id].stage = "storage"
            self._bigquery_service.save_chunks(chunks)

            self._jobs[job_id].stage = "indexing"
            vector_status = self._vector_service.upsert_chunks(chunks)

            self._jobs[job_id] = IngestStatusResponse(
                job_id=job_id,
                document_id=document_id,
                status="completed",
                stage=vector_status,
                processed_chunks=len(chunks),
            )
        except Exception as exc:
            logger.exception("Ingestion failed")
            self._jobs[job_id] = IngestStatusResponse(
                job_id=job_id,
                document_id=document_id,
                status="failed",
                stage="error",
                processed_chunks=0,
                error=str(exc),
            )

        return self._jobs[job_id]

    def get_job_status(self, job_id: str) -> IngestStatusResponse:
        status = self._jobs.get(job_id)
        if not status:
            raise KeyError(f"Unknown ingestion job_id: {job_id}")
        return status

    def list_documents(self, limit: int = 100) -> list[dict[str, Any]]:
        return self._bigquery_service.list_documents(limit)