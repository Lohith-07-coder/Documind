# DocuMind — AI Knowledge Assistant

> **Production-Hardened, Citation-Grounded Retrieval-Augmented Generation (RAG) System**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://reactjs.org/)
[![FAISS](https://img.shields.io/badge/FAISS-Vector%20Store-orange.svg)](https://github.com/facebookresearch/faiss)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 1. Overview
**DocuMind** is a production-hardened AI Knowledge Assistant built on a modern Retrieval-Augmented Generation (RAG) architecture. It enables users to upload PDF documents, extract structured text streams, index semantic and lexical representations, run hybrid search with cross-encoder re-ranking, and generate grounded natural language answers backed by verifiable source citations.

---

## 2. Problem
Traditional Large Language Models (LLMs) suffer from three critical limitations when applied to enterprise document understanding:
* **Hallucination:** Generating plausible-sounding but factually incorrect statements.
* **Knowledge Cutoff & Data Isolation:** Inability to access private, domain-specific, or up-to-date PDF documents.
* **Lack of Verifiability:** Inability to pinpoint the exact page or sentence supporting a generated answer.

---

## 3. Solution
DocuMind solves these challenges through a multi-stage grounded RAG pipeline:
1. **Token-Aware Ingestion:** Page-preserving text extraction and chunking.
2. **Hybrid Retrieval:** Dense vector similarity (FAISS) + Sparse keyword search (BM25) fused via Reciprocal Rank Fusion (RRF).
3. **Cross-Encoder Reranking:** Joint attention re-scoring over top candidate pools.
4. **Strict Prompt Grounding:** System prompt framing document text as untrusted data, enforcing direct entity extraction and zero outside knowledge.
5. **Exact Citations:** Automatic mapping of answers to specific page numbers and chunk metadata.

---

## 4. Architecture
```text
PDF Upload -> PyMuPDF -> Text Chunker -> [FAISS Dense + BM25 Sparse] -> RRF Fusion -> Cross-Encoder -> Grounded LLM -> Answer + Citations
```
For detailed architecture flowcharts and component breakdowns, see [FINAL_ARCHITECTURE.md](docs/FINAL_ARCHITECTURE.md).

---

## 5. Features
* 📄 **PDF Ingestion & Security:** Binary `%PDF-` header validation, 20MB upload size limit, and safe UUID document IDs.
* 🔍 **Hybrid Retrieval Engine:** Combines dense semantic similarity (`all-MiniLM-L6-v2`) and sparse keyword matching (`BM25Okapi`).
* ⚡ **Cross-Encoder Reranking:** Re-scores top 20 candidate pools using `ms-marco-MiniLM-L-6-v2`.
* 🛡️ **Prompt Injection Defense:** Untrusted data framing protecting against embedded prompt overrides.
* 📌 **Verifiable Source Citations:** Direct mapping to `[Source N]` with page numbers and document names.
* 📊 **Evaluated & Benchmarked:** Programmatic evaluation reporting Recall@K, MRR, and latency.
* 🛠️ **Developer Debug Mode:** Interactive UI toggle inspecting candidate ranks, RRF scores, and rerank scores.
* 🐳 **Docker Ready:** Multi-stage production `Dockerfile` and `docker-compose.yml`.

---

## 6. Tech Stack
* **Frontend:** React 18, Vite, Vanilla CSS design system.
* **Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic.
* **PDF Processing:** PyMuPDF (`fitz`).
* **Embeddings & Reranking:** SentenceTransformers (`all-MiniLM-L6-v2`, `ms-marco-MiniLM-L-6-v2`).
* **Vector & Lexical Search:** FAISS (`IndexFlatIP`), `rank_bm25` (`BM25Okapi`).

---

## 7. RAG Pipeline
```text
1. User Uploads PDF
2. PyMuPDF extracts page text
3. TextChunker slices text into 500-char chunks (50 overlap)
4. SentenceTransformers computes 384-dimensional dense vectors
5. Chunks indexed in FAISS vector store & BM25 inverted index
6. Query triggers parallel FAISS & BM25 search
7. Reciprocal Rank Fusion (RRF k=60) merges search rankings
8. Cross-Encoder re-ranks candidate pool to select top 5 unique chunks
9. Context Builder formats [Source N] context blocks
10. Grounded LLM provider generates answer + citations
```

---

## 8. Retrieval Strategy
DocuMind utilizes a two-stage hybrid retrieval strategy:
* **Stage 1 (Candidate Retrieval):** Retrieves top 20 candidate chunks via FAISS (dense semantic similarity) and BM25 (sparse exact keyword matching). Rankings are merged via Reciprocal Rank Fusion ($k=60$).
* **Stage 2 (Reranking):** Cross-Encoder model evaluates joint query-chunk attention to select the top 5 most relevant unique context chunks for prompt injection.

---

## 9. Models
* **Embedding Model:** `sentence-transformers/all-MiniLM-L6-v2` (384 dimensions).
* **Vector Database:** `faiss.IndexFlatIP` (Inner product / Cosine similarity).
* **Sparse Lexical Search:** `rank_bm25` (`BM25Okapi`).
* **Cross-Encoder Reranker:** `cross-encoder/ms-marco-MiniLM-L-6-v2`.
* **LLM Provider:** `OpenAILLMProvider` / Deterministic `MockLLMProvider`.

For complete model specifications, selection rationale, and tradeoffs, see [MODELS.md](docs/MODELS.md).

---

## 10. Evaluation & Benchmarking
Evaluated across **35 ground-truth evaluation questions** (Phase 8):

| Retrieval Method | Recall@3 | Recall@5 | Recall@10 | MRR | P50 Latency |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Vector Search (FAISS)** | 1.0000 | 1.0000 | 1.0000 | 0.9500 | 10.41 ms |
| **BM25 Lexical Search** | 1.0000 | 1.0000 | 1.0000 | 0.8944 | **0.23 ms** |
| **Hybrid Vector + BM25 (RRF)** | 1.0000 | 1.0000 | 1.0000 | 0.9500 | 10.67 ms |
| **Hybrid + Cross-Encoder Reranked** | **1.0000** | **1.0000** | **1.0000** | **0.9667** | 143.37 ms |

* **Faithfulness Score:** 56.7%
* **Citation Accuracy:** 83.3%
* **Hallucination Refusal Rate:** 100.0%

For full evaluation methodology and failure logs, see [EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md).

---

## 11. Security
* **PDF Header Validation:** Verifies `%PDF-` magic bytes.
* **Upload Limits:** Enforces 20MB maximum file size limit.
* **Prompt Injection Defense:** Treats document context as untrusted data.
* **Document Isolation:** Filters candidates by `document_id` prior to context building.
* **Request ID Tracing:** Generates `X-Request-ID` header across API logs and responses.
* **Rate Limiting:** IP-based sliding window rate limiting.

---

## 12. Installation

```bash
# Clone Repository
git clone https://github.com/your-username/documind.git
cd documind

# Setup Backend Virtual Environment
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Setup Frontend Dependencies
cd ../frontend
npm install
```

---

## 13. Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Key configuration settings:
```env
MAX_UPLOAD_SIZE_MB=20
EMBEDDING_MODEL_NAME="all-MiniLM-L6-v2"
RERANKER_MODEL_NAME="cross-encoder/ms-marco-MiniLM-L-6-v2"
LLM_PROVIDER="mock"
LLM_MODEL="gpt-4o-mini"
LLM_API_KEY=""
```

---

## 14. Running Locally

```bash
# Terminal 1: Start Backend API (Port 8000)
cd backend
.\venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000

# Terminal 2: Start Frontend Vite Server (Port 5173)
cd frontend
npm run dev
```
Open browser at `http://localhost:5173`. API Swagger docs available at `http://localhost:8000/docs`.

---

## 15. Docker
Run containerized application via Docker Compose:
```bash
docker-compose up --build
```
Frontend available at `http://localhost:5173`, Backend API at `http://localhost:8000`.

---

## 16. API Endpoints
* `GET /api/health` — Service liveness check.
* `GET /api/ready` — Operational readiness check.
* `POST /api/documents/upload` — Upload and index PDF document.
* `POST /api/search` — Execute multi-method retrieval search.
* `POST /api/query` — Execute grounded RAG query with citations.

---

## 17. Screenshots
*(Attach application screenshots of Chat Interface and Developer Mode Debugger)*

---

## 18. Limitations
* **Scanned PDFs:** Requires OCR preprocessing for image-only PDFs.
* **Table Extractions:** Complex multi-column tables may lose structural formatting during plain text extraction.
* **Reranker Latency:** Cross-Encoder reranking adds ~130ms to total query latency.

---

## 19. Future Work
* Integration of Tesseract / OCR for scanned PDF support.
* Multi-modal document ingestion (charts and images).
* Distributed vector storage (Qdrant / Milvus) for scale (> 1,000,000 documents).
