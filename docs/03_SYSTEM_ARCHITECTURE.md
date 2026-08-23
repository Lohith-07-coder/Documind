# 03. System Architecture — DocuMind

## 1. Overview

DocuMind is designed around a modular, decoupled web architecture separating the user interface (React + Vite) from the analytical backend service (FastAPI + PyMuPDF + SentenceTransformers + FAISS + BM25 + CrossEncoder + LLM Provider). 

This document details the **Active System Architecture** (Phases 1 through 7 Implemented).

---

## 2. Current Active Architecture (Phases 1 through 7 — Implemented)

The currently implemented system handles document ingestion, format validation, page-by-page text extraction, token-aware chunking, dense vector embedding generation (`all-MiniLM-L6-v2`), FAISS vector store indexing with disk persistence (`data/vector_store`), BM25 lexical indexing (`BM25Okapi`), Reciprocal Rank Fusion (RRF) hybrid retrieval, Cross-Encoder candidate re-ranking (`ms-marco-MiniLM-L-6-v2`), context construction, and LLM grounded answer generation (`POST /api/query`).

```text
                         DOCUMIND RAG SYSTEM
                            │
                            ▼
                   ┌───────────────────┐
                   │   React + Vite    │ (Port 5173 / Browser)
                   └─────────┬─────────┘
                             │
                             │ HTTP REST API (CORS)
                             ▼
                   ┌───────────────────┐
                   │   FastAPI Server  │ (Port 8000 / Uvicorn)
                   └─────────┬─────────┘
                             │
        ┌────────────────────┼────────────────────┬────────────────────┐
        ▼                    ▼                    ▼                    ▼
 GET /api/health   POST /documents/upload  POST /api/search    POST /api/query
        │                    │                    │                    │
 ┌──────┴──────┐    ┌────────┴────────┐  ┌────────┴────────┐  ┌────────┴────────┐
 │ Health Check│    │ PDF Ingestion   │  │ Multi-method    │  │ Context Builder │
 └─────────────┘    │ • PyMuPDF       │  │ Search          │  │ & LLM Grounding │
                    └────────┬────────┘  │ • Vector        │  └────────┬────────┘
                             │           │ • BM25          │           │
                             ▼           │ • Hybrid RRF    │           ▼
                    ┌─────────────────┐  │ • CrossEncoder  │  ┌─────────────────┐
                    │ Text Chunker    │  └────────┬────────┘  │ LLM Provider    │
                    │ • 500/50 overlap│           │           │ • OpenAI / Mock │
                    └────────┬────────┘           │           └─────────────────┘
                             │                    │
              ┌──────────────┴──────────────┐     │
              ▼                             ▼     ▼
    ┌──────────────────┐          ┌─────────────────────┐
    │ SentenceTransform│          │ FAISS Index +       │
    │ all-MiniLM-L6-v2 │          │ BM25 Index +        │
    └──────────────────┘          │ CrossEncoder Model  │
                                  └─────────────────────┘
```

---

## 3. Component Responsibilities

### 3.1 Implemented Components

#### React Frontend (`frontend/`)
* **Responsibilities:** Render dashboard, upload PDF documents, preview page text, provide an interactive **Multi-method Retrieval & Reranking Debugger** (Vector / BM25 / Hybrid / Hybrid Reranked), and provide a **Grounded RAG Chat Interface** with clickable source page citations.

#### FastAPI Backend (`backend/app/`)
* **Responsibilities:** Route HTTP API endpoints (`/api/health`, `/api/documents/upload`, `/api/search`, `/api/query`), enforce CORS policies, validate file metadata and size constraints, handle startup index and model pre-loading, and return structured response models.

#### Semantic Text Chunker (`backend/app/chunking/chunker.py`)
* **Responsibilities:** Partition extracted page text into configurable overlapping chunks (`CHUNK_SIZE=500`, `CHUNK_OVERLAP=50`), bind page numbers (`page_numbers: List[int]`) and document IDs, and assign unique deterministic chunk IDs.

#### SentenceTransformers Embedder (`backend/app/embeddings/embedder.py`)
* **Responsibilities:** Convert text chunks and search queries into 384-dimensional dense vectors using `all-MiniLM-L6-v2`.

#### FAISS Vector Store (`backend/app/retrieval/vector_store.py`)
* **Responsibilities:** Store 384-dim normalized chunk vectors, calculate cosine similarity via inner product (`IndexFlatIP`), maintain metadata maps, and persist index files to disk.

#### BM25 Lexical Retriever (`backend/app/retrieval/bm25.py`)
* **Responsibilities:** Perform sparse term-frequency / inverse-document-frequency keyword searches over tokenized chunk texts using `rank_bm25.BM25Okapi`.

#### Reciprocal Rank Fusion / RRF (`backend/app/retrieval/hybrid.py`)
* **Responsibilities:** Merge dense vector search rankings and sparse BM25 search rankings into a single unified candidate ranking ($RRF(d) = \sum \frac{1}{k + r_m(d)}$ with $k=60$).

#### Cross-Encoder Reranker (`backend/app/retrieval/reranker.py`)
* **Responsibilities:** Pass top candidate chunk pairs `(query, chunk_text)` through `cross-encoder/ms-marco-MiniLM-L-6-v2` to compute cross-attention relevance scores, re-order candidate pools (`RETRIEVAL_CANDIDATES=20`), and output top context chunks with `rerank_score`, `retrieval_score`, and `rank`.

#### Context Builder & Prompt Grounding (`backend/app/generation/`)
* **Responsibilities:** Format top reranked candidate chunks into numbered context blocks, build strict grounding prompts prohibiting hallucinations, invoke configured LLM provider (`OpenAILLMProvider` or `MockLLMProvider`), and return cited answers.
