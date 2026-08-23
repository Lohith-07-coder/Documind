import logging
from typing import Dict, Any
from fastapi import APIRouter, status
from pydantic import BaseModel

from app.config import settings
from app.retrieval.vector_store import get_vector_store
from app.retrieval.bm25 import get_bm25_retriever
from app.retrieval.reranker import get_reranker
from app.generation.llm import get_llm_provider

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="",
    tags=["health"]
)


class HealthResponse(BaseModel):
    status: str = "healthy"
    service: str = "DocuMind"
    version: str
    project_name: str
    environment: str


class ReadinessResponse(BaseModel):
    status: str
    components: Dict[str, str]
    vector_chunks_total: int


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Liveness Health Check",
    description="Returns HTTP 200 OK if the FastAPI backend service is running."
)
async def health_check():
    return HealthResponse(
        status="healthy",
        service="DocuMind",
        version=settings.VERSION,
        project_name=settings.PROJECT_NAME,
        environment=settings.ENVIRONMENT
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    status_code=status.HTTP_200_OK,
    summary="Readiness Health Check",
    description="Verifies operational readiness of FAISS vector store, BM25 index, Cross-Encoder, and LLM provider."
)
async def readiness_check():
    component_statuses = {}
    is_ready = True

    # 1. Vector Store check
    try:
        store = get_vector_store(settings.VECTOR_STORE_DIR)
        component_statuses["faiss_vector_store"] = "healthy"
        chunks_count = store.total_chunks
    except Exception as e:
        logger.error(f"Vector store readiness check failed: {e}")
        component_statuses["faiss_vector_store"] = f"unhealthy: {str(e)}"
        chunks_count = 0
        is_ready = False

    # 2. BM25 Retriever check
    try:
        _ = get_bm25_retriever()
        component_statuses["bm25_retriever"] = "healthy"
    except Exception as e:
        logger.error(f"BM25 readiness check failed: {e}")
        component_statuses["bm25_retriever"] = f"unhealthy: {str(e)}"
        is_ready = False

    # 3. Cross-Encoder Reranker check
    try:
        reranker = get_reranker()
        if reranker.model is not None:
            component_statuses["cross_encoder_reranker"] = "healthy"
        else:
            component_statuses["cross_encoder_reranker"] = "degraded (fallback to base retrieval)"
    except Exception as e:
        logger.warning(f"Reranker readiness check warning: {e}")
        component_statuses["cross_encoder_reranker"] = "degraded"

    # 4. LLM Provider check
    try:
        _ = get_llm_provider()
        component_statuses["llm_provider"] = "healthy"
    except Exception as e:
        logger.error(f"LLM provider readiness check failed: {e}")
        component_statuses["llm_provider"] = f"unhealthy: {str(e)}"
        is_ready = False

    final_status = "ready" if is_ready else "degraded"

    return ReadinessResponse(
        status=final_status,
        components=component_statuses,
        vector_chunks_total=chunks_count
    )
