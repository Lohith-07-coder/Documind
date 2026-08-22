# 04. UI/UX Specification — DocuMind

## 1. Overview

This document specifies the user interface layout, design system, screens, interaction states, and user experience guidelines for the **DocuMind** web client.

---

## 2. Target Conceptual Layout (Target Desktop Interface)

The target user interface provides a dual-column desktop layout separating document management from conversational document Q&A:

```text
┌────────────────────────────────────────────────────────────────────────┐
│  DocuMind AI  ⚡ Connected                               [ Documents ] │
├───────────────────────────────┬────────────────────────────────────────┤
│                               │                                        │
│  Document Library             │  Chat & Retrieval Workspace            │
│  ─────────────────            │  ──────────────────────────            │
│                               │                                        │
│  [+] Upload New PDF           │  👤 User Question                      │
│                               │  "What is the system architecture?"    │
│  📄 architecture_spec.pdf     │                                        │
│     3 pages • Processed       │  🤖 DocuMind Assistant                 │
│                               │  "DocuMind uses a React frontend and   │
│  📄 research_paper.pdf        │   FastAPI backend with PyMuPDF text    │
│     12 pages • Processed      │   extraction..."                       │
│                               │                                        │
│  📄 scanned_invoice.pdf       │  📌 Sources & Citations                │
│     1 page • No Text Found    │  • architecture_spec.pdf [Page 1]      │
│                               │  • architecture_spec.pdf [Page 3]      │
│                               │                                        │
│                               ├────────────────────────────────────────┤
│                               │ [ Ask a question about your docs... ]  │
└───────────────────────────────┴────────────────────────────────────────┘
```

---

## 3. Screen Breakdown

### 3.1 Implemented Screens & Components (Phases 1 & 2)

```text
[Header Navigation] ──> Status Indicator (Checking / Connected / Disconnected)
         │
         ▼
[Phase 2 Ingestion Workspace]
  ├── System Health Card (GET /api/health verification, re-check, Swagger link)
  ├── Architecture Roadmap Card (Phases 1-10 overview)
  └── PDF Ingestion Component
        ├── File Upload Box (Drag-and-drop zone, file input, size indicator)
        ├── Status Alert Notifications (Success, Warning, Error)
        ├── Document Summary Meta Card (UUID, filename, page count, status)
        └── Accordion Text Preview (Collapsible page-by-page text cards)
```

#### Implemented UI Capabilities:
* **System Health Badge:** Real-time health status indicator (`GET /api/health`) in the header showing server connectivity status.
* **Drag-and-Drop Ingestion Card:** Single-file PDF picker supporting browser file dialogs and drop events.
* **Status Badges:** Color-coded status pills (`Connected`, `Processed`, `No Text Found`, `Error`).
* **Structured Text Previewer:** Collapsible accordions rendering extracted page contents and page numbers.

### 3.2 Planned Screens & Components (Phases 3 to 10 — Future)

* **Document Library Sidebar:** Managed list of uploaded PDFs with selection checkboxes for multi-document querying.
* **Conversational Chat Interface:** Continuous message thread rendering user prompts, AI responses, and typing indicators.
* **Streaming Response Engine:** Token-by-token text streaming for real-time answer generation feedback.
* **Interactive Source Citation Viewer:** Embedded PDF page preview drawer highlighting matching source text chunks.
* **RAG Configuration Panel:** User options for tuning chunk sizes, retrieval top-$k$ parameters, and model selection.

---

## 4. UI Interaction States

The interface handles operational UI states gracefully across components:

| State | Visual Indicator / Behavior | Trigger Condition |
| :--- | :--- | :--- |
| **Idle / Empty State** | Upload box displays call-to-action: *"Drag & drop a PDF here, or click to browse"*. | Application start or before file selection. |
| **Uploading / Processing**| Interactive spinner with message: *"Uploading and extracting text page-by-page..."*. Upload button disabled. | File upload request actively executing. |
| **Success State** | Green success alert, document metadata card displayed, page text accordion rendered. | HTTP `200 OK` with `status: "processed"`. |
| **No Text Found** | Amber warning alert: *"No extractable text found in this PDF. It may be scanned or image-based."* | HTTP `200 OK` with `status: "no_text_found"`. |
| **Client/Server Error** | Red error alert displaying detail message (e.g., *"File size exceeds 20MB"*). | HTTP `400`, `413`, or `500` response. |
| **Backend Offline** | Header badge turns red (`Disconnected`), system health card displays error details and Re-check button. | Network failure or backend server unreachable. |

---

## 5. Design System & Style Guidelines

### 5.1 Color Palette
* **Background Primary:** Dark theme `#0f172a` (Slate 900)
* **Card Surface:** `#1e293b` (Slate 800) with subtle borders `#334155` (Slate 700)
* **Accent Primary:** Indigo/Violet gradient `#6366f1` $\rightarrow$ `#8b5cf6`
* **Success Indicator:** Emerald `#34d399` / `#059669`
* **Warning Indicator:** Amber `#fbbf24` / `#d97706`
* **Error Indicator:** Red `#f87171` / `#dc2626`
* **Text Primary:** Light Slate `#f8fafc`
* **Text Secondary:** Slate Muted `#94a3b8`

### 5.2 Typography & Spacing
* **Font Family:** System UI font stack (`-apple-system`, `BlinkMacSystemFont`, `'Segoe UI'`, `Roboto`, `Helvetica`, `sans-serif`).
* **Hierarchy:**
  * Application Title: `1.5rem`, Bold (`700`)
  * Section Headers: `1.25rem`, Semi-bold (`600`)
  * Body Text: `0.95rem`, Regular (`400`), Line Height `1.6`
  * Metadata / Monospace: `0.85rem`, `'Fira Code'`, `'Courier New'`

### 5.3 Design Principles
1. **Clarity Over Complexity:** Present document metadata and page text cleanly without visual noise.
2. **Immediate System Feedback:** Every user action (uploading, checking status, toggling pages) must provide instant visual feedback.
3. **Accessible Contrast:** Text elements must maintain strong contrast ratios against dark background surfaces.
4. **Responsive Layout:** Fluid grid components adapt seamlessly from desktop monitors down to mobile viewports.
