# Final Architecture Specification — DocuMind

## 1. End-to-End System Overview

**DocuMind** is an enterprise-grade Retrieval-Augmented Generation (RAG) system built to parse PDF documents, index semantic and lexical representations, perform hybrid rank-fusion search with cross-encoder re-ranking, and generate grounded answers with verifiable source citations.

---

## 2. Complete RAG Pipeline Dataflow Diagram

```text
                               ┌──────────────────────────┐
                               │     User PDF Upload      │
                               └────────────┬─────────────┘
                                            │
                                            ▼
                               ┌──────────────────────────┐
                               │  FastAPI REST API Layer  │
                               └────────────┬─────────────┘
                                            │ (Magic %PDF- & size validation)
                                            ▼
                               ┌──────────────────────────┐
                               │ PyMuPDF Page Extractor   │
                               └────────────┬─────────────┘
                                            │
                                            ▼
                               ┌──────────────────────────┐
                               │ Token-Aware Text Chunker │
                               └────────────┬─────────────┘
                                            │ (500 chars / 50 overlap)
                    ┌───────────────────────┴───────────────────────┐
                    ▼                                               ▼
     ┌─────────────────────────────┐                 ┌─────────────────────────────┐
     │ SentenceTransformers Embeds │                 │ BM25 Tokenizer Indexer      │
     │   (all-MiniLM-L6-v2)       │                 │   (BM25Okapi Sparse)        │
     └──────────────┬──────────────┘                 └──────────────┬──────────────┘
                    │                                               │
                    ▼                                               ▼
     ┌─────────────────────────────┐                 ┌─────────────────────────────┐
     │   FAISS Vector Index        │                 │   BM25 Keyword Index        │
     │   (IndexFlatIP 384d)        │                 │   (Sparse Inverted Index)   │
     └──────────────┬──────────────┘                 └──────────────┬──────────────┘
                    │                                               │
                    └───────────────────────┬───────────────────────┘
                                            │
                                            ▼
                               ┌──────────────────────────┐
                               │ Reciprocal Rank Fusion   │
                               │     (RRF k=60)           │
                               └────────────┬─────────────┘
                                            │
                                            ▼
                               ┌──────────────────────────┐
                               │ Cross-Encoder Reranker   │
                               │ (ms-marco-MiniLM-L-6-v2) │
                               └────────────┬─────────────┘
                                            │ (Top 5 unique chunks)
                                            ▼
                               ┌──────────────────────────┐
                               │ Structured Context       │
                               │ Builder ([Source N])     │
                               └────────────┬─────────────┘
                                            │ (Prompt Injection Defense)
                                            ▼
                               ┌──────────────────────────┐
                               │ Grounded LLM Provider    │
                               │ (OpenAI / Grounded Mock) │
                               └────────────┬─────────────┘
                                            │
                                            ▼
                               ┌──────────────────────────┐
                               │ Citation Validator &     │
                               │   JSON QueryResponse     │
                               └──────────────────────────┘
```

---

## 3. Core Component Specifications

| Pipeline Stage | Subcomponent | Selected Implementation | Role & Responsibilities |
| :--- | :--- | :--- | :--- |
| **API Layer** | FastAPI Web Server | `FastAPI` + `Uvicorn` | REST API routing, Pydantic schema validation, `X-Request-ID` middleware, rate limiting. |
| **Ingestion** | PDF Reader | `PyMuPDF` (`fitz`) | Fast C-backed PDF parsing, magic header signature validation (`%PDF-`), page-by-page extraction. |
| **Chunking** | Text Chunker | Custom `TextChunker` | Token-aware recursive splitter (500 chars / 50 overlap) with page boundary tracking. |
| **Embeddings**| Dense Embedder | `sentence-transformers/all-MiniLM-L6-v2` | Maps text chunks into 384-dimensional normalized dense vector space. |
| **Vector Store**| Dense Index | `faiss.IndexFlatIP` | Exact inner-product cosine similarity search over vector embeddings with disk persistence. |
| **Lexical Search**| Sparse Index | `rank_bm25` (`BM25Okapi`) | Inverted keyword index searching exact technical terms, acronyms, and proper names. |
| **Rank Fusion** | Hybrid Merger | Reciprocal Rank Fusion ($k=60$) | Combines dense vector search ranks and sparse BM25 ranks without score scale bias. |
| **Reranker** | Cross-Encoder | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Joint attention over `(query, chunk)` candidate pairs to re-score top candidate pools. |
| **Context Builder**| Context Formatter | `build_context_prompt()` | Formats top chunks into structured `[Source N]` blocks with text deduplication safety. |
| **Generator** | LLM Provider | `OpenAILLMProvider` / `MockLLMProvider` | Grounded answer generation enforcing zero outside knowledge and exact refusal on unanswerable queries. |

---

## 4. Citation Mapping & Grounding Validation

1. **Context Block Construction:** Every candidate chunk is formatted into a numbered context block:
   ```text
   [Source 1]
   Document: capstonproject.pdf
   Page: 3
   Chunk ID: capstonproject_chunk_0003

   Content:
   DECLARATION: I, r N, Yash Kumar, hereby declare that the project work titled 'SentriMail: Intelligent Complaint Management System Using AI and Predictive Analytics' is an original work...
   ```
2. **Citation Extraction:** When the LLM outputs an answer containing `[Source 1]`, the backend extracts indices using regex `r"\[Source (\d+)\]"`.
3. **Source Separation:** Chunks cited in the raw response text are returned in `sources`, while all retrieved context chunks are preserved in `retrieved_sources`.
