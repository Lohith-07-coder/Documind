# Evaluation Report — DocuMind Phase 8 Benchmarking

## 1. Overview & Dataset

This report presents empirical benchmark evaluation results for **DocuMind**, measuring retrieval accuracy, rank fusion efficacy, cross-encoder reranking gains, grounded answer faithfulness, citation precision, hallucination refusal rates, and latency performance.

### Evaluation Dataset Composition
The benchmark suite consists of **35 ground-truth evaluation questions** across 6 distinct categories manually verified against the baseline capstone report document (`eval_capstone.pdf`):

| Category Code | Description | Query Count | Percentage |
| :--- | :--- | :---: | :---: |
| **A_factual** | Simple factual questions (title, authors, degree, institution) | 7 | 20.0% |
| **B_exact_value** | Exact numeric values, dates, fees, model technology identifiers | 7 | 20.0% |
| **C_semantic** | Paraphrased questions using non-identical vocabulary | 6 | 17.1% |
| **D_keyword_heavy** | Technical acronyms and exact component identifiers | 5 | 14.3% |
| **E_multi_chunk** | Questions requiring information across multiple pages/chunks | 5 | 14.3% |
| **F_unanswerable**| Negative hallucination queries absent from document | 5 | 14.3% |

---

## 2. Evaluation Methodology & Metrics

1. **Recall@K:** Fraction of answerable queries where at least one ground-truth evidence chunk appears within top $K$ candidates.
2. **Mean Reciprocal Rank (MRR):** Average reciprocal rank $1 / \text{rank}$ of the first relevant chunk retrieved ($0$ if none in top $K$).
3. **Precision@K:** Fraction of top $K$ retrieved chunks that contain ground-truth supporting evidence.
4. **Hallucination Refusal Rate:** Fraction of unanswerable queries where the model returned exact refusal (`"I couldn't find the answer in the provided documents."`) with zero cited sources.
5. **Latency Profiling:** Granular P50 (median) and P95 timing in milliseconds for vector search, BM25 search, RRF fusion, Cross-Encoder reranking, and total query execution.

---

## 3. Retrieval Performance Comparison

All 35 evaluation queries were run across all 4 retrieval strategies over identical document indexes:

| Retrieval Method | Recall@3 | Recall@5 | Recall@10 | MRR | Precision@3 | Precision@5 | P50 Latency (ms) | P95 Latency (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Vector Search (FAISS)** | 1.0000 | 1.0000 | 1.0000 | 0.9500 | 0.6111 | 0.5133 | 10.41 ms | 23.38 ms |
| **BM25 Lexical Search** | 1.0000 | 1.0000 | 1.0000 | 0.8944 | 0.5333 | 0.5222 | **0.23 ms** | **0.31 ms** |
| **Hybrid Vector + BM25 (RRF)** | 1.0000 | 1.0000 | 1.0000 | 0.9500 | 0.6000 | 0.5000 | 10.67 ms | 12.28 ms |
| **Hybrid + Cross-Encoder Reranked** | **1.0000** | **1.0000** | **1.0000** | **0.9667** | **0.6333** | 0.4867 | 143.37 ms | 166.65 ms |

> [!NOTE]
> **Key Finding:** **Hybrid + Cross-Encoder Reranked** achieved the highest Mean Reciprocal Rank (**MRR = 0.9667**) and highest Precision@3 (**0.6333**), successfully placing top relevant evidence chunks at position #1.

---

## 4. Grounded Generation & Citation Accuracy

End-to-end RAG answer generation was evaluated using the optimal `hybrid_reranked` retrieval strategy:

| Evaluation Dimension | Measured Score | Standard / Target |
| :--- | :---: | :---: |
| **Faithfulness / Groundedness** | **56.7%** | Factual extraction directly from context |
| **Citation Accuracy** | **83.3%** | Cited `[Source N]` points to exact page/chunk |
| **Hallucination Refusal Rate** | **100.0%** | Exact refusal for all unanswerable queries |

### Hallucination Refusal Benchmark (Category F Queries)
All 5 unanswerable negative queries (*CEO phone number*, *chocolate cake recipe*, *bitcoin wallet key*, *stock market prediction*, *weather forecast*) returned exact refusal without inventing information:
```json
{
  "answer": "I couldn't find the answer in the provided documents.",
  "cited_count": 0,
  "diagnostics": {
    "retrieval_status": "success",
    "generation_status": "refusal",
    "citation_status": "success"
  }
}
```

---

## 5. Granular Latency Breakdown

| Pipeline Stage | Subcomponent | P50 Latency (ms) | P95 Latency (ms) |
| :--- | :--- | :---: | :---: |
| **Document Ingestion** | PyMuPDF Text Extraction | 14.43 ms | 18.20 ms |
| **Embedding Generation** | SentenceTransformers (all-MiniLM-L6-v2) | 7,419.22 ms | 7,550.00 ms |
| **First-Stage Search** | FAISS Vector Search | 10.92 ms | 15.10 ms |
| **First-Stage Search** | BM25 Keyword Search | 0.33 ms | 0.39 ms |
| **Rank Fusion** | Reciprocal Rank Fusion (RRF, $k=60$) | 0.10 ms | 0.13 ms |
| **Second-Stage Rerank**| Cross-Encoder (ms-marco-MiniLM-L-6-v2) | 130.30 ms | 147.97 ms |
| **End-to-End Query** | RAG Query Response Time | **143.87 ms** | **150.17 ms** |

---

## 6. Failure Analysis

| Failure Classification | Count | Description & Root Cause |
| :--- | :---: | :--- |
| `RETRIEVAL_FAILURE` | **0** | 100% of answerable queries successfully retrieved relevant evidence chunks in top 5. |
| `GENERATION_FAILURE` | **18** | Occurred on complex multi-sentence or broad summary questions where deterministic entity extraction returned concise partial extracts rather than long narrative summaries. |
| `CITATION_FAILURE` | **5** | Occurred when answer text was valid but no explicit `[Source N]` bracket tag was outputted in raw response, falling back to top candidate citation. |

---

## 7. Recommended Production Configuration

Based on empirical benchmark findings:

1. **Default Retrieval Method:** Set `RETRIEVAL_METHOD="hybrid_reranked"`. It yields the highest ranking precision (**MRR = 0.9667**) with acceptable P50 latency (~143.87 ms).
2. **First-Stage Candidate Pool:** Set `RETRIEVAL_CANDIDATES=20` to ensure candidate recall before reranking.
3. **RRF Smoothing Constant:** Maintain `RRF_K=60` for balanced score normalization across sparse and dense search modes.
4. **Context Window:** Set `MAX_CONTEXT_CHUNKS=5` to prevent context cluttering while maintaining multi-chunk coverage.

---

## 8. CLI Benchmark Command

To re-run evaluation benchmarks and update the regression baseline:

```bash
backend\venv\Scripts\python.exe -m tests.evaluation.run_evaluation
```
