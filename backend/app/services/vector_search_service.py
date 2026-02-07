from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from typing import Any

import vertexai
from google.cloud import aiplatform

from app.models.schemas import DocumentChunk

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    chunk_id: str
    score: float


class VertexVectorSearchService:
    def __init__(
        self,
        project_id: str,
        region: str,
        use_vertex_vector_search: bool,
        index_name: str,
        index_endpoint_name: str,
        deployed_index_id: str,
    ) -> None:
        self._project_id = project_id
        self._region = region
        self._use_vertex_vector_search = use_vertex_vector_search
        self._index_name = index_name
        self._index_endpoint_name = index_endpoint_name
        self._deployed_index_id = deployed_index_id

        self._memory_index: dict[str, tuple[list[float], dict[str, Any]]] = {}
        self._vertex_initialized = False

    def upsert_chunks(self, chunks: list[DocumentChunk]) -> str:
        if not chunks:
            return "no_chunks"

        for chunk in chunks:
            if chunk.embedding:
                self._memory_index[chunk.chunk_id] = (
                    chunk.embedding,
                    {
                        "document_id": chunk.document_id,
                        "source_uri": chunk.source_uri,
                        "text": chunk.text,
                        "metadata": chunk.metadata,
                        "rbac_tags": chunk.rbac_tags,
                    },
                )

        if not self._use_vertex_vector_search:
            return "memory_only"

        if not self._index_name:
            return "missing_index_name_fallback_memory"

        try:
            self._init_vertex()
            index = aiplatform.MatchingEngineIndex(index_name=self._index_name)
            datapoints: list[dict[str, Any]] = []
            for chunk in chunks:
                if not chunk.embedding:
                    continue
                datapoints.append(
                    {
                        "datapoint_id": chunk.chunk_id,
                        "feature_vector": chunk.embedding,
                        "restricts": [
                            {
                                "namespace": "rbac",
                                "allow_list": chunk.rbac_tags or ["public"],
                            }
                        ],
                    }
                )

            if datapoints and hasattr(index, "upsert_datapoints"):
                index.upsert_datapoints(datapoints=datapoints)
                return "vertex_upserted"
            return "vertex_index_missing_upsert_api_fallback_memory"
        except Exception as exc:
            logger.warning("Vertex upsert failed, using memory fallback: %s", exc)
            return "vertex_upsert_failed_fallback_memory"

    def search(self, query_embedding: list[float], top_k: int) -> list[SearchResult]:
        if self._use_vertex_vector_search and self._index_endpoint_name and self._deployed_index_id:
            try:
                self._init_vertex()
                endpoint = aiplatform.MatchingEngineIndexEndpoint(
                    index_endpoint_name=self._index_endpoint_name
                )
                response = endpoint.find_neighbors(
                    deployed_index_id=self._deployed_index_id,
                    queries=[query_embedding],
                    num_neighbors=top_k,
                )
                neighbors = response[0] if response else []
                results: list[SearchResult] = []
                for neighbor in neighbors:
                    chunk_id = getattr(neighbor, "id", None) or getattr(neighbor, "datapoint_id", "")
                    distance = getattr(neighbor, "distance", None)
                    score = 1.0 - float(distance) if distance is not None else 0.0
                    if chunk_id:
                        results.append(SearchResult(chunk_id=chunk_id, score=score))
                if results:
                    return results
            except Exception as exc:
                logger.warning("Vertex search failed, using memory fallback: %s", exc)

        return self._memory_search(query_embedding, top_k)

    def get_memory_chunk_rows(self, chunk_ids: list[str]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for chunk_id in chunk_ids:
            payload = self._memory_index.get(chunk_id)
            if not payload:
                continue
            _, data = payload
            rows.append(
                {
                    "chunk_id": chunk_id,
                    "document_id": data["document_id"],
                    "source_uri": data["source_uri"],
                    "text": data["text"],
                    "metadata": data["metadata"],
                    "rbac_tags": data["rbac_tags"],
                }
            )
        return rows

    def _init_vertex(self) -> None:
        if self._vertex_initialized:
            return
        if not self._project_id:
            return
        vertexai.init(project=self._project_id, location=self._region)
        aiplatform.init(project=self._project_id, location=self._region)
        self._vertex_initialized = True

    def _memory_search(self, query_embedding: list[float], top_k: int) -> list[SearchResult]:
        scored: list[SearchResult] = []
        for chunk_id, (embedding, _) in self._memory_index.items():
            score = self._cosine_similarity(query_embedding, embedding)
            scored.append(SearchResult(chunk_id=chunk_id, score=score))
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:top_k]

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)