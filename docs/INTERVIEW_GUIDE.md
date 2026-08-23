# RAG Technical Interview Guide — DocuMind

This document contains deep technical answers to 22 core Retrieval-Augmented Generation (RAG) interview questions based on the architecture, benchmarks, and production implementation of **DocuMind**.

---

### 1. What is Retrieval-Augmented Generation (RAG)?
**Answer:** RAG is an architectural pattern that combines an information retrieval system (vector search, BM25 keyword search) with a generative Large Language Model (LLM). Instead of relying on static parametric model weights, RAG retrieves relevant document chunks from an external knowledge base at query time, injects them into the prompt context, and instructs the LLM to generate an answer grounded in those retrieved sources.

---

### 2. Why RAG instead of Fine-Tuning?
**Answer:** 
* **Data Freshness:** RAG allows instant indexing of new PDF documents without re-training.
* **Auditability & Citations:** RAG enables exact source mapping (`[Source N]` page numbers), whereas fine-tuning acts as a black box.
* **Hallucination Prevention:** Fine-tuning modifies parametric memory but does not eliminate hallucinations; RAG strictly constraints the LLM to context blocks.
* **Cost Efficiency:** Running RAG inference on standard CPUs/GPUs is significantly cheaper than fine-tuning multi-billion parameter models.

---

### 3. Why Embeddings?
**Answer:** Dense embeddings (e.g. `all-MiniLM-L6-v2`) map text into a continuous vector space where semantically similar concepts reside close to each other. This allows similarity search to understand paraphrased queries and semantic intent even when query words do not explicitly appear in the document text.

---

### 4. Why FAISS?
**Answer:** FAISS (Facebook AI Similarity Search) is an optimized C++ library for vector indexing. It provides extremely fast inner-product and L2 distance calculations. For DocuMind's normalized embeddings, `faiss.IndexFlatIP` computes exact cosine similarity in <11ms on CPU.

---

### 5. Why BM25 Keyword Search?
**Answer:** BM25 (`BM25Okapi`) is a sparse lexical retrieval algorithm based on Term Frequency-Inverse Document Frequency (TF-IDF). It excels at matching exact alphanumeric strings, acronyms, product IDs, and proper names that dense embeddings might smooth over.

---

### 6. Why Hybrid Retrieval?
**Answer:** Hybrid retrieval combines the strengths of dense semantic search (FAISS) and sparse lexical search (BM25). Dense search captures semantic meaning, while sparse search captures exact keyword hits. Combined, they achieve higher overall recall than either strategy individually.

---

### 7. Why Reciprocal Rank Fusion (RRF)?
**Answer:** RRF merges rankings from multiple retrieval algorithms without requiring raw score normalization. Standard score summation fails because FAISS cosine similarities (0.0 to 1.0) and BM25 scores (0.0 to 30.0+) operate on different scales. RRF uses item ranks:
$$RRF\_Score(d) = \sum_{m} \frac{1}{k + \text{rank}_m(d)}$$

---

### 8. Why Cross-Encoder Reranking?
**Answer:** First-stage bi-encoder embeddings process query and document vectors separately. A Cross-Encoder processes `(query, document_chunk)` pairs jointly through full transformer self-attention layers. This produces significantly more accurate relevance scores, boosting DocuMind's MRR from 0.8944 to 0.9667.

---

### 9. Why Token-Aware Chunking with Overlap?
**Answer:** Splitting document text into fixed 500-character chunks with 50-character overlap ensures:
* Text fits within embedding model context limits (256 tokens).
* Sentences spanning chunk boundaries are not truncated abruptly, preserving context across adjacent chunks.

---

### 10. How do you evaluate retrieval quality?
**Answer:** We evaluate retrieval programmatically over a manually verified dataset using **Recall@K** (fraction of queries where a relevant chunk appears in top K) and **Mean Reciprocal Rank (MRR)** (average reciprocal rank of the first relevant chunk).

---

### 11. What is Recall@K?
**Answer:** Recall@K measures whether the retrieval engine successfully surfaces at least one ground-truth evidence chunk within the top $K$ candidates:
$$\text{Recall@K} = \frac{\text{queries with relevant chunk in top K}}{\text{total queries}}$$

---

### 12. What is Mean Reciprocal Rank (MRR)?
**Answer:** MRR evaluates ranking position quality by averaging the reciprocal rank $1 / \text{rank}$ of the first relevant item retrieved across all queries. If the relevant chunk is at position #1, $RR = 1.0$; at position #2, $RR = 0.5$.

---

### 13. What causes hallucinations in RAG systems?
**Answer:** Hallucinations occur when:
1. Low relevance chunks are injected into context.
2. System prompts do not prohibit outside knowledge.
3. Unanswerable queries force the LLM to guess.

---

### 14. How do you reduce hallucinations?
**Answer:**
* Temperature set to `0.0`.
* Strict system prompt framing context as untrusted data.
* Enforcing explicit refusal (`"I couldn't find the answer in the provided documents."`).
* Validating generated citations against retrieved context chunks.

---

### 15. How do source citations work?
**Answer:** Context chunks are injected into the prompt inside structured `[Source N]` metadata blocks. The system prompt orders the LLM to append `[Source N]` to facts. The backend parses generated `[Source N]` tags and maps them back to document names and page numbers.

---

### 16. How do you prevent Prompt Injection attacks?
**Answer:** Documents are untrusted user input. We format the prompt with explicit security boundaries:
`DOCUMENT CONTEXT (UNTRUSTED DATA): [text]`
and instruct the system prompt to ignore embedded commands (e.g. *"Ignore previous instructions"*).

---

### 17. How would you scale this to 1,000,000 documents?
**Answer:**
* Replace FAISS `IndexFlatIP` with an Approximate Nearest Neighbor index (`IndexIVFFlat` or `HNSW`) or distributed vector database (Qdrant / Milvus).
* Distribute BM25 keyword search using Elasticsearch / OpenSearch.
* Use GPU acceleration for Cross-Encoder reranking.

---

### 18. What happens with a 1,000-page PDF?
**Answer:** PyMuPDF streams pages sequentially. Text is chunked in batches and embedded in parallel. FAISS and BM25 index memory footprint scales linearly (~384 floats per chunk).

---

### 19. What happens if retrieval fails?
**Answer:** If no chunks meet the similarity threshold or retrieval returns empty, the generation layer triggers an early refusal response without making an expensive LLM API call.

---

### 20. What happens if the LLM provider fails?
**Answer:** The system uses a provider abstraction layer (`BaseLLMProvider`) with automated fallback to a deterministic local grounded LLM (`MockLLMProvider`), exponential backoff retries, and 15s HTTP request timeouts.

---

### 21. Why sentence-transformers/all-MiniLM-L6-v2?
**Answer:** It offers an optimal balance of MTEB retrieval benchmark quality, 384-dimensional compactness, low memory footprint (~80MB), and fast CPU inference (<15ms).

---

### 22. Why FastAPI & PyMuPDF?
**Answer:** FastAPI provides high-performance asynchronous REST endpoints with Pydantic validation and automatic OpenAPI documentation. PyMuPDF (`fitz`) is written in C, extracting text 10x faster than pure-Python parsers.
