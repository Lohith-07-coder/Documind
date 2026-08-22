# DocuMind

AI Knowledge Assistant using Retrieval-Augmented Generation (RAG).

DocuMind is an intelligent document assistant built to allow users to upload complex PDF documents, extract structured text, chunk text with page-level metadata, generate 384-dimensional dense vector embeddings, index vectors in FAISS, and perform top-$k$ semantic similarity search.

---

## Current Status

* **Phase 1 — Project Foundation:** ✅ COMPLETE
* **Phase 2 — PDF Ingestion & Text Extraction:** ✅ COMPLETE
* **Phase 3 — Chunking & Metadata:** ✅ COMPLETE
* **Phase 4 — Embeddings & FAISS Vector Search:** ✅ COMPLETE
* **Phases 5 to 10 — RAG LLM Generation, Hybrid Retrieval, Reranking & Deployment:** ⬜ PLANNED

---

## Tech Stack

```text
Frontend:       React 18 + Vite (Vanilla CSS)
Backend:        Python 3.10+ + FastAPI (Uvicorn)
PDF Parsing:    PyMuPDF (fitz)
Embeddings:     SentenceTransformers (all-MiniLM-L6-v2, d=384)
Vector Store:   FAISS (IndexFlatIP with metadata & disk persistence)
API Protocol:   REST API (JSON)
Testing:        Pytest + TestClient
Containerization: Docker + Docker Compose
```

---

## Active System Architecture (Phases 1, 2, 3 & 4)

```text
React Frontend (Vite)
      ↓ REST API (HTTP)
FastAPI Backend (Uvicorn)
      ↓
PDF Upload Validation (Format, MIME, Size < 20MB)
      ↓
PyMuPDF Text Extractor (Page-by-page text parsing)
      ↓
Token-Aware Text Chunker (500 chars / 50 overlap, page metadata binding)
      ↓
SentenceTransformers Embedder (all-MiniLM-L6-v2, 384-dim normalized dense vectors)
      ↓
FAISS Vector Index (IndexFlatIP inner product / cosine similarity, persisted to data/vector_store)
      ↓
Semantic Vector Search Endpoint (POST /api/search) & React Search Debugging UI
```

---

## Current Functionality

* **PDF Ingestion & Processing:** Upload PDF files via drag-and-drop or file dialog with validation (extension, MIME, < 20MB).
* **Page-by-Page Extraction:** Parses PDF streams in memory using PyMuPDF (`fitz`), preserving 1-indexed page numbers.
* **Token-Aware Chunking:** Splits text into uniform semantic chunks (`CHUNK_SIZE=500`, `CHUNK_OVERLAP=50`) while binding document IDs and all spanned page numbers (`page_numbers: List[int]`).
* **Dense Vector Embeddings:** Encodes text chunks and search queries using `sentence-transformers/all-MiniLM-L6-v2` into 384-dimensional $L_2$-normalized float32 vectors.
* **FAISS Vector Indexing & Persistence:** Stores vectors in FAISS `IndexFlatIP` (inner product = cosine similarity on normalized vectors), maintains metadata mappings, and persists index binaries and JSON metadata to `data/vector_store/`.
* **Semantic Search API:** `POST /api/search` accepts natural language queries and `top_k` parameter, returning top semantically relevant chunks with similarity scores.
* **Interactive Frontend Debugger:** React dashboard component rendering connection health, document upload summary, page previews, and a live Semantic Search debugging interface.
* **Automated Unit & Integration Tests:** Pytest test suite (`test_health.py`, `test_documents.py`, `test_chunking.py`, `test_embeddings.py`, `test_vector_search.py`, `test_integration.py`).

---

## Documentation

Full project documentation is available in the `docs/` directory:

- [01. PRD (Product Requirements Document)](docs/01_PRD.md)
- [02. SRS (Software Requirements Specification)](docs/02_SRS.md)
- [03. System Architecture](docs/03_SYSTEM_ARCHITECTURE.md)
- [04. UI/UX Specification](docs/04_UI_UX_SPECIFICATION.md)
- [05. Development Plan & Roadmap](docs/05_DEVELOPMENT_PLAN.md)
- [06. RAG Design & Retrieval Architecture](docs/06_RAG_DESIGN.md)
- [07. Evaluation & Benchmarking Plan](docs/07_EVALUATION_PLAN.md)

---

## Development Roadmap

| Phase | Description | Status |
| :--- | :--- | :---: |
| **Phase 1** | Project Foundation (FastAPI + React + Health Verification) | ✅ Complete |
| **Phase 2** | PDF Ingestion & Text Extraction (PyMuPDF + Validation + UI) | ✅ Complete |
| **Phase 3** | Chunking Strategy & Metadata Binding (TextChunker + Page Tracking) | ✅ Complete |
| **Phase 4** | Embeddings + Vector Search (all-MiniLM-L6-v2 + FAISS + /api/search) | ✅ Complete |
| **Phase 5** | Basic RAG Pipeline (LLM Context Answer Generation) | ⬜ Planned |
| **Phase 6** | Hybrid Retrieval (Vector Search + BM25 + RRF) | ⬜ Planned |
| **Phase 7** | Cross-Encoder Re-ranking | ⬜ Planned |
| **Phase 8** | Quantitative Evaluation (Benchmark Dataset + RAGAS Metrics) | ⬜ Planned |
| **Phase 9** | Multi-Document Reasoning | ⬜ Planned |
| **Phase 10**| Production UI, Streaming Chat & Containerized Deployment | ⬜ Planned |

---

## Getting Started

### Prerequisites

* Python 3.10+
* Node.js 18+ and npm
* Docker & Docker Compose (Optional)

---

### Running the Backend

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create and activate a virtual environment:
   * **Windows (PowerShell / Command Prompt):**
     ```cmd
     python -m venv venv
     venv\Scripts\activate
     ```
   * **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Run the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload
   ```

   * API Server: `http://localhost:8000`
   * Interactive OpenAPI Docs: `http://localhost:8000/docs`
   * ReDoc Documentation: `http://localhost:8000/redoc`

---

### Running the Frontend

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install Node dependencies:
   ```bash
   npm install
   ```

3. Launch Vite development server:
   ```bash
   npm run dev
   ```

   * Frontend App: `http://localhost:5173`

---

### Running Tests

Execute the automated test suite from the root directory:

```bash
backend\venv\Scripts\python.exe -m pytest
```

---

### Running with Docker Compose

To launch both frontend and backend services in containers:

```bash
docker-compose up --build
```
