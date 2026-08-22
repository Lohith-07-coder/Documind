import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.health import router as health_router
from app.api.documents import router as documents_router, SearchQuery, SearchResponse, perform_semantic_search
from app.embeddings.embedder import get_embedder
from app.retrieval.vector_store import get_vector_store

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    App lifespan context manager: Loads existing FAISS vector store on startup.
    """
    logger.info("Initializing DocuMind service dependencies...")
    try:
        embedder = get_embedder(settings.EMBEDDING_MODEL_NAME)
        vector_store = get_vector_store(settings.VECTOR_STORE_DIR, dimension=embedder.dimension)
        logger.info(f"FAISS Vector Store initialized on startup ({vector_store.total_chunks} total vectors loaded).")
    except Exception as e:
        logger.warning(f"Failed to pre-load vector store on startup: {e}")
    yield
    logger.info("Shutting down DocuMind service.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="DocuMind - AI Knowledge Assistant API Foundation",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include Routers
app.include_router(health_router, prefix="/api")
app.include_router(documents_router, prefix="/api")


@app.post(
    "/api/search",
    response_model=SearchResponse,
    tags=["retrieval"],
    summary="Semantic Vector Similarity Search",
    description="Encodes user query and searches FAISS vector index for top-k relevant chunks.",
)
async def api_search(query_payload: SearchQuery):
    return perform_semantic_search(query_payload)


@app.get("/", include_in_schema=False)
async def root():
    return {
        "message": "Welcome to DocuMind API",
        "docs": "/docs",
        "health": "/api/health"
    }
