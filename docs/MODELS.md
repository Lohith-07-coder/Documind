# Model Specifications & Selection Rationale — DocuMind

This document details the technical specifications, selection rationale, inputs/outputs, performance tradeoffs, and limitations for all AI models and database indices used in **DocuMind**.

---

## 1. Embedding Model: `sentence-transformers/all-MiniLM-L6-v2`

* **Purpose:** Maps text chunks into dense 384-dimensional vector space for semantic similarity search.
* **Input:** Raw string text chunks (up to 256 tokens).
* **Output:** 384-dimensional `float32` normalized numpy array.
* **Why Selected:** Exceptional balance of execution speed and semantic representation quality on standard benchmark tasks (MTEB). Small memory footprint (~80MB model size) allows local CPU execution with sub-15ms embedding time per query.
* **Tradeoffs & Limitations:** Truncates inputs longer than 256 tokens; lower accuracy on highly domain-specific legal or medical jargon compared to larger 1024-dimensional models (e.g. `bge-large-en-v1.5`).

---

## 2. Vector Database: `faiss.IndexFlatIP`

* **Purpose:** Stores dense vector embeddings and computes exact nearest-neighbor search.
* **Input:** 384-dimensional query vector.
* **Output:** Ranked list of FAISS integer IDs and inner product similarity scores.
* **Why Selected:** Fast C++ inner product calculations. On L2-normalized vectors, inner product is mathematically identical to Cosine Similarity.
* **Tradeoffs & Limitations:** `IndexFlatIP` performs exhaustive brute-force search. While fast for datasets up to 100,000 vectors, datasets exceeding 1,000,000 vectors require approximate nearest neighbor indexing (`IndexIVFFlat` or `HNSW`).

---

## 3. Sparse Lexical Search: `rank_bm25` (`BM25Okapi`)

* **Purpose:** Performs exact keyword matching over tokenized text chunks.
* **Input:** Tokenized natural language query terms.
* **Output:** BM25 similarity scores for all indexed chunks.
* **Why Selected:** Complements dense semantic search by surfacing exact technical terms, product codes, model acronyms, and proper names that dense embeddings miss. Sub-millisecond latency (0.23 ms P50).
* **Tradeoffs & Limitations:** Insensitive to word order, context, or semantic synonyms. Fails on paraphrased queries that do not share exact vocabulary.

---

## 4. Cross-Encoder Reranker: `cross-encoder/ms-marco-MiniLM-L-6-v2`

* **Purpose:** Re-scores top candidate pools using joint attention over `(query, chunk)` pairs.
* **Input:** Tuple pairs `[(query_str, chunk_text_1), (query_str, chunk_text_2), ...]`.
* **Output:** Continuous relevance logit score per candidate pair.
* **Why Selected:** Dramatically improves top-1 ranking precision (**MRR = 0.9667** vs 0.8944 for BM25). Unlike bi-encoders that process query and text separately, cross-encoders model full inter-token attention.
* **Tradeoffs & Limitations:** Higher computational complexity ($O(N \times L)$). Adds ~130ms latency to query execution, making it suitable as a second-stage reranker over top 20 candidates rather than a first-stage search over the entire corpus.

---

## 5. LLM Provider: `OpenAILLMProvider` & `MockLLMProvider`

* **Purpose:** Generates grounded natural language answers with source citations based on context blocks.
* **Input:** Formatted prompt payload containing system grounding directives, query string, and `[Source N]` context blocks.
* **Output:** Natural language answer containing square-bracket citations (e.g. `[Source 1]`) or exact refusal message (`"I couldn't find the answer in the provided documents."`).
* **Why Selected:** Enforces zero outside knowledge, deterministic temperature (`temperature=0.0`), and exact entity preservation. Includes offline `MockLLMProvider` for keyless development and testing.
* **Tradeoffs & Limitations:** Subject to context window token limits (~4,096 tokens). Depends on context builder chunk selection quality.
