# DocuMind

AI Knowledge Assistant using Retrieval-Augmented Generation (RAG).

DocuMind is an intelligent document assistant built to allow users to upload complex PDF documents, extract structured text, and eventually ask natural-language questions with accurate, grounded responses backed by page-level source citations.

---

## Current Status

* **Phase 1 — Project Foundation:** ✅ COMPLETE
* **Phase 2 — PDF Ingestion & Text Extraction:** ✅ COMPLETE
* **Phases 3 to 10 — RAG Pipeline, Retrieval, Evaluation & UI Polish:** ⬜ PLANNED

---

## Tech Stack

```text
Frontend:       React 18 + Vite (Vanilla CSS)
Backend:        Python 3.10+ + FastAPI (Uvicorn)
PDF Parsing:    PyMuPDF (fitz)
API Protocol:   REST API (JSON)
Testing:        Pytest + TestClient
Containerization: Docker + Docker Compose
```

---

## System Architecture

### Current Workflow (Phases 1 & 2 — Implemented)

```text
React Frontend (Vite)
      ↓ REST API (HTTP)
FastAPI Backend (Uvicorn)
      ↓
PDF Upload Validation (Format, MIME, Size < 20MB)
      ↓
PyMuPDF Text Extractor
      ↓
Page-by-Page Text & Metadata Extraction
      ↓
Structured JSON Response (UUID, metadata, page text)
      ↓
React UI Text Preview & System Health Indicator
```

### Planned RAG Architecture (Phases 3 to 10 — Future)

```text
PDF Document
 ↓
Page Extraction (PyMuPDF)
 ↓
Semantic Text Chunking
 ↓
Dense Vector Embeddings & BM25 Sparse Indexing
 ↓
Vector Store (FAISS) + BM25 Lexical Search
 ↓
Reciprocal Rank Fusion (RRF)
 ↓
Cross-Encoder Reranking
 ↓
Top Relevant Context Chunks
 ↓
LLM Answer Generation
 ↓
Grounded Answer + Page-Level Source Citations
```

---

## Current Functionality

* **PDF Ingestion:** Upload PDF files via drag-and-drop or file dialog.
* **Payload Validation:** Enforces PDF extension checks, MIME type verification, file integrity checks, and a 20MB maximum size limit.
* **Page-by-Page Extraction:** Parses PDF streams in memory using PyMuPDF (`fitz`), preserving 1-indexed page numbers.
* **Document Identification:** Generates unique `UUIDv4` identifiers for each processed document.
* **Image/Scanned PDF Handling:** Detects PDFs with no extractable text stream and returns status `no_text_found` with explanatory feedback.
* **Interactive Frontend:** Displays connection health, document summary metadata, and collapsible page text previews.
* **Automated Unit Tests:** Pytest suite testing valid uploads, non-PDF rejections, size limits, corrupted PDFs, scanned PDFs, and multi-page documents.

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
| **Phase 3** | Chunking Strategy & Metadata Binding | ⬜ Planned |
| **Phase 4** | Embeddings + Vector Search (FAISS Indexing) | ⬜ Planned |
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
pytest
```

---

### Running with Docker Compose

To launch both frontend and backend services in containers:

```bash
docker-compose up --build
```
