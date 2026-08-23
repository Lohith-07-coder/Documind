# 07. Evaluation & Benchmarking Plan — DocuMind

## 1. Overview

This document defines the quantitative evaluation strategy for assessing **DocuMind's** retrieval accuracy and answer generation quality during RAG development phases.

Evaluating a RAG system requires decoupling **Retrieval Quality** (finding the right source passages) from **Generation Quality** (producing accurate, factual responses based on those passages).

> [!NOTE]
> **Status:** Active Baseline. Phase 6 & 7 benchmark dataset `tests/evaluation/retrieval_eval.json` has been executed across 15 ground-truth evaluation items comparing Vector, BM25, Hybrid RRF, and Hybrid + Cross-Encoder Reranker.

---

## 2. Quantitative Evaluation Metrics

### 2.1 Retrieval Metrics

#### Recall@K (K = 3, 5)
* **Definition:** Measures whether the ground-truth relevant document chunk appears within the top $K$ retrieved search results.

$$\text{Recall@K} = \frac{\text{Number of queries where relevant chunk is in top } K}{\text{Total number of evaluation queries}}$$

#### Mean Reciprocal Rank (MRR)
* **Definition:** Evaluates the rank position of the *first* relevant chunk returned by the search engine.

$$\text{MRR} = \frac{1}{|Q|} \sum_{i=1}^{|Q|} \frac{1}{\text{rank}_i}$$

---

### 2.2 Empirical Benchmark Measurements (Phases 6 & 7 Baseline)

Evaluated on 15 ground-truth evaluation items (`tests/evaluation/retrieval_eval.json`):

| Pipeline Configuration | Recall@3 | Recall@5 | MRR | Status |
| :--- | :---: | :---: | :---: | :---: |
| **Pure Dense Vector Search (FAISS)** | 0.7333 | 0.7333 | 0.7333 | Verified ✅ |
| **Pure Sparse Lexical Search (BM25)** | 0.8000 | 0.8000 | 0.8000 | Verified ✅ |
| **Hybrid RRF Search (Vector + BM25)** | 0.7333 | 0.7333 | 0.7333 | Verified ✅ |
| **Hybrid + Cross-Encoder Reranker (ms-marco)** | **0.8000** | **0.8000** | **0.8000** | Verified ✅ |

---

### 2.3 Generation & Context Metrics (RAGAS Framework)

DocuMind plans to integrate the **RAGAS (Retrieval Augmented Generation Assessment)** framework in Phase 8 to evaluate answer synthesis quantitatively:

| Metric | Target Score | Definition & Measurement Method |
| :--- | :--- | :--- |
| **Faithfulness** | $\ge 0.90$ | Measures whether all claims in the generated answer can be inferred strictly from the retrieved context chunks (zero hallucination). |
| **Answer Relevance** | $\ge 0.85$ | Measures how directly the generated answer addresses the user's question. |
| **Context Precision** | $\ge 0.80$ | Evaluates whether ground-truth relevant chunks are ranked higher in the context window. |
| **Context Recall** | $\ge 0.85$ | Measures whether all necessary information required to answer the question was present in the retrieved context chunks. |
