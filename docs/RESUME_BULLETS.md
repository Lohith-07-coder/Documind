# DocuMind — Resume Bullets & Project Descriptions

This document provides 3 tailored versions of resume bullet points and project descriptions featuring **actual measured empirical metrics** from the Phase 8 evaluation benchmark suite.

---

## Version A: One-Line Resume Bullet (Clean & Impactful)

> **DocuMind — AI Knowledge Assistant:** Built a production-hardened RAG system combining FAISS dense vector search and BM25 lexical retrieval with Cross-Encoder reranking and grounded LLM generation, achieving **0.9667 MRR** and **100% hallucination refusal rate** across 35 benchmark evaluation queries.

---

## Version B: Two-Line Resume Bullet (Technical Focus)

> **DocuMind — Production RAG System:** Engineered an enterprise AI knowledge assistant using FastAPI, React, PyMuPDF, FAISS (`all-MiniLM-L6-v2`), BM25, and Reciprocal Rank Fusion (RRF); integrated a Cross-Encoder reranker (`ms-marco-MiniLM-L-6-v2`) to boost retrieval **MRR to 0.9667** with **143ms P50 latency**.
> Implemented untrusted data prompt injection defense, document isolation filtering, structured JSON error handling, `X-Request-ID` tracing, and automated Docker containerization.

---

## Version C: Full Technical Project Description (Portfolio & Interview Showcase)

### DocuMind — Grounded Retrieval-Augmented Generation (RAG) System

* **Architecture:** Architected an end-to-end grounded RAG knowledge assistant for PDF document understanding using FastAPI, Vite React, PyMuPDF, SentenceTransformers, FAISS, and BM25.
* **Hybrid Retrieval & Reranking:** Implemented two-stage hybrid retrieval combining dense semantic similarity (`faiss.IndexFlatIP`) and sparse keyword matching (`BM25Okapi`) merged via Reciprocal Rank Fusion ($k=60$). Integrated second-stage Cross-Encoder batch reranking (`ms-marco-MiniLM-L-6-v2`), improving ranking accuracy from **0.8944 to 0.9667 MRR**.
* **Grounded Answer Generation:** Engineered prompt injection defense framing document text as untrusted data, enforcing zero outside knowledge and exact page-level citations (`[Source N]`); achieved a **100% refusal rate** on unanswerable negative queries.
* **Production Hardening & Observability:** Implemented `%PDF-` binary magic header validation, 20MB file size limits, IP sliding-window rate limiting, `X-Request-ID` request tracing, `/api/ready` readiness checks, and multi-stage Docker containerization.
* **Empirical Benchmarking:** Developed automated evaluation CLI runner (`run_evaluation.py`) measuring **1.0000 Recall@5**, **0.9667 MRR**, **83.3% citation accuracy**, and **143.87 ms P50 query latency** across 35 ground-truth evaluation questions.
