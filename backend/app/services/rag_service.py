from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from app.models.schemas import Citation, QueryLogRecord, RagQueryRequest, RagQueryResponse
from app.services.authz_service import AuthzService
from app.services.bigquery_service import BigQueryService
from app.services.cache_service import CacheService
from app.services.embedding_service import EmbeddingService
from app.services.gemini_service import GeminiService
from app.services.guardrail_service import GuardrailService
from app.services.vector_search_service import VertexVectorSearchService


class RagService:
    def __init__(
        self,
        cache_service: CacheService,
        embedding_service: EmbeddingService,
        vector_service: VertexVectorSearchService,
        bigquery_service: BigQueryService,
        gemini_service: GeminiService,
        authz_service: AuthzService,
        guardrail_service: GuardrailService,
        default_top_k: int,
        max_context_chunks: int,
    ) -> None:
        self._cache_service = cache_service
        self._embedding_service = embedding_service
        self._vector_service = vector_service
        self._bigquery_service = bigquery_service
        self._gemini_service = gemini_service
        self._authz_service = authz_service
        self._guardrail_service = guardrail_service
        self._default_top_k = default_top_k
        self._max_context_chunks = max_context_chunks

    async def query(self, request: RagQueryRequest) -> RagQueryResponse:
        start = time.perf_counter()
        sanitized_question = self._guardrail_service.sanitize_question(request.question)

        cache_key = self._cache_key(request=request, normalized_question=sanitized_question)
        cached = await self._cache_service.get(cache_key)
        if cached:
            response = RagQueryResponse(**cached)
            response.cache_hit = True
            return response

        if self._guardrail_service.detect_prompt_injection(sanitized_question):
            latency_ms = int((time.perf_counter() - start) * 1000)
            blocked = RagQueryResponse(
                answer="The request appears to contain a prompt-injection pattern and was blocked.",
                citations=[],
                confidence=0.0,
                groundedness=1.0,
                latency_ms=latency_ms,
                cache_hit=False,
            )
            await self._cache_service.set(cache_key, blocked.model_dump(mode="json"))
            return blocked

        embedding = self._embedding_service.embed_texts([sanitized_question])[0]
        search_results = self._vector_service.search(embedding, top_k=self._default_top_k)
        candidate_ids = [item.chunk_id for item in search_results]

        chunk_rows = self._bigquery_service.get_chunk_rows(candidate_ids)
        if not chunk_rows:
            chunk_rows = self._vector_service.get_memory_chunk_rows(candidate_ids)

        score_map = {item.chunk_id: item.score for item in search_results}
        authorized_rows = [
            row
            for row in chunk_rows
            if self._authz_service.is_authorized(request.role, list(row.get("rbac_tags", [])))
        ]
        
        # Post-retrieval filtering for document_id
        if "document_id" in request.filters:
            target_doc_id = request.filters["document_id"]
            authorized_rows = [
                row for row in authorized_rows 
                if str(row.get("document_id")) == str(target_doc_id)
            ]
            
        authorized_rows.sort(key=lambda row: score_map.get(row["chunk_id"], 0.0), reverse=True)

        selected = authorized_rows[: self._max_context_chunks]
        context_blocks = [row.get("text", "") for row in selected]
        answer = self._gemini_service.answer(request.question, context_blocks)

        citations: list[Citation] = []
        for row in selected:
            snippet = str(row.get("text", ""))[:320]
            metadata = row.get("metadata") or {}
            citations.append(
                Citation(
                    chunk_id=str(row["chunk_id"]),
                    document_id=str(row["document_id"]),
                    source_uri=str(row["source_uri"]),
                    snippet=snippet,
                    page=metadata.get("page"),
                    section=metadata.get("section"),
                )
            )

        confidence = self._compute_confidence(citations=citations, score_map=score_map)
        groundedness = self._compute_groundedness(answer=answer, citations=citations)
        latency_ms = int((time.perf_counter() - start) * 1000)

        response = RagQueryResponse(
            answer=answer,
            citations=citations,
            confidence=confidence,
            groundedness=groundedness,
            latency_ms=latency_ms,
            cache_hit=False,
        )

        await self._cache_service.set(cache_key, response.model_dump(mode="json"))

        self._bigquery_service.save_query_log(
            QueryLogRecord(
                query_id=response.query_id,
                user_id=request.user_id,
                role=request.role,
                question=request.question,
                answer=response.answer,
                citations=[item.model_dump(mode="json") for item in response.citations],
                confidence=response.confidence,
                groundedness=response.groundedness,
                latency_ms=response.latency_ms,
                cache_hit=False,
                estimated_cost_usd=self._estimate_query_cost(response=response),
            )
        )

        return response

    def _cache_key(self, request: RagQueryRequest, normalized_question: str) -> str:
        payload = {
            "question": normalized_question,
            "role": request.role,
            "filters": request.filters,
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        return f"rag:{digest}"

    def _compute_confidence(self, citations: list[Citation], score_map: dict[str, float]) -> float:
        if not citations:
            return 0.1
        scores = [max(0.0, min(1.0, score_map.get(item.chunk_id, 0.0))) for item in citations]
        retrieval_component = sum(scores) / len(scores)
        citation_component = min(1.0, len(citations) / 4.0)
        return round((0.7 * retrieval_component) + (0.3 * citation_component), 4)

    def _compute_groundedness(self, answer: str, citations: list[Citation]) -> float:
        if not citations:
            return 0.0
        answer_words = set(answer.lower().split())
        evidence_words: set[str] = set()
        for citation in citations:
            evidence_words.update(citation.snippet.lower().split())
        overlap = len(answer_words & evidence_words) / max(1, len(answer_words))
        base = min(1.0, len(citations) / 3.0)
        return round(min(1.0, (0.6 * overlap) + (0.4 * base)), 4)

    def _estimate_query_cost(self, response: RagQueryResponse) -> float:
        # Cost proxy for dashboard trend until billing export integration is enabled.
        answer_tokens = max(1, len(response.answer) // 4)
        citation_tokens = sum(len(c.snippet) // 4 for c in response.citations)
        return round((answer_tokens + citation_tokens) * 0.0000025, 6)