# Technical Decisions & Architectural Tradeoffs — DocuMind

This document details the architectural decisions, design patterns, and technology selections made during the development of **DocuMind**.

---

## 1. Hybrid Search vs. Single-Retriever Systems

### Why Not Vector Search Only?
Dense vector embeddings excel at capturing broad semantic intent (e.g. mapping *"spoken audio transcribing"* to *"OpenAI Whisper"*). However, vector search frequently fails on exact keyword matching for proper nouns, serial numbers, product IDs, or specific model acronyms.

### Why Not BM25 Keyword Search Only?
BM25 sparse search provides sub-millisecond keyword retrieval, but fails entirely when queries use different vocabulary or paraphrased concepts from the source text (e.g. *"tuition fee cost"* vs *"annual educational amount"*).

### Solution: Reciprocal Rank Fusion (RRF)
DocuMind implements Reciprocal Rank Fusion (RRF) with constant $k=60$:
$$RRF\_Score(d) = \sum_{m \in \{\text{vector}, \text{bm25}\}} \frac{1}{60 + \text{rank}_m(d)}$$
RRF merges dense similarity scores and sparse BM25 scores without requiring score normalization or arbitrary weighting hyper-parameters.

---

## 2. Two-Stage Retrieval with Cross-Encoder Reranking

### Why Reranking?
Bi-encoder embedding models process query vectors and chunk vectors independently. While fast for initial search, they miss complex query-document interactions.

Cross-Encoders process the query and document chunk jointly through transformer attention layers, evaluating exact context relevance. Empirically, adding Cross-Encoder reranking increased DocuMind's Mean Reciprocal Rank (MRR) from **0.8944 to 0.9667**.

### Performance Tradeoff
Because Cross-Encoder inference requires ~130ms on CPU, running it across 10,000 document chunks is impractical. DocuMind restricts Cross-Encoder batch prediction to the **Top 20 candidates** retrieved by RRF, achieving high accuracy with acceptable query latency.

---

## 3. Fine-Tuning vs. Retrieval-Augmented Generation (RAG)

| Dimension | Fine-Tuning | Grounded RAG (DocuMind) |
| :--- | :--- | :--- |
| **Data Freshness** | Static (requires re-training) | Real-time (instant PDF upload & index) |
| **Hallucination Rate** | High risk of hallucination | Minimized (strict grounding & refusal) |
| **Auditability** | Black box weights | Exact `[Source N]` page citations |
| **Cost & Compute** | Expensive GPU training | Low CPU/GPU inference cost |

---

## 4. PyMuPDF vs. Other PDF Parsers

`PyMuPDF` (`fitz`) was selected over `PyPDF2` and `pdfplumber` because:
* **Speed:** PyMuPDF is implemented in C (`MuPDF`), executing page parsing in <15ms (10x faster than pure-Python `PyPDF2`).
* **Page Traceability:** Accurately tracks exact page boundaries for citation mapping.
