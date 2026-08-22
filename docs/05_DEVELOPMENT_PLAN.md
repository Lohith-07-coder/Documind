# 05. Development Plan & Roadmap — DocuMind

## 1. Executive Summary

This document outlines the multi-phase implementation roadmap for **DocuMind**. Phases 1 and 2 are fully completed. Phases 3 through 10 represent planned future enhancements.

---

## 2. Master Phase Overview

```text
Phase 1 — Project Foundation                        ✅ COMPLETED
Phase 2 — PDF Ingestion & Text Extraction           ✅ COMPLETED
Phase 3 — Chunking & Metadata                       ✅ COMPLETED
Phase 4 — Embeddings + Vector Search                ✅ COMPLETED
Phase 5 — Basic RAG                                 ⬜ PLANNED

Phase 6 — Hybrid Retrieval                          ⬜ PLANNED
Phase 7 — Cross-Encoder Re-ranking                  ⬜ PLANNED
Phase 8 — Evaluation                                ⬜ PLANNED
Phase 9 — Multi-Document Reasoning                  ⬜ PLANNED
Phase 10 — Production UI + Deployment                ⬜ PLANNED
```

---

## 3. Phase Specifications

### Phase 1 — Project Foundation ✅ COMPLETED
* **Goal:** Establish a robust base repository, FastAPI REST backend, React+Vite frontend, configuration management, and health verification.
* **Why It Exists:** To provide a decoupled client-server architecture before implementing document processing or RAG logic.
* **Main Tasks:**
  * Configure FastAPI app with CORS middleware and Pydantic settings (`app/config.py`).
  * Implement health check endpoint `GET /api/health`.
  * Set up Vite React application with modern dark-mode CSS design system.
  * Create `docker-compose.yml` for unified local setup.
* **Expected Output:** Operational frontend-backend communication verified via health checks.
* **Dependencies:** None.
* **Testing Requirements:** Pytest test suite for health endpoint (`tests/test_health.py`).
* **Definition of Done:** `GET /api/health` returns `200 OK` with JSON status; frontend verifies connection state.

---

### Phase 2 — PDF Ingestion & Text Extraction ✅ COMPLETED
* **Goal:** Implement secure PDF upload validation and page-by-page text extraction.
* **Why It Exists:** Raw document text and metadata are prerequisites for text chunking and vector indexing.
* **Main Tasks:**
  * Implement PyMuPDF extraction module (`app/ingestion/pdf_extractor.py`).
  * Implement `POST /api/documents/upload` endpoint (`app/api/documents.py`).
  * Add validation for file extension, MIME types, payload size (< 20MB), and stream integrity.
  * Build React PDF upload UI component (`DocumentUpload.jsx`) with text preview accordion.
  * Implement automated pytest test suite (`tests/test_documents.py`).
* **Expected Output:** Validated document uploads returning structured JSON with UUID and page text.
* **Dependencies:** Phase 1 complete.
* **Testing Requirements:** Unit tests for valid PDFs, invalid file types, oversized payloads, corrupted PDFs, and scanned/empty PDFs.
* **Definition of Done:** Pytest suite passes all 6 document ingestion tests; React UI uploads PDFs and previews extracted page text.

---

### Phase 3 — Chunking & Metadata ✅ COMPLETED
* **Goal:** Implement semantic text chunking with metadata preservation.
* **Why It Exists:** LLM context windows and embedding models require manageable, semantically coherent text segments rather than entire pages.
* **Main Tasks:**
  * Implement chunking service (`app/chunking/chunker.py`).
  * Configure chunk size (`CHUNK_SIZE=500`) and chunk overlap (`CHUNK_OVERLAP=50`).
  * Attach metadata to each chunk (`document_id`, `document_name`, `page_numbers`, `chunk_id`, `chunk_index`).
* **Expected Output:** Structured chunk lists with page tracking metadata.
* **Dependencies:** Phase 2 complete.
* **Testing Requirements:** Unit tests verifying chunk overlap, boundary preservation, multi-page spanning, and metadata propagation (`tests/test_chunking.py`).
* **Definition of Done:** Chunking module correctly processes extracted document text into validated chunk payloads.

---

### Phase 4 — Embeddings + Vector Search ✅ COMPLETED
* **Goal:** Generate dense vector embeddings using SentenceTransformers `all-MiniLM-L6-v2` and index them in FAISS vector store for semantic similarity search.
* **Why It Exists:** Enables conceptual search so user questions match document passages even without identical keywords.
* **Main Tasks:**
  * Integrate embedding model (`app/embeddings/embedder.py` with `all-MiniLM-L6-v2`, 384-dim).
  * Integrate FAISS vector store (`app/retrieval/vector_store.py` with `IndexFlatIP` and disk persistence).
  * Build ingestion indexing workflow and similarity search query route (`POST /api/search`).
  * Build React Semantic Search debugging component (`SemanticSearch.jsx`).
* **Expected Output:** FAISS vector index storing normalized chunk embeddings with cosine similarity retrieval.
* **Dependencies:** Phase 3 complete.
* **Testing Requirements:** Unit and integration tests asserting top-$k$ nearest neighbor retrieval (`tests/test_embeddings.py`, `tests/test_vector_search.py`, `tests/test_integration.py`).
* **Definition of Done:** Vector store retrieves top relevant chunks for a given query vector.


---

### Phase 5 — Basic RAG ⬜ PLANNED
* **Goal:** Connect vector search to a Large Language Model to generate grounded answers for single documents.
* **Why It Exists:** Delivers end-to-end question answering grounded in document context.
* **Main Tasks:**
  * Design system prompt enforcing context-only answer generation.
  * Integrate LLM API or local model provider.
  * Build basic RAG endpoint (`POST /api/query/rag`).
* **Expected Output:** Natural language answers generated strictly from retrieved document chunks.
* **Dependencies:** Phase 4 complete.
* **Testing Requirements:** Evaluation tests verifying prompt context injection and hallucination prevention.
* **Definition of Done:** System answers questions using retrieved document passages without hallucinating unprovided facts.

---

### Phase 6 — Hybrid Retrieval ⬜ PLANNED
* **Goal:** Combine dense vector search with sparse BM25 keyword search using Reciprocal Rank Fusion (RRF).
* **Why It Exists:** Hybrid retrieval captures both high-level semantic meaning and exact keyword matches (e.g., product IDs, proper names).
* **Main Tasks:**
  * Implement BM25 tokenization and sparse indexing.
  * Implement Reciprocal Rank Fusion algorithm ($RRF(d) = \sum \frac{1}{k + r(d)}$).
  * Combine candidate rankings from vector search and BM25 search.
* **Expected Output:** Unified hybrid retriever producing higher Recall@K than either single retriever.
* **Dependencies:** Phase 5 complete.
* **Testing Requirements:** Tests comparing hybrid search recall against pure vector and pure BM25 search.
* **Definition of Done:** Hybrid retrieval engine successfully ranks and merges keyword and vector results.

---

### Phase 7 — Cross-Encoder Re-ranking ⬜ PLANNED
* **Goal:** Add a Cross-Encoder reranking model to re-score candidate chunks output by hybrid search.
* **Why It Exists:** Bi-encoder vector search is fast but less accurate; Cross-Encoder models perform joint query-chunk attention for precise ranking.
* **Main Tasks:**
  * Integrate Cross-Encoder reranker model (e.g., `ms-marco-MiniLM-L-6-v2`).
  * Re-score top 20 candidate chunks to select top 3-5 contexts for LLM generation.
* **Expected Output:** Significantly higher MRR (Mean Reciprocal Rank) and context precision.
* **Dependencies:** Phase 6 complete.
* **Testing Requirements:** Benchmark tests confirming improved top-1 and top-3 accuracy post-reranking.
* **Definition of Done:** Candidate chunks are re-ordered by cross-attention relevance scores prior to LLM prompt construction.

---

### Phase 8 — Quantitative Evaluation ⬜ PLANNED
* **Goal:** Establish an automated evaluation framework to measure retrieval and generation quality.
* **Why It Exists:** To guide architecture optimizations with empirical data rather than subjective impressions.
* **Main Tasks:**
  * Construct benchmark dataset (30–50 ground-truth Question-Context-Answer pairs).
  * Implement retrieval metrics (Recall@K, MRR) and generation metrics (Faithfulness, Answer Relevance via RAGAS framework).
  * Run comparative experiments (Vector vs Hybrid vs Reranked).
* **Expected Output:** Benchmark reporting suite generating quantitative performance tables.
* **Dependencies:** Phase 7 complete.
* **Testing Requirements:** Automated execution of evaluation script across benchmark dataset.
* **Definition of Done:** Quantitative metrics report generated for all pipeline configurations.

---

### Phase 9 — Multi-Document Reasoning ⬜ PLANNED
* **Goal:** Enable retrieval and reasoning across multi-document collections.
* **Why It Exists:** Real-world knowledge tasks require synthesizing information across multiple PDF files.
* **Main Tasks:**
  * Expand vector store index to tag and filter by `document_id`.
  * Support multi-document selection in search and generation workflows.
  * Update prompt synthesis to attribute sources across multiple distinct files.
* **Expected Output:** Answers synthesized from context chunks originating across multiple PDFs.
* **Dependencies:** Phase 8 complete.
* **Testing Requirements:** Integration tests for multi-document query scenarios.
* **Definition of Done:** System correctly retrieves and attributes context from multiple documents in a single answer.

---

### Phase 10 — Production UI & Deployment ⬜ PLANNED
* **Goal:** Refine frontend interface with chat stream, citation highlighting, and deploy to production containers.
* **Why It Exists:** To deliver a polished, production-ready AI knowledge application.
* **Main Tasks:**
  * Build interactive chat interface with token streaming and PDF source viewer.
  * Finalize Docker production builds and environment orchestration.
  * Implement API rate limiting and security hardening.
* **Expected Output:** Fully deployed, production-grade DocuMind application.
* **Dependencies:** Phase 9 complete.
* **Testing Requirements:** End-to-end integration and load testing.
* **Definition of Done:** System deployed and fully operational with streaming UI and source citations.

---

## 4. Documentation Synchronization Strategy

To ensure project documentation remains an accurate, living representation of the codebase, developer workflows must adhere to the following synchronization protocol:

```text
Code Modifications Implemented
             │
             ▼
Architecture or API Signature Changed?
             │
      ┌──────┴──────┐
      │ YES         │ NO
      ▼             ▼
Update            Done (Code Only)
Architecture &
SRS Docs
      │
      ▼
Update Development Plan
(Mark Phase Complete)
      │
      ▼
Update Root README.md
(If User-Facing Change)
```

### Protocol Rules:
1. **No False Claims:** Documentation must never mark a feature complete until corresponding code and automated unit tests are committed.
2. **Synchronized Updates:** Any PR or commit modifying API endpoints, data models, or system components MUST update the relevant markdown files in `docs/` in the same change set.
3. **Phase Tracking:** When a phase passes its Definition of Done, update `docs/05_DEVELOPMENT_PLAN.md` and `README.md` status tables immediately.
