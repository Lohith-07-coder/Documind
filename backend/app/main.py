from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.health import router as health_router
from app.api.documents import router as documents_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="DocuMind - AI Knowledge Assistant API Foundation",
    docs_url="/docs",
    redoc_url="/redoc",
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



@app.get("/", include_in_schema=False)
async def root():
    return {
        "message": "Welcome to DocuMind API",
        "docs": "/docs",
        "health": "/api/health"
    }
