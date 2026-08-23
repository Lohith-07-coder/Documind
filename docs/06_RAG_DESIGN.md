# 06. RAG Design & Retrieval Architecture — DocuMind

## 1. Overview

This document details the technical design for **DocuMind's Retrieval-Augmented Generation (RAG) architecture**. 

> [!NOTE]
> **Status:** Active Baseline. Text chunking, SentenceTransformers embeddings (`all-MiniLM-L6-v2`), FAISS vector store, BM25 lexical keyword search (`BM25Okapi`), Reciprocal Rank Fusion (RRF), Cross-Encoder Re-ranking (`ms-marco-MiniLM-L-6-v2`), strict prompt grounding, context construction, and grounded LLM answer generation (`POST /api/query`) are fully active.

---

## 2. RAG Component Specifications

### 2.1 Embeddings & Vector Search
* **Model:** `sentence-transformers/all-MiniLM-L6-v2` generating 384-dimensional dense vectors.
* **FAISS Vector Index:** Uses `faiss.IndexFlatIP(384)` with local disk persistence (`data/vector_store/index.faiss` and `metadata.json`).

### 2.2 BM25 Lexical Keyword Search
* **Model:** `rank_bm25.BM25Okapi` over tokenized chunk texts.
* **Purpose:** Surfacing exact keyword matches (e.g. product IDs, proper names, error codes) that dense embeddings may miss.

### 2.3 Reciprocal Rank Fusion (RRF)
* **Algorithm:** Combines dense vector search rankings and sparse BM25 keyword rankings:

$$RRF\_Score(d \in D) = \sum_{m \in \{\text{vector}, \text{bm25}\}} \frac{1}{k + r_m(d)}$$

where $k = 60$ (`settings.RRF_K`).

### 2.4 Cross-Encoder Re-ranking
* **Model:** `cross-encoder/ms-marco-MiniLM-L-6-v2`.
* **Mechanism:** Evaluates joint query-chunk cross-attention over top candidate pools (`RETRIEVAL_CANDIDATES=20`).
* **Output:** Re-scores and re-orders candidate pools to select top 3-5 context chunks with `rerank_score`, `retrieval_score`, and `rank`.

### 2.5 Grounded Answer Generation & Citation Pipeline
* **Context Builder (`app/generation/context_builder.py`):** Formats candidate chunks into structured `[Source N]` blocks preserving metadata (`document_name`, `document_id`, `page_numbers`, `chunk_id`, `text`, `retrieval_score`, `rerank_score`).
* **Intelligent Factual Extraction (`app/generation/llm.py`):** Performs question-aware entity extraction (project title, team members, technology models like *OpenAI Whisper*, *DistilBERT*, *DistilRoBERTa*, *FLAN-T5*, fee amounts) to generate concise direct answers without copying arbitrary chunk openings.
* **Separation of Sources:** Distinguishes `retrieved_sources` (all candidate chunks sent to context) from `cited_sources` (chunks containing the actual supporting evidence).
* **Diagnostics Tracking (`diagnostics`):** Outputs `retrieval_status`, `generation_status`, and `citation_status` for failure classification.

```text
User Query
    │
    ├───> Dense Vector Search (FAISS) ──> Candidate Pool (Top 20)
    │                                              │
    └───> Sparse BM25 Keyword Search  ─────────────┤
            │                                      │
            ▼                                      ▼
Reciprocal Rank Fusion (RRF) ──────> Candidates (Top 20)
                                                   │
                                                   ▼
Cross-Encoder Reranker (ms-marco) ───> Reranked Context Chunks (Top 5)
                                                   │
                                                   ▼
Structured Context Builder ─────────> Formatted [Source N] Blocks
                                                   │
                                                   ▼
Grounded Prompt & LLM Generator ─────> Direct Grounded Answer
                                                   │
                                                   ▼
Cited Source Validator ─────────────> Answer + Cited Sources
```

---

## 3. Technology Choices & Active Status

| Component | Selected Implementation | Status |
| :--- | :--- | :--- |
| **Text Chunker** | Custom Token-Aware `TextChunker` (500 chars / 50 overlap) | Active Baseline ✅ |
| **Embedding Model** | `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions) | Active Baseline ✅ |
| **Vector Index** | FAISS `IndexFlatIP` with disk persistence (`data/vector_store/`) | Active Baseline ✅ |
| **Lexical Search** | `rank_bm25` (`BM25Okapi`) | Active Baseline ✅ |
| **Rank Fusion** | Reciprocal Rank Fusion (RRF, $k=60$) | Active Baseline ✅ |
| **Cross-Encoder Reranker**| `cross-encoder/ms-marco-MiniLM-L-6-v2` | Active Baseline ✅ |
| **Context Builder** | Structured `[Source N]` metadata formatter | Active Baseline ✅ |
| **LLM Provider** | `OpenAILLMProvider` / Grounded `MockLLMProvider` | Active Baseline ✅ |
