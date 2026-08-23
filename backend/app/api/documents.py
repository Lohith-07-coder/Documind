import uuid
import re
import logging
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, status
from pydantic import BaseModel, Field

from app.config import settings
from app.ingestion.pdf_extractor import extract_pdf_text, PDFExtractionError
from app.chunking.chunker import chunk_document_pages
from app.embeddings.embedder import get_embedder
from app.retrieval.vector_store import get_vector_store
from app.retrieval.bm25 import get_bm25_retriever
from app.retrieval.hybrid import get_hybrid_retriever
from app.generation.llm import get_llm_provider
from app.generation.prompts import SYSTEM_GROUNDING_PROMPT, format_user_prompt
from app.generation.context_builder import build_context_prompt

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["documents"]
)

VALID_RETRIEVAL_METHODS = {
    "vector", "bm25", "hybrid",
    "hybrid_reranked", "vector_reranked", "bm25_reranked"
}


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
    retrieval_method: Optional[str] = Field(default="hybrid_reranked", description="vector | bm25 | hybrid | hybrid_reranked")


class SearchResult(BaseModel):
    score: float
    chunk_id: str
    document_id: str
    document_name: str
    page_numbers: List[int]
    text: str
    retrieval_score: Optional[float] = None
    rerank_score: Optional[float] = None
    rank: Optional[int] = None


class SearchResponse(BaseModel):
    query: str
    top_k: int
    retrieval_method: str
    results: List[SearchResult]


class QueryRequest(BaseModel):
    query: str = Field(..., description="User natural language question")
    top_k: Optional[int] = Field(default=5, ge=1, le=100, description="Number of top context chunks to retrieve")
    document_id: Optional[str] = Field(default=None, description="Optional document ID filter")
    retrieval_method: Optional[str] = Field(default="hybrid_reranked", description="vector | bm25 | hybrid | hybrid_reranked")


class SourceCitation(BaseModel):
    source_id: str = "source_1"
    source_index: int
    document_id: str
    document_name: str
    page_numbers: List[int]
    chunk_id: str
    text: Optional[str] = None
    retrieval_score: Optional[float] = None
    rerank_score: Optional[float] = None
    score: float


class QueryResponse(BaseModel):
    query: str
    answer: str
    sources: List[SourceCitation]
    retrieved_sources: List[SourceCitation]
    retrieved_count: int
    unique_retrieved_count: int
    cited_count: int
    retrieval: Dict[str, Any]
    diagnostics: Dict[str, str]


ALLOWED_EXTENSIONS = {".pdf"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/acrobat",
    "applications/vnd.pdf",
    "text/pdf",
    "text/x-pdf",
    "application/octet-stream",
}


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload, extract, chunk, embed, and index a PDF document",
    description="Validates PDF format, extracts text, chunks text with page metadata, embeds chunks in FAISS, and builds BM25 index.",
)
async def upload_document(file: UploadFile = File(...)):
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file uploaded. Please select a valid PDF file."
        )

    filename = file.filename
    lower_filename = filename.lower()

    if not any(lower_filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Only PDF files (.pdf) are allowed. Received: '{filename}'"
        )

    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file content type '{file.content_type}'. Expected PDF document."
        )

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

    document_id = str(uuid.uuid4())
    chunks_created = 0
    embeddings_created = 0
    final_status = extraction_result["status"]

    if extraction_result.get("has_extractable_text") and extraction_result.get("pages"):
        try:
            chunks = chunk_document_pages(
                pages=extraction_result["pages"],
                document_id=document_id,
                document_name=filename,
                chunk_size=settings.CHUNK_SIZE,
                chunk_overlap=settings.CHUNK_OVERLAP
            )
            chunks_created = len(chunks)

            if chunks:
                embedder = get_embedder(settings.EMBEDDING_MODEL_NAME)
                chunk_texts = [c["text"] for c in chunks]
                embeddings = embedder.embed_texts(chunk_texts, batch_size=32, normalize=True)
                embeddings_created = len(embeddings)

                vector_store = get_vector_store(settings.VECTOR_STORE_DIR, dimension=embedder.dimension)
                vector_store.add_chunks(chunks, embeddings)
                vector_store.save(settings.VECTOR_STORE_DIR)

                # Rebuild BM25 index over all stored unique chunks
                all_stored_chunks = list(vector_store.id_to_metadata.values())
                get_bm25_retriever().build_index(all_stored_chunks)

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
    summary="Multi-method Retrieval Search (Vector / BM25 / Hybrid / Hybrid Reranked)",
    description="Searches indexed document chunks using dense vector, BM25 lexical, RRF hybrid, or Cross-Encoder reranked search.",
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

    method = (query_payload.retrieval_method or "hybrid_reranked").lower()
    if method not in VALID_RETRIEVAL_METHODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid retrieval_method '{method}'. Must be one of: {sorted(list(VALID_RETRIEVAL_METHODS))}."
        )

    try:
        hybrid_retriever = get_hybrid_retriever()
        search_results = hybrid_retriever.search(
            query=query_payload.query.strip(),
            top_k=top_k,
            document_id=query_payload.document_id,
            retrieval_method=method
        )

        return SearchResponse(
            query=query_payload.query,
            top_k=top_k,
            retrieval_method=method,
            results=[
                SearchResult(**res) for res in search_results
            ]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing search for query '{query_payload.query}': {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while executing search: {str(e)}"
        )


@router.post(
    "/query",
    response_model=QueryResponse,
    status_code=status.HTTP_200_OK,
    summary="Execute RAG Query with LLM Answer Generation & Source Citations",
    description="Retrieves top context chunks via Vector/BM25/Hybrid/Reranked search, builds grounded prompt, and calls LLM to generate cited answers.",
)
async def query_rag_endpoint(query_req: QueryRequest):
    return perform_rag_query(query_req)


def perform_rag_query(query_req: QueryRequest) -> QueryResponse:
    if not query_req.query or not query_req.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query string cannot be empty."
        )

    top_k = query_req.top_k or settings.DEFAULT_TOP_K
    method = (query_req.retrieval_method or "hybrid_reranked").lower()
    if method not in VALID_RETRIEVAL_METHODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid retrieval_method '{method}'. Must be one of: {sorted(list(VALID_RETRIEVAL_METHODS))}."
        )

    try:
        hybrid_retriever = get_hybrid_retriever()
        retrieved_chunks = hybrid_retriever.search(
            query=query_req.query.strip(),
            top_k=top_k,
            document_id=query_req.document_id,
            retrieval_method=method
        )

        # 1. Empty retrieval refusal handling
        if not retrieved_chunks:
            logger.info(f"RAG Query empty retrieval for query: '{query_req.query}'")
            return QueryResponse(
                query=query_req.query,
                answer="I couldn't find the answer in the provided documents.",
                sources=[],
                retrieved_sources=[],
                retrieved_count=0,
                unique_retrieved_count=0,
                cited_count=0,
                retrieval={
                    "method": method,
                    "top_k": top_k,
                    "chunks_retrieved": 0,
                    "status": "empty_retrieval"
                },
                diagnostics={
                    "query": query_req.query,
                    "retrieval_status": "failure",
                    "generation_status": "skipped",
                    "citation_status": "success"
                }
            )

        # 2. Low relevance check (Vector search mode threshold)
        top_score = retrieved_chunks[0].get("score", 0.0)
        if method == "vector" and top_score < settings.SIMILARITY_THRESHOLD:
            logger.info(f"Top vector similarity score ({top_score}) below threshold ({settings.SIMILARITY_THRESHOLD}).")
            return QueryResponse(
                query=query_req.query,
                answer="I couldn't find the answer in the provided documents.",
                sources=[],
                retrieved_sources=[SourceCitation(**src) for src in build_context_prompt(retrieved_chunks, query_req.query.strip())[1]],
                retrieved_count=len(retrieved_chunks),
                unique_retrieved_count=len(retrieved_chunks),
                cited_count=0,
                retrieval={
                    "method": method,
                    "top_k": top_k,
                    "chunks_retrieved": len(retrieved_chunks),
                    "status": "low_relevance"
                },
                diagnostics={
                    "query": query_req.query,
                    "retrieval_status": "low_relevance",
                    "generation_status": "refusal",
                    "citation_status": "success"
                }
            )

        # 3. Context Construction & Source Attribution
        context_str, retrieved_source_objects = build_context_prompt(
            chunks=retrieved_chunks,
            query=query_req.query.strip(),
            max_chunks=settings.MAX_CONTEXT_CHUNKS
        )

        user_prompt = format_user_prompt(context_str, query_req.query.strip())

        # 4. LLM Answer Generation
        llm = get_llm_provider()
        raw_answer = llm.generate_answer(
            user_prompt=user_prompt,
            system_prompt=SYSTEM_GROUNDING_PROMPT
        )

        # 5. Separate Cited Sources from Retrieved Sources
        cited_indices = set(map(int, re.findall(r"\[Source (\d+)\]", raw_answer)))

        cited_sources: List[SourceCitation] = []
        retrieved_citations: List[SourceCitation] = [
            SourceCitation(**src) for src in retrieved_source_objects
        ]

        if "couldn't find the answer" in raw_answer.lower() or "cannot answer" in raw_answer.lower():
            # Refusal answer: 0 cited sources
            final_answer = "I couldn't find the answer in the provided documents."
            gen_status = "refusal"
        else:
            final_answer = raw_answer
            gen_status = "success"

            if cited_indices:
                for src in retrieved_source_objects:
                    if src["source_index"] in cited_indices:
                        cited_sources.append(SourceCitation(**src))

            # Fallback if answer is non-refusal but no explicit [Source N] tag was generated
            if not cited_sources and retrieved_source_objects:
                cited_sources.append(SourceCitation(**retrieved_source_objects[0]))

        unique_count = len(retrieved_citations)

        rerank_summary_lines = [
            f"  [{i+1}] {c.get('document_name')} | Pg {c.get('page_numbers')} | Chunk: {c.get('chunk_id')} | Rerank: {c.get('rerank_score')} | RRF: {c.get('retrieval_score', c.get('score'))}"
            for i, c in enumerate(retrieved_chunks[:3])
        ]
        rerank_summary_str = "\n".join(rerank_summary_lines)

        # Backend RAG Debug Logging
        logger.info(f"""
=================== RAG QUERY DEBUG LOG ===================
USER QUERY: {query_req.query}
RETRIEVAL METHOD: {method}
RETRIEVED CHUNKS COUNT: {len(retrieved_chunks)}
UNIQUE RETRIEVED CHUNKS COUNT: {unique_count}
RERANKED TOP RESULTS:
{rerank_summary_str}
FINAL CONTEXT SENT TO LLM:
{context_str[:400]}...
FINAL PROMPT USER PORTION:
{user_prompt[:300]}...
RAW LLM RESPONSE:
{raw_answer}
FINAL PARSED ANSWER:
{final_answer}
CITED SOURCES COUNT: {len(cited_sources)} (out of {unique_count} unique retrieved)
DIAGNOSTICS: retrieval=success, generation={gen_status}, citation=success
===========================================================
""")

        return QueryResponse(
            query=query_req.query,
            answer=final_answer,
            sources=cited_sources,
            retrieved_sources=retrieved_citations,
            retrieved_count=len(retrieved_chunks),
            unique_retrieved_count=unique_count,
            cited_count=len(cited_sources),
            retrieval={
                "method": method,
                "top_k": top_k,
                "chunks_retrieved": len(retrieved_chunks),
                "unique_chunks": unique_count,
                "status": "success"
            },
            diagnostics={
                "query": query_req.query,
                "retrieval_status": "success",
                "generation_status": gen_status,
                "citation_status": "success" if (len(cited_sources) > 0 or gen_status == "refusal") else "failure"
            }
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing RAG query '{query_req.query}': {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while executing RAG generation: {str(e)}"
        )
