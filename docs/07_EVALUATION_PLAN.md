# 07. Evaluation & Benchmarking Plan — DocuMind

## 1. Overview

This document defines the quantitative evaluation strategy for assessing **DocuMind's** retrieval accuracy and answer generation quality during future RAG development phases (Phase 8).

Evaluating a RAG system requires decoupling **Retrieval Quality** (finding the right source passages) from **Generation Quality** (producing accurate, factual responses based on those passages).

> [!IMPORTANT]
> **Status:** Planned. Benchmark datasets and quantitative evaluation runs described in this plan will be executed in Phase 8. No evaluation metrics in this document are fabricated or simulated.

---

## 2. Quantitative Evaluation Metrics

### 2.1 Retrieval Metrics

#### Recall@K (K = 3, 5)
* **Definition:** Measures whether the ground-truth relevant document chunk appears within the top $K$ retrieved search results.
* **Formula:**

$$\text{Recall@K} = \frac{\text{Number of queries where relevant chunk is in top } K}{\text{Total number of evaluation queries}}$$

* **Target:** $\text{Recall@3} \ge 80\%$, $\text{Recall@5} \ge 90\%$.

#### Mean Reciprocal Rank (MRR)
* **Definition:** Evaluates the rank position of the *first* relevant chunk returned by the search engine.
* **Formula:**

$$\text{MRR} = \frac{1}{|Q|} \sum_{i=1}^{|Q|} \frac{1}{\text{rank}_i}$$

Where $\text{rank}_i$ is the 1-indexed position of the first relevant chunk for query $i$.
* **Target:** $\text{MRR} \ge 0.75$.

---

### 2.2 Generation & Context Metrics (RAGAS Framework)

DocuMind plans to integrate the **RAGAS (Retrieval Augmented Generation Assessment)** framework to evaluate answer synthesis quantitatively:

| Metric | Target Score | Definition & Measurement Method |
| :--- | :--- | :--- |
| **Faithfulness** | $\ge 0.90$ | Measures whether all claims in the generated answer can be inferred strictly from the retrieved context chunks (zero hallucination). |
| **Answer Relevance** | $\ge 0.85$ | Measures how directly the generated answer addresses the user's question, ignoring conciseness or extra details. |
| **Context Precision** | $\ge 0.80$ | Evaluates whether ground-truth relevant chunks are ranked higher in the context window than irrelevant chunks. |
| **Context Recall** | $\ge 0.85$ | Measures whether all necessary information required to answer the question was present in the retrieved context chunks. |

---

## 3. Benchmark Evaluation Dataset Plan

To perform quantitative evaluation in Phase 8, a standardized benchmark test dataset consisting of **30 to 50 question-answer pairs** will be created across representative sample PDFs.

### 3.1 Dataset Schema

Each benchmark item is formatted as a structured JSON object:

```json
{
  "eval_id": "EVAL-001",
  "question": "What is the maximum file size limit for PDF uploads in DocuMind?",
  "document_name": "srs_specification.pdf",
  "relevant_page": 3,
  "relevant_chunk_id": "chunk_doc_srs_p3_c02",
  "expected_answer": "The maximum file size limit for PDF uploads is 20MB (20,971,520 bytes).",
  "query_type": "factual_extraction" // factual_extraction | conceptual_summary | keyword_lookup
}
```

### 3.2 Question Distribution Types
* **Direct Factual Questions (40%):** Explicit facts located within a single sentence or paragraph (e.g., *"What library does DocuMind use for PDF text extraction?"*).
* **Keyword & Code Lookups (30%):** Alphanumeric identifiers, configuration names, or status codes (e.g., *"What HTTP status code is returned for oversized files?"*).
* **Conceptual & Summarization Questions (30%):** Broader questions requiring multi-sentence context synthesis (e.g., *"Explain how PyMuPDF handles scanned PDFs with no text."*).

---

## 4. Planned Evaluation Experiments

In Phase 8, DocuMind will run comparative benchmarks across three planned retrieval configurations to measure relative performance improvements:

```text
┌───────────────────────────────────────────────────────────┐
│ Experiment A: Dense Vector Search Only                    │
│ Embedding: all-MiniLM-L6-v2 | Index: FAISS Cosine         │
└─────────────────────────────┬─────────────────────────────┘
                              │
                              ▼
┌───────────────────────────────────────────────────────────┐
│ Experiment B: Hybrid Search (Vector + BM25)               │
│ Dense Vector Search + BM25 Lexical | Fusion: RRF          │
└─────────────────────────────┬─────────────────────────────┘
                              │
                              ▼
┌───────────────────────────────────────────────────────────┐
│ Experiment C: Hybrid Search + Cross-Encoder Reranker       │
│ Vector + BM25 -> RRF -> Cross-Encoder (ms-marco-MiniLM)   │
└───────────────────────────────────────────────────────────┘
```

### 4.1 Comparative Metrics Table Template

Results will be recorded empirically after running Phase 8 benchmark scripts:

| Pipeline Configuration | Recall@3 | Recall@5 | MRR | Faithfulness | Answer Relevance | Query Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Exp A:** Pure Vector Search | TBD | TBD | TBD | TBD | TBD | TBD |
| **Exp B:** Vector + BM25 (Hybrid RRF) | TBD | TBD | TBD | TBD | TBD | TBD |
| **Exp C:** Hybrid + Cross-Encoder Reranker | TBD | TBD | TBD | TBD | TBD | TBD |

*(Note: "TBD" indicates values to be determined during Phase 8 benchmark execution. No metrics are pre-populated).*
