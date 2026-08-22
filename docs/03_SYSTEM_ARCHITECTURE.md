# 03. System Architecture — DocuMind

## 1. Overview

DocuMind is designed around a modular, decoupled web architecture separating the user interface (React + Vite) from the analytical backend service (FastAPI + PyMuPDF + SentenceTransformers + FAISS). 

This document details the **Current System Architecture** (Phases 1 through 4 Implemented) and the **Planned RAG Architecture** (Phases 5 to 10 Future).

---

## 2. Current Active Architecture (Phases 1, 2, 3 & 4 — Implemented)

The currently implemented system handles document ingestion, format validation, page-by-page text extraction, token-aware chunking, dense vector embedding generation (`all-MiniLM-L6-v2`), FAISS vector store indexing with disk persistence (`data/vector_store`), and `POST /api/search` semantic similarity search.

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
               ┌────────────────────────────┼────────────────────────────┐
               ▼                            ▼                            ▼
        GET /api/health           POST /api/documents/upload      POST /api/search
               │                            │                            │
   ┌───────────┴──────────┐   ┌─────────────┴────────────┐  ┌────────────┴──────────┐
   │ System Health Check  │   │ Validation & Extraction  │  │ Semantic Query Embed   │
   └──────────────────────┘   │ • PyMuPDF page parsing   │  │ • L2 normalize vector  │
                              └─────────────┬────────────┘  └────────────┬─────────┘
                                            │                            │
                                            ▼                            ▼
                              ┌──────────────────────────┐  ┌──────────────────────┐
                              │ Text Chunker             │  │ FAISS Vector Search  │
                              │ • 500 chars / 50 overlap │  │ • Top-K cosine search│
                              │ • Page metadata binding  │  │ • Metadata lookup    │
                              └─────────────┬────────────┘  └────────────┬─────────┘
                                            │                            │
                                            ▼                            ▼
                              ┌──────────────────────────┐  ┌──────────────────────┐
                              │ SentenceTransformers     │  │ Search Response JSON │
                              │ • all-MiniLM-L6-v2       │  │ • Chunks + Scores    │
                              │ • 384-dim dense vectors  │  └──────────────────────┘
                              └─────────────┬────────────┘
                                            │
                                            ▼
                              ┌──────────────────────────┐
                              │ FAISS Index FlatIP       │
                              │ • Save to disk           │
                              │ • metadata.json map      │
                              └──────────────────────────┘
```

---

## 3. Planned RAG Architecture (Phases 5 to 10 — Future)

The long-term architecture will integrate a hybrid vector/lexical retrieval engine, reranker, and large language model.

> [!IMPORTANT]
> **Status:** Planned / Future. The components below (BM25, RRF, Cross-Encoder reranking, and LLM Generation) are planned for Phases 5 to 10 and are NOT yet active in the codebase.

```text
[PDF Upload] ──> [PyMuPDF] ──> [Chunking] ──> [Embeddings] ──> [FAISS Vector Store] (Active Baseline)
                                                                       │
 ══════════════════════════════════════════════════════════════════════╪═════════ PLANNED BOUNDARY
                                                                       │
                                                              [BM25 Lexical Search] (Phase 6)
                                                                       │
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
* **Responsibilities:** Render application dashboard, system health connection status, upload PDF documents via HTTP multipart form requests, render page previews, and provide an interactive **Semantic Search Debugging UI** to test vector similarity queries over indexed chunks.

#### FastAPI Backend (`backend/app/`)
* **Technology:** Python 3.10+, FastAPI, Uvicorn ASGI server, Pydantic v2.
* **Responsibilities:** Route HTTP API endpoints (`/api/health`, `/api/documents/upload`, `/api/search`), enforce CORS policies, validate file metadata and size constraints, handle startup index reloading, and return structured response models.

#### PyMuPDF Extractor (`backend/app/ingestion/pdf_extractor.py`)
* **Technology:** PyMuPDF (`fitz`).
* **Responsibilities:** Parse raw binary PDF byte streams in memory, inspect page text, and return structured page metadata arrays.

#### Semantic Text Chunker (`backend/app/chunking/chunker.py`)
* **Technology:** Python `TextChunker`.
* **Responsibilities:** Partition extracted page text into configurable overlapping chunks (`CHUNK_SIZE=500`, `CHUNK_OVERLAP=50`), bind page numbers (`page_numbers: List[int]`) and document IDs, and assign unique deterministic chunk IDs (`{doc_id}_chunk_0001`).

#### SentenceTransformers Embedder (`backend/app/embeddings/embedder.py`)
* **Technology:** `sentence-transformers` (`all-MiniLM-L6-v2`).
* **Responsibilities:** Load embedding model once (singleton pattern), convert text chunks and search queries into 384-dimensional dense vectors, support batch encoding, and apply $L_2$ normalization.

#### FAISS Vector Store (`backend/app/retrieval/vector_store.py`)
* **Technology:** `faiss-cpu` (`IndexFlatIP`).
* **Responsibilities:** Store 384-dim normalized chunk vectors, calculate inner product (cosine similarity), maintain integer ID metadata maps and document ID lookup tables, handle document re-uploads, and persist index binaries (`index.faiss`) and metadata (`metadata.json`) to `data/vector_store/`.

### 4.2 Planned Components (Future)

#### BM25 Lexical Retriever (Phase 6)
* **Responsibilities:** Perform sparse term-frequency / inverse-document-frequency keyword searches over chunk tokens.

#### Reciprocal Rank Fusion / RRF (Phase 6)
* **Responsibilities:** Merge dense vector search rankings and sparse BM25 search rankings into a single unified candidate ranking.

#### Cross-Encoder Reranker (Phase 7)
* **Responsibilities:** Pass query-chunk pairs through a joint cross-attention Transformer model to re-rank candidate chunks.

#### LLM Generator (Phase 5)
* **Responsibilities:** Accept system prompts, user questions, and retrieved context chunks to generate grounded answers.

---

## 5. Architectural Decisions & Rationale

| Decision | Selected Tech | Alternative Considered | Key Rationale |
| :--- | :--- | :--- | :--- |
| **Frontend Framework** | **React + Vite** | Streamlit | Custom layout control, responsive UI flexibility, state management, and component isolation. |
| **Backend Framework** | **FastAPI** | Flask / Django | Native async IO, automatic OpenAPI/Swagger docs, and fast execution for Python ML pipelines. |
| **PDF Parser** | **PyMuPDF (`fitz`)** | PyPDF2 / pdfplumber | High execution speeds, low C-binding overhead, and multi-page parsing reliability. |
| **Embedding Model** | **`all-MiniLM-L6-v2`** | OpenAI Embeddings | Fast, lightweight 384-dim local execution without external API costs or rate limits. |
| **Vector Index** | **FAISS (`IndexFlatIP`)** | Chroma DB / Qdrant | In-memory inner-product search (cosine similarity on normalized vectors) with local disk persistence. |
