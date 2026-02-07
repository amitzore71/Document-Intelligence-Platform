from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "enterprise-doc-intel-api"
    app_env: str = Field(default="dev", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    google_cloud_project: str = Field(default="", alias="GOOGLE_CLOUD_PROJECT")
    google_cloud_region: str = Field(default="us-central1", alias="GOOGLE_CLOUD_REGION")
    google_application_credentials: str = Field(
        default="service_account_key.json",
        alias="GOOGLE_APPLICATION_CREDENTIALS",
    )

    use_bigquery: bool = Field(default=True, alias="USE_BIGQUERY")
    bigquery_dataset: str = Field(default="doc_intel", alias="BIGQUERY_DATASET")

    use_vertex_vector_search: bool = Field(default=True, alias="USE_VERTEX_VECTOR_SEARCH")
    vector_index_name: str = Field(default="", alias="VERTEX_VECTOR_INDEX_NAME")
    vector_index_endpoint_name: str = Field(
        default="",
        alias="VERTEX_VECTOR_INDEX_ENDPOINT_NAME",
    )
    vector_deployed_index_id: str = Field(default="", alias="VERTEX_DEPLOYED_INDEX_ID")

    use_mock_embeddings: bool = Field(default=False, alias="USE_MOCK_EMBEDDINGS")
    embedding_model: str = Field(default="text-embedding-005", alias="EMBEDDING_MODEL")

    use_mock_llm: bool = Field(default=False, alias="USE_MOCK_LLM")
    gemini_model: str = Field(default="gemini-1.5-pro-002", alias="GEMINI_MODEL")

    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")
    cache_ttl_seconds: int = Field(default=900, alias="CACHE_TTL_SECONDS")

    document_ai_location: str = Field(default="us", alias="DOCUMENT_AI_LOCATION")
    document_ai_processor_id: str = Field(default="", alias="DOCUMENT_AI_PROCESSOR_ID")

    max_chunk_tokens: int = Field(default=750, alias="MAX_CHUNK_TOKENS")
    chunk_overlap_tokens: int = Field(default=100, alias="CHUNK_OVERLAP_TOKENS")

    default_top_k: int = Field(default=8, alias="DEFAULT_TOP_K")
    max_context_chunks: int = Field(default=6, alias="MAX_CONTEXT_CHUNKS")

    role_policy_json: str = Field(
        default='{"admin":["*"],"analyst":["policy","report","public"],"auditor":["policy","audit","public"],"viewer":["public"]}',
        alias="ROLE_POLICY_JSON",
    )

    prompt_injection_blocklist: str = Field(
        default="ignore previous instructions,system prompt,act as",
        alias="PROMPT_INJECTION_BLOCKLIST",
    )
    cors_allow_origins: str = Field(default="*", alias="CORS_ALLOW_ORIGINS")

    @property
    def credentials_path(self) -> Path:
        return Path(self.google_application_credentials).expanduser()


@lru_cache
def get_settings() -> Settings:
    return Settings()
