from __future__ import annotations

from functools import lru_cache

from app.core.config import Settings, get_settings
from app.services.authz_service import AuthzService
from app.services.bigquery_service import BigQueryService
from app.services.cache_service import CacheService
from app.services.chunking_service import ChunkingService
from app.services.document_ai_service import DocumentAIService
from app.services.embedding_service import EmbeddingService
from app.services.eval_service import EvalService
from app.services.extractor_service import ExtractorService
from app.services.feedback_service import FeedbackService
from app.services.gemini_service import GeminiService
from app.services.guardrail_service import GuardrailService
from app.services.ingestion_service import IngestionService
from app.services.rag_service import RagService
from app.services.schema_registry_service import SchemaRegistryService
from app.services.vector_search_service import VertexVectorSearchService


@lru_cache
def get_authz_service() -> AuthzService:
    settings = get_settings()
    return AuthzService(settings.role_policy_json)


@lru_cache
def get_bigquery_service() -> BigQueryService:
    settings = get_settings()
    return BigQueryService(
        project_id=settings.google_cloud_project,
        dataset_id=settings.bigquery_dataset,
        use_bigquery=settings.use_bigquery,
    )


@lru_cache
def get_cache_service() -> CacheService:
    settings = get_settings()
    return CacheService(redis_url=settings.redis_url, ttl_seconds=settings.cache_ttl_seconds)


@lru_cache
def get_document_ai_service() -> DocumentAIService:
    settings = get_settings()
    return DocumentAIService(
        project_id=settings.google_cloud_project,
        location=settings.document_ai_location,
        processor_id=settings.document_ai_processor_id,
    )


@lru_cache
def get_chunking_service() -> ChunkingService:
    settings = get_settings()
    return ChunkingService(
        max_chunk_tokens=settings.max_chunk_tokens,
        chunk_overlap_tokens=settings.chunk_overlap_tokens,
    )


@lru_cache
def get_embedding_service() -> EmbeddingService:
    settings = get_settings()
    return EmbeddingService(
        project_id=settings.google_cloud_project,
        region=settings.google_cloud_region,
        model_name=settings.embedding_model,
        use_mock_embeddings=settings.use_mock_embeddings,
    )


@lru_cache
def get_vector_service() -> VertexVectorSearchService:
    settings = get_settings()
    return VertexVectorSearchService(
        project_id=settings.google_cloud_project,
        region=settings.google_cloud_region,
        use_vertex_vector_search=settings.use_vertex_vector_search,
        index_name=settings.vector_index_name,
        index_endpoint_name=settings.vector_index_endpoint_name,
        deployed_index_id=settings.vector_deployed_index_id,
    )


@lru_cache
def get_gemini_service() -> GeminiService:
    settings = get_settings()
    return GeminiService(
        project_id=settings.google_cloud_project,
        region=settings.google_cloud_region,
        model_name=settings.gemini_model,
        use_mock_llm=settings.use_mock_llm,
    )


@lru_cache
def get_guardrail_service() -> GuardrailService:
    settings = get_settings()
    return GuardrailService(settings.prompt_injection_blocklist)


@lru_cache
def get_ingestion_service() -> IngestionService:
    return IngestionService(
        document_ai_service=get_document_ai_service(),
        chunking_service=get_chunking_service(),
        embedding_service=get_embedding_service(),
        vector_service=get_vector_service(),
        bigquery_service=get_bigquery_service(),
    )


@lru_cache
def get_rag_service() -> RagService:
    settings = get_settings()
    return RagService(
        cache_service=get_cache_service(),
        embedding_service=get_embedding_service(),
        vector_service=get_vector_service(),
        bigquery_service=get_bigquery_service(),
        gemini_service=get_gemini_service(),
        authz_service=get_authz_service(),
        guardrail_service=get_guardrail_service(),
        default_top_k=settings.default_top_k,
        max_context_chunks=settings.max_context_chunks,
    )


@lru_cache
def get_schema_registry() -> SchemaRegistryService:
    return SchemaRegistryService()


@lru_cache
def get_extractor_service() -> ExtractorService:
    return ExtractorService(
        schema_registry=get_schema_registry(),
        gemini_service=get_gemini_service(),
        bigquery_service=get_bigquery_service(),
    )


@lru_cache
def get_feedback_service() -> FeedbackService:
    return FeedbackService(bigquery_service=get_bigquery_service())


@lru_cache
def get_eval_service() -> EvalService:
    return EvalService(bigquery_service=get_bigquery_service())