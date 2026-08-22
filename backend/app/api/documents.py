import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, status
from pydantic import BaseModel, Field

from app.config import settings
from app.ingestion.pdf_extractor import extract_pdf_text, PDFExtractionError
from app.chunking.chunker import chunk_document_pages
from app.embeddings.embedder import get_embedder
from app.retrieval.vector_store import get_vector_store

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["documents"]
)


class PageExtract(BaseModel):
    page_number: int
    text: str


class DocumentUploadResponse(BaseModel):
    document_id: str
    document_name: str
    page_count: int
    extracted_pages: int
    status: str
    chunks_created: int = 0
    embeddings_created: int = 0
    message: Optional[str] = None
    pages: List[PageExtract]


class SearchQuery(BaseModel):
    query: str = Field(..., description="Natural language search query")
    top_k: Optional[int] = Field(default=5, ge=1, le=100, description="Number of top results to return")
    document_id: Optional[str] = Field(default=None, description="Optional document ID filter")


class SearchResult(BaseModel):
    score: float
    chunk_id: str
    document_id: str
    document_name: str
    page_numbers: List[int]
    text: str


class SearchResponse(BaseModel):
    query: str
    top_k: int
    results: List[SearchResult]


ALLOWED_EXTENSIONS = {".pdf"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/acrobat",
    "applications/vnd.pdf",
    "text/pdf",
    "text/x-pdf",
    "application/octet-stream",  # Browsers sometimes upload PDFs with generic stream type
}


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload, extract, chunk, embed, and index a PDF document",
    description="Validates PDF format and size limit, extracts page-by-page text, chunks text with metadata, generates vector embeddings, and stores vectors in FAISS.",
)
async def upload_document(file: UploadFile = File(...)):
    # 1. Validate file presence
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file uploaded. Please select a valid PDF file."
        )

    filename = file.filename
    lower_filename = filename.lower()

    # 2. Validate file extension
    if not any(lower_filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Only PDF files (.pdf) are allowed. Received: '{filename}'"
        )

    # 3. Validate MIME content type (if provided and explicitly invalid)
    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file content type '{file.content_type}'. Expected PDF document."
        )

    # 4. Read file content and validate size limit
    try:
        content = await file.read()
    except Exception as e:
        logger.error(f"Failed to read uploaded file stream: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded file content."
        )

    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum upload limit of {settings.MAX_UPLOAD_SIZE_MB}MB."
        )

    # 5. Extract text page-by-page using PyMuPDF
    try:
        extraction_result = extract_pdf_text(pdf_bytes=content, filename=filename)
    except PDFExtractionError as e:
        logger.warning(f"PDF extraction validation failed for '{filename}': {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during PDF processing for '{filename}': {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred while processing the document."
        )

    # 6. Generate unique Document ID
    document_id = str(uuid.uuid4())

    chunks_created = 0
    embeddings_created = 0
    final_status = extraction_result["status"]

    # 7. Execute Chunking, Embedding, and FAISS Vector Indexing if extractable text exists
    if extraction_result.get("has_extractable_text") and extraction_result.get("pages"):
        try:
            # Chunk document pages
            chunks = chunk_document_pages(
                pages=extraction_result["pages"],
                document_id=document_id,
                document_name=filename,
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP
            )
            chunks_created = len(chunks)

            if chunks:
                # Embed chunks
                embedder = get_embedder(settings.EMBEDDING_MODEL_NAME)
                chunk_texts = [c["text"] for c in chunks]
                embeddings = embedder.embed_texts(chunk_texts, batch_size=32, normalize=True)
                embeddings_created = len(embeddings)

                # Store vectors in FAISS
                vector_store = get_vector_store(settings.VECTOR_STORE_DIR, dimension=embedder.dimension)
                vector_store.add_chunks(chunks, embeddings)

                # Save vector store to disk
                vector_store.save(settings.VECTOR_STORE_DIR)
                final_status = "indexed"
        except Exception as e:
            logger.error(f"Error during chunking/indexing pipeline for '{filename}': {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error indexing document vector representation: {str(e)}"
            )

    return DocumentUploadResponse(
        document_id=document_id,
        document_name=extraction_result["document_name"],
        page_count=extraction_result["page_count"],
        extracted_pages=extraction_result["extracted_pages"],
        status=final_status,
        chunks_created=chunks_created,
        embeddings_created=embeddings_created,
        message=extraction_result.get("message"),
        pages=[
            PageExtract(
                page_number=page["page_number"],
                text=page["text"]
            )
            for page in extraction_result["pages"]
        ]
    )


@router.post(
    "/search",
    response_model=SearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Semantic Vector Similarity Search",
    description="Encodes query into vector embedding and retrieves top-k semantically relevant text chunks from FAISS.",
)
async def search_documents_endpoint(query_payload: SearchQuery):
    return perform_semantic_search(query_payload)


def perform_semantic_search(query_payload: SearchQuery) -> SearchResponse:
    if not query_payload.query or not query_payload.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query string cannot be empty."
        )

    top_k = query_payload.top_k or settings.DEFAULT_TOP_K
    if top_k <= 0 or top_k > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="top_k must be an integer between 1 and 100."
        )

    try:
        embedder = get_embedder(settings.EMBEDDING_MODEL_NAME)
        vector_store = get_vector_store(settings.VECTOR_STORE_DIR, dimension=embedder.dimension)

        if vector_store.total_chunks == 0:
            return SearchResponse(
                query=query_payload.query,
                top_k=top_k,
                results=[]
            )

        query_vector = embedder.embed_query(query_payload.query, normalize=True)
        search_results = vector_store.search(
            query_vector=query_vector,
            top_k=top_k,
            document_id=query_payload.document_id
        )

        return SearchResponse(
            query=query_payload.query,
            top_k=top_k,
            results=[
                SearchResult(**res) for res in search_results
            ]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing semantic search for query '{query_payload.query}': {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while executing vector search: {str(e)}"
        )
