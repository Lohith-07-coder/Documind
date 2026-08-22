# 02. Software Requirements Specification (SRS) — DocuMind

## 1. Introduction

This document specifies the software requirements for **DocuMind**, covering both implemented capabilities (Phase 1 & Phase 2) and planned functional requirements (Phases 3 to 10).

---

## 2. Functional Requirements

### 2.1 Implemented Functional Requirements (Phases 1 & 2)

```text
[FR-001: PDF Upload] ──> [FR-002: PDF Validation] ──> [FR-003: Text Extraction]
                                                             │
[FR-005: Document ID] <── [FR-004: Page Metadata] <──────────┘
```

#### FR-001 — PDF Upload
* **Description:** The system shall provide an HTTP endpoint (`POST /api/documents/upload`) allowing clients to upload PDF files using multipart form data (`file`).
* **Input:** Multipart file payload.
* **Output:** JSON object containing document metadata and page text.
* **Status:** ✅ Implemented

#### FR-002 — PDF Validation
* **Description:** The system shall validate uploaded files before processing. Validation rules:
  1. File presence: Must contain non-empty file content.
  2. File extension: Filename must end with `.pdf` (case-insensitive).
  3. MIME type check: Allowed MIME types include `application/pdf`, `application/x-pdf`, `application/acrobat`, `applications/vnd.pdf`, `text/pdf`, `text/x-pdf`, `application/octet-stream`.
  4. File size limit: Must not exceed configured maximum upload limit (default: 20MB / `20,971,520` bytes).
  5. File integrity: Stream must parse successfully with PyMuPDF (`fitz`).
* **Status:** ✅ Implemented

#### FR-003 — Text Extraction
* **Description:** The system shall process valid PDF files page-by-page using PyMuPDF (`fitz.open(stream=..., filetype="pdf")`), extracting UTF-8 plain text for every individual page.
* **Status:** ✅ Implemented

#### FR-004 — Page Metadata Preservation
* **Description:** The system shall preserve page-level metadata, returning structured JSON containing:
  * `document_name`: Original filename.
  * `page_count`: Total number of pages in the PDF document.
  * `extracted_pages`: Number of pages processed.
  * `status`: Processing status (`processed` or `no_text_found`).
  * `message`: Human-readable status message.
  * `pages`: Array of objects containing 1-indexed `page_number` and extracted text `text`.
* **Status:** ✅ Implemented

#### FR-005 — Document Identification
* **Description:** The system shall generate a unique document ID (`UUIDv4`) upon successful document upload and text extraction.
* **Status:** ✅ Implemented

---

### 2.2 Planned Functional Requirements (Phases 3 to 10 — Future)

#### FR-006 — Text Chunking Strategy
* **Description:** The system shall split page-level text into uniform semantic chunks with configurable chunk sizes (e.g., 500 characters) and chunk overlap (e.g., 50 characters), preserving page metadata for each chunk.
* **Status:** ⬜ Planned (Phase 3)

#### FR-007 — Embedding Generation
* **Description:** The system shall generate dense vector embeddings for text chunks using a local or API-based embedding model (e.g., `all-MiniLM-L6-v2` or OpenAI embeddings).
* **Status:** ⬜ Planned (Phase 4)

#### FR-008 — Semantic Retrieval (Vector Search)
* **Description:** The system shall store chunk vectors in a vector database (e.g., FAISS) and perform k-Nearest Neighbor ($k$-NN) cosine similarity search for incoming natural language queries.
* **Status:** ⬜ Planned (Phase 4 & 5)

#### FR-009 — Hybrid Retrieval (Vector + BM25)
* **Description:** The system shall execute sparse lexical keyword retrieval (BM25) alongside dense vector search, merging ranked result lists using Reciprocal Rank Fusion (RRF).
* **Status:** ⬜ Planned (Phase 6)

#### FR-010 — Cross-Encoder Re-ranking
* **Description:** The system shall re-rank top candidate chunks using a Cross-Encoder reranking model to improve context relevance prior to prompt construction.
* **Status:** ⬜ Planned (Phase 7)

#### FR-011 — Grounded Answer Generation
* **Description:** The system shall pass retrieved candidate chunks and user questions to a Large Language Model (LLM) using strict system instructions to generate factual, grounded responses.
* **Status:** ⬜ Planned (Phase 5)

#### FR-012 — Source Citations & Attribution
* **Description:** The system shall append source citations to LLM-generated answers, mapping statements to document names, page numbers, and chunk references.
* **Status:** ⬜ Planned (Phase 10)

---

## 3. Non-Functional Requirements

### 3.1 Performance
* **Upload Processing:** PDF parsing for standard digital documents (< 20 pages) shall complete in $< 1.5$ seconds under local development settings.
* **Memory Efficiency:** PDF streams are processed in memory using PyMuPDF without writing temporary files to disk.

### 3.2 Scalability
* **Stateless API:** FastAPI request handlers are stateless, enabling horizontal scaling behind a load balancer.
* **Asynchronous Execution:** Async request routing prevents blocking on concurrent upload requests.

### 3.3 Security
* **CORS Policy:** FastAPI CORS middleware explicitly restricts origins (defaulting to Vite client at `http://localhost:5173`) with strict header and method control.
* **File Validation:** Strict extension and content inspection prevents arbitrary file execution or binary injection.

### 3.4 Reliability & Resilience
* **Graceful Degradation:** Scanned or image-only PDFs return `status: "no_text_found"` with explanatory messages rather than crashing or throwing unhandled server exceptions.
* **Resource Cleanup:** PyMuPDF document handles (`fitz.Document`) are guaranteed to close using `try...finally` blocks.

### 3.5 Maintainability
* **Modular Code Structure:** Decoupled modules for configuration (`app/config.py`), ingestion logic (`app/ingestion/pdf_extractor.py`), and routes (`app/api/documents.py`).
* **Automated Test Coverage:** Pytest suite covering valid PDFs, invalid file types, oversized payloads, corrupted streams, empty documents, and multi-page texts.

### 3.6 Usability
* **Instant Visual Feedback:** React frontend provides status indicators, toast/card notifications, connection state verification, and collapsible page text previews.

---

## 4. System Constraints

* **PDF Document Scope:** Currently supports digital PDF documents (`.pdf`). Image formats (`.png`, `.jpg`), Word docs (`.docx`), and plain text are excluded.
* **No OCR Capabilities:** Scanned PDF documents containing bitmap images without embedded text streams will return empty text (`status: "no_text_found"`). Optical Character Recognition (OCR) is not currently integrated.
* **In-Memory Volatile Storage:** Document text extracted during uploads is returned in the API response payload. In-memory or vector persistence is not yet active.
* **Local Development Environment:** Initially configured for single-node local execution (FastAPI on port `8000`, Vite on port `5173`).

---

## 5. Error Handling Requirements

The system handles operational edge cases gracefully:

| Scenario | Trigger / Condition | HTTP Code | Error Response / System Behavior |
| :--- | :--- | :--- | :--- |
| **Missing File** | Request payload omits file. | `400 Bad Request` | `"No file uploaded. Please select a valid PDF file."` |
| **Invalid Extension** | File lacks `.pdf` extension (e.g. `.jpg`). | `400 Bad Request` | `"Unsupported file type. Only PDF files (.pdf) are allowed."` |
| **Invalid MIME Type** | Non-PDF Content-Type provided. | `400 Bad Request` | `"Invalid file content type '...'. Expected PDF document."` |
| **File Too Large** | File payload exceeds 20MB limit. | `413 Payload Too Large` | `"File size exceeds maximum upload limit of 20MB."` |
| **Corrupted PDF** | Malformed PDF header / binary stream. | `400 Bad Request` | `"Failed to parse PDF document. File may be corrupted..."` |
| **Empty PDF** | File contains 0 bytes or 0 pages. | `400 Bad Request` | `"PDF file content is empty."` / `"PDF contains 0 pages."` |
| **Scanned/Image PDF**| PDF contains 0 extractable text characters.| `200 OK` (Handled) | `status: "no_text_found"`, message: `"No extractable text found..."` |
| **Backend Offline** | Frontend cannot reach FastAPI server. | Client Connection Error | UI displays disconnected status banner with re-check button. |
