# 03. System Architecture — DocuMind

## 1. Overview

DocuMind is designed around a modular, decoupled web architecture separating the user interface (React + Vite) from the analytical backend service (FastAPI + PyMuPDF). 

This document details the **Current System Architecture** (Phase 1 & Phase 2) and the **Planned RAG Architecture** (Phases 3 to 10).

---

## 2. Current Architecture (Phases 1 & 2 — Implemented)

The currently implemented system handles document ingestion, format validation, and page-by-page text extraction.

```text
                               ┌─────────────────────────┐
                               │   React + Vite Client   │
                               │   (Port 5173 / Browser) │
                               └────────────┬────────────┘
                                            │
                                            │ HTTP REST API (CORS)
                                            ▼
                               ┌─────────────────────────┐
                               │   FastAPI Server        │
                               │   (Port 8000 / Uvicorn) │
                               └────────────┬────────────┘
                                            │
                                  ┌─────────┴─────────┐
                                  ▼                   ▼
                           GET /api/health   POST /api/documents/upload
                                  │                   │
                     ┌────────────┴──────────┐   ┌────┴───────────────────────────┐
                     │ Health Check Handler  │   │ Validation Pipeline            │
                     └───────────────────────┘   │  • File presence & extension   │
                                                 │  • MIME type validation        │
                                                 │  • Size limit check (< 20MB)   │
                                                 └────────────┬───────────────────┘
                                                              │
                                                              ▼
                                                 ┌────────────────────────────────┐
                                                 │ Ingestion Engine               │
                                                 │ (app/ingestion/pdf_extractor)  │
                                                 └────────────┬───────────────────┘
                                                              │ PyMuPDF (fitz)
                                                              ▼
                                                 ┌────────────────────────────────┐
                                                 │ Page-by-Page Text Extraction   │
                                                 │  • Load document from memory   │
                                                 │  • Iterate pages (1..N)        │
                                                 │  • Extract text & compute len  │
                                                 └────────────┬───────────────────┘
                                                              │
                                                              ▼
                                                 ┌────────────────────────────────┐
                                                 │ Response Formatter             │
                                                 │  • Generate UUID document_id   │
                                                 │  • Attach page metadata        │
                                                 │  • Return JSON payload         │
                                                 └────────────────────────────────┘
```

---

## 3. Planned RAG Architecture (Phases 3 to 10 — Future)

The long-term architecture will integrate a hybrid vector/lexical retrieval engine, reranker, and large language model.

> [!IMPORTANT]
> **Status:** Planned / Future. The components below (Chunking, Vector Database, BM25, RRF, Cross-Encoder, and LLM Generation) are planned and NOT yet active in the codebase.

```text
[PDF Upload]
     │
     ▼
[Text Extraction (PyMuPDF)] ── (Active)
     │
 ════════════════════════════════════════════════════════════════════ PLANNED BOUNDARY
     │
     ▼
[Semantic Chunking Engine] (Phase 3)
     │
     ├─────────────────────────────────────────┐
     ▼                                         ▼
[Embedding Model] (Phase 4)           [BM25 Indexing] (Phase 6)
     │                                         │
     ▼                                         │
[Vector Store (FAISS)] (Phase 4)              │
     │                                         │
 ════════════════════════════════════════════════════════════════════ QUERY PIPELINE
     │                                         │
 [Dense Vector Search]               [Sparse Lexical Search]
     │                                         │
     └────────────────────┬────────────────────┘
                          ▼
             [Reciprocal Rank Fusion (RRF)] (Phase 6)
                          │
                          ▼
             [Cross-Encoder Reranker] (Phase 7)
                          │
                          ▼
             [Top-K Context Construction]
                          │
                          ▼
             [LLM Grounded Answer Generator] (Phase 5)
                          │
                          ▼
             [Answer Response + Citations] (Phase 10)
```

---

## 4. Component Responsibilities

### 4.1 Implemented Components

#### React Frontend (`frontend/`)
* **Technology:** React 18, Vite, JavaScript ES6+, Vanilla CSS design system.
* **Responsibilities:** Render application dashboard, manage UI state, display live system health connection status, upload PDF documents via HTTP multipart form requests, render structured page previews, and handle client-side errors.

#### FastAPI Backend (`backend/app/`)
* **Technology:** Python 3.10+, FastAPI, Uvicorn ASGI server, Pydantic v2.
* **Responsibilities:** Route HTTP API endpoints (`/api/health`, `/api/documents/upload`), enforce CORS policies, validate file metadata and size constraints, manage exceptions, and assemble structured Pydantic response models.

#### PyMuPDF Extractor (`backend/app/ingestion/pdf_extractor.py`)
* **Technology:** PyMuPDF (`fitz`).
* **Responsibilities:** Parse raw binary PDF byte streams directly in memory, inspect document structure, extract UTF-8 page text, calculate extracted text lengths, assign page metadata, and detect image-only or empty PDF pages.

### 4.2 Planned Components (Future)

#### Semantic Text Chunker (Phase 3)
* **Responsibilities:** Partition extracted page text into uniform, overlapping chunks (e.g., 500 characters with 50-character overlap) while binding page numbers and document IDs to each chunk.

#### Embedding Model (Phase 4)
* **Responsibilities:** Convert text chunks into high-dimensional dense vector embeddings ($d=384$ or $d=1536$) for semantic indexing and search.

#### Vector Store / FAISS (Phase 4)
* **Responsibilities:** Store chunk vectors and perform fast $k$-nearest neighbor similarity lookups using cosine or inner-product metrics.

#### BM25 Lexical Retriever (Phase 6)
* **Responsibilities:** Perform sparse term-frequency / inverse-document-frequency keyword searches over chunk tokens.

#### Reciprocal Rank Fusion / RRF (Phase 6)
* **Responsibilities:** Merge dense vector search rankings and sparse BM25 search rankings into a single unified candidate ranking.

#### Cross-Encoder Reranker (Phase 7)
* **Responsibilities:** Pass query-chunk pairs through a joint cross-attention Transformer model to compute precise relevance scores and select the top $N$ context chunks.

#### LLM Generator (Phase 5)
* **Responsibilities:** Accept system prompts, user questions, and retrieved context chunks to generate concise, factual answers constrained to the retrieved context.

---

## 5. Data Flow

### 5.1 Current Document Ingestion Flow (Implemented)

```text
User Selects File ──> React Client ──> HTTP POST /api/documents/upload
                                                 │
                                                 ▼
PyMuPDF Extraction <── File Stream Validation <── FastAPI Route
        │
        ▼
Page Metadata Assembly ──> JSON Response ──> React Renders Preview
```

### 5.2 Planned Query Flow (Future)

```text
User Enters Question ──> React Chat UI ──> HTTP POST /api/query
                                                  │
                                                  ▼
     ┌────────────────────────────────── Query Embedding
     │                                            │
     ▼                                            ▼
BM25 Lexical Search                      Vector Search (FAISS)
     │                                            │
     └────────────────────┬───────────────────────┘
                          ▼
             Reciprocal Rank Fusion (RRF)
                          │
                          ▼
             Cross-Encoder Reranking
                          │
                          ▼
             Prompt Context Assembly
                          │
                          ▼
             LLM Answer Generation
                          │
                          ▼
             JSON Response (Answer + Page Citations) ──> React UI Render
```

---

## 6. Architectural Decisions & Rationale

| Decision | Selected Tech | Alternative Considered | Key Rationale |
| :--- | :--- | :--- | :--- |
| **Frontend Framework** | **React + Vite** | Streamlit | Streamlit is effective for rapid prototyping, but lacks custom layout control, state fine-tuning, responsive UI flexibility, and production component isolation required for a modern AI application interface. |
| **Backend Framework** | **FastAPI** | Flask / Django | FastAPI provides native async IO support, automatic OpenAPI/Swagger documentation, fast execution speeds, and seamless Pydantic validation for Python ML pipelines. |
| **PDF Parser** | **PyMuPDF (`fitz`)** | PyPDF2 / pdfplumber | PyMuPDF offers fast execution speeds, low overhead in C-bindings, reliable multi-page parsing, and robust error handling for malformed streams. |
| **Communication Protocol** | **REST API** | GraphQL / gRPC | REST over HTTP JSON is lightweight, standardized, simple to debug, easily tested with Pytest TestClient, and widely supported across frontend tools. |
| **Backend Architecture** | **Modular Layers** | Monolithic Single File | Separating `config`, `api` routing, and `ingestion` ensures high maintainability, isolated unit testing, and clear extension points for future RAG modules. |
