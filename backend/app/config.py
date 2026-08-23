import json
from typing import List, Union, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "DocuMind"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    CORS_ORIGINS: Union[List[str], str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    # Ingestion & PDF Limits
    MAX_UPLOAD_SIZE_MB: int = 20
    ALLOWED_FILE_TYPES: List[str] = [".pdf"]
    ALLOWED_MIME_TYPES: List[str] = ["application/pdf", "application/x-pdf", "application/octet-stream"]

    # Chunking & Embeddings
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    EMBEDDING_MODEL_NAME: str = "all-MiniLM-L6-v2"
    VECTOR_STORE_DIR: str = "data/vector_store"

    # Retrieval & Reranking
    DEFAULT_TOP_K: int = 5
    RETRIEVAL_CANDIDATES: int = 20
    RRF_K: int = 60
    RERANKER_MODEL_NAME: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    SIMILARITY_THRESHOLD: float = 0.20
    MAX_CONTEXT_CHUNKS: int = 5

    # LLM & Generation
    LLM_PROVIDER: str = "mock"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_API_KEY: Optional[str] = None
    LLM_TIMEOUT_SECONDS: float = 15.0
    LLM_MAX_RETRIES: int = 2

    # Observability, Security & Caching
    RATE_LIMIT_UPLOADS_PER_MIN: int = 20
    RATE_LIMIT_QUERIES_PER_MIN: int = 60
    ENABLE_QUERY_CACHE: bool = True
    CACHE_TTL_SECONDS: int = 3600

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, list):
            return v
        return ["http://localhost:5173", "http://127.0.0.1:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
