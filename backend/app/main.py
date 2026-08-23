import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.middleware import RequestIDMiddleware, RateLimitingMiddleware
from app.api.health import router as health_router
from app.api.documents import (
    router as documents_router,
    SearchQuery,
    SearchResponse,
    perform_semantic_search,
    QueryRequest,
    QueryResponse,
    perform_rag_query
)
from app.embeddings.embedder import get_embedder
from app.retrieval.vector_store import get_vector_store
from app.retrieval.bm25 import get_bm25_retriever
from app.generation.llm import get_llm_provider

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    App lifespan context manager: Loads FAISS vector store, pre-loads embedding model & LLM provider,
    and builds BM25 keyword index from stored chunks on startup.
    """
    logger.info("Initializing DocuMind service dependencies...")
    try:
        embedder = get_embedder(settings.EMBEDDING_MODEL_NAME)
        vector_store = get_vector_store(settings.VECTOR_STORE_DIR, dimension=embedder.dimension)
        logger.info(f"FAISS Vector Store initialized on startup ({vector_store.total_chunks} total vectors loaded).")

        if vector_store.total_chunks > 0:
            all_chunks = list(vector_store.id_to_metadata.values())
            get_bm25_retriever().build_index(all_chunks)

        from app.retrieval.reranker import get_reranker
        get_reranker()
        get_llm_provider()

    except Exception as e:
        logger.warning(f"Failed to pre-load vector store/retrieval engine on startup: {e}")
    yield
    logger.info("Shutting down DocuMind service.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="DocuMind - Production-Hardened AI Knowledge Assistant RAG API",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Custom Middleware (Order: Outer to Inner)
app.add_middleware(RateLimitingMiddleware)
app.add_middleware(RequestIDMiddleware)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception Handlers
@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    error_code = "BAD_REQUEST" if exc.status_code == 400 else ("NOT_FOUND" if exc.status_code == 404 else "API_ERROR")
    return JSONResponse(
        status_code=exc.status_code,
        headers={"X-Request-ID": request_id},
        content={
            "error": error_code,
            "message": exc.detail,
            "detail": exc.detail,
            "request_id": request_id
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        headers={"X-Request-ID": request_id},
        content={
            "error": "VALIDATION_ERROR",
            "message": "Invalid request payload or query parameters.",
            "detail": "Invalid request payload or query parameters.",
            "details": exc.errors(),
            "request_id": request_id
        }
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    logger.error(f"Unhandled exception on {request.method} '{request.url.path}' (Request ID: {request_id}): {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        headers={"X-Request-ID": request_id},
        content={
            "error": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected internal server error occurred.",
            "detail": "An unexpected internal server error occurred.",
            "request_id": request_id
        }
    )


# Include Routers
app.include_router(health_router, prefix="/api")
app.include_router(documents_router, prefix="/api")


@app.post(
    "/api/search",
    response_model=SearchResponse,
    tags=["retrieval"],
    summary="Multi-method Retrieval Search",
    description="Searches indexed document chunks using dense vector, BM25 lexical, or RRF hybrid retrieval.",
)
async def api_search(query_payload: SearchQuery):
    return perform_semantic_search(query_payload)


@app.post(
    "/api/query",
    response_model=QueryResponse,
    tags=["generation"],
    summary="RAG Question Answering Endpoint",
    description="Executes retrieval (Vector/BM25/Hybrid), constructs grounded prompt, and calls LLM for answer generation with source citations.",
)
async def api_query(query_req: QueryRequest):
    return perform_rag_query(query_req)


@app.get("/", include_in_schema=False)
async def root():
    return {
        "message": "Welcome to DocuMind API",
        "docs": "/docs",
        "health": "/api/health",
        "ready": "/api/ready"
    }
