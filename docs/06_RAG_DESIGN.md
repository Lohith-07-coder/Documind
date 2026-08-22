# 06. RAG Design & Retrieval Architecture — DocuMind

## 1. Overview

This document details the theoretical and technical design for **DocuMind's planned Retrieval-Augmented Generation (RAG) architecture**. 

> [!IMPORTANT]
> **Status:** Proposed / Planned. All models, vector databases, and retrieval strategies described in this document represent planned architecture (Phases 3 to 10) and are NOT yet implemented in the codebase.

---

## 2. RAG Concept Explanations

### 2.1 Embeddings
* **What They Are:** An embedding model converts raw text strings into dense numerical vectors (arrays of floating-point numbers, e.g., 384 or 1536 dimensions) that capture semantic meaning.
* **Why They Are Needed:** Traditional computers match exact characters (`"cat"` vs `"feline"`). Embeddings map concepts into a continuous mathematical vector space where words, sentences, or paragraphs with similar meanings are positioned close to one another, regardless of exact phrasing.

### 2.2 Vector Search & Semantic Similarity
* **How It Works:** When a user asks a question, the query is converted into a query vector using the same embedding model. The vector database calculates mathematical similarity—such as Cosine Similarity or Inner Product—between the query vector and all stored document chunk vectors:

$$\text{Cosine Similarity}(\vec{A}, \vec{B}) = \frac{\vec{A} \cdot \vec{B}}{\|\vec{A}\| \|\vec{B}\|}$$

* **Significance:** This enables semantic retrieval. A query like *"How do I fix authentication errors?"* can retrieve a chunk titled *"Troubleshooting login token expiration"* even if the word `"fix"` or `"errors"` does not appear in the text.

### 2.3 FAISS (Facebook AI Similarity Search) [Proposed]
* **Why It May Be Used:** Calculating exact cosine distance across millions of vectors sequentially is computationally expensive ($O(N)$). FAISS provides high-performance C++ vector indexing structures (e.g., `IndexFlatIP`, `IndexIVFFlat`, `HNSW`) that use Approximate Nearest Neighbor (ANN) algorithms to execute similarity searches in milliseconds ($O(\log N)$).

### 2.4 BM25 Lexical Keyword Search
* **Why Keyword Search Complement Semantic Retrieval:** While vector embeddings excel at broad conceptual understanding, they often struggle with exact alphanumeric matching—such as searching for specific error codes (`ERR_404_AUTH`), proper names (`PyMuPDF`), technical parameters (`MAX_UPLOAD_SIZE_MB`), or SKU numbers. 
* **BM25 Algorithm:** BM25 (Best Matching 25) is a probabilistic term-frequency / inverse-document-frequency ($TF\text{-}IDF$) ranking function that scores chunks based on exact query term occurrences while penalizing overly frequent words.

### 2.5 Hybrid Retrieval (Vector + Lexical)
* **Why Hybrid Retrieval Is Necessary:** Pure vector search can miss explicit keyword matches, while pure BM25 search misses semantic synonyms. Hybrid retrieval executes vector search AND BM25 search in parallel, combining the strengths of both approaches to maximize overall retrieval recall.

```text
User Query
    │
    ├───> Dense Vector Search  ──> Top 20 Semantic Candidates
    │
    └───> Sparse BM25 Search   ──> Top 20 Lexical Candidates
            │
            ▼
Reciprocal Rank Fusion (RRF)   ──> Merged & Ranked Candidates
```

### 2.6 Reciprocal Rank Fusion (RRF)
* **How It Works:** RRF is an algorithm for combining multiple search result score distributions without needing score normalization. It calculates a unified score for each chunk $d$ based on its rank positions across the individual retrieval lists:

$$RRF\_Score(d \in D) = \sum_{m \in M} \frac{1}{k + r_m(d)}$$

Where $M$ is the set of retrievers (Vector and BM25), $r_m(d)$ is the rank position of document $d$ in retriever $m$, and $k$ is a smoothing constant (typically $k=60$).

### 2.7 Cross-Encoder Re-ranking
* **Bi-Encoders vs. Cross-Encoders:**
  * **Bi-Encoders (Vector Search):** Encode query and chunks separately into vectors. Highly efficient for fast indexing and search, but cannot capture fine-grained token-level interactions between query and document.
  * **Cross-Encoders (Rerankers):** Pass the query and candidate chunk *together* through a transformer model (`[CLS] Query [SEP] Chunk [SEP]`), allowing full cross-attention between all query tokens and chunk tokens.
* **Why Perform Reranking:** Running a Cross-Encoder over the entire database is too slow. Therefore, a fast initial hybrid search retrieves the top ~20 candidates, and a Cross-Encoder reranks those 20 candidates to select the absolute top 3–5 most relevant chunks for LLM prompt context.

### 2.8 Context & Prompt Construction
* **What Information Is Passed:** The system constructs a structured prompt payload combining system constraints, retrieved chunk contents, and the user's question:

```text
[SYSTEM INSTRUCTION]
You are DocuMind, an AI Knowledge Assistant. Answer the question using ONLY the provided context chunks. If the context does not contain enough information, state "I cannot answer based on the provided documents." Do not use outside knowledge.

[RETRIEVED CONTEXT CHUNKS]
--- Chunk 1 ---
Document: architecture_spec.pdf | Page: 2
Content: PyMuPDF parses PDF streams in memory without saving temporary files...

--- Chunk 2 ---
Document: architecture_spec.pdf | Page: 3
Content: FastAPI handles asynchronous routing via Uvicorn...

[USER QUESTION]
How does DocuMind handle PDF streams?

[ANSWER WITH CITATIONS]
```

### 2.9 Grounding & Hallucination Prevention
* **Grounding:** Constraining LLM generation strictly to the facts present in the retrieved context chunks.
* **Hallucination Types:**
  1. **Retrieval Failure:** The retrieval engine failed to surface the relevant chunk, forcing the LLM to guess or admit ignorance.
  2. **Generation Hallucination:** The correct chunk was retrieved, but the LLM introduced fabricated facts not supported by the context.
* **Mitigation:** Strict system prompts, low LLM sampling temperature ($T=0.0$), and Cross-Encoder reranking to ensure only highly relevant context reaches the prompt window.

### 2.10 Source Citations & Metadata Attribution
* **How It Works:** Every extracted chunk carries binding metadata (`document_id`, `document_name`, `page_number`, `chunk_id`). When the LLM generates an answer based on a specific chunk, the system appends page-level citation anchors (e.g., `[architecture_spec.pdf, Page 2]`), enabling users to verify answers directly against the source text.

---

## 3. RAG vs. Fine-Tuning Comparison

| Criteria | Retrieval-Augmented Generation (RAG) | LLM Fine-Tuning |
| :--- | :--- | :--- |
| **Primary Purpose** | Accessing specific, dynamic, or private document knowledge. | Adapting model tone, style, output formatting, or domain vocabulary. |
| **Data Knowledge Updates**| Instantaneous. Simply upload or re-index new PDF documents. | Requires expensive model re-training and dataset preparation. |
| **Source Citations** | Explicit. Direct line-of-sight to page numbers and source text chunks. | Impossible. Knowledge is baked into opaque model weight parameters. |
| **Hallucination Risk** | Low (when strictly constrained by retrieved context). | Moderate to High (models can hallucinate facts confidently). |
| **DocuMind Alignment** | **Primary Choice.** Meets requirement for factual document Q&A. | Out of scope for DocuMind. |

---

## 4. Proposed Technology Choices

> [!NOTE]
> The following component choices are proposed benchmarks and will be evaluated quantitatively during Phase 8 before final adoption.

| Component | Proposed Selection | Candidate Alternative | Selection Criteria |
| :--- | :--- | :--- | :--- |
| **Text Chunker** | LangChain / LlamaIndex Recursive Character Splitter | Custom Sliding Window Splitter | Preserves sentence and paragraph boundaries cleanly. |
| **Embedding Model** | `sentence-transformers/all-MiniLM-L6-v2` | OpenAI `text-embedding-3-small` | Fast, lightweight local execution (384 dimensions). |
| **Vector Index** | FAISS (`IndexFlatIP` / `IndexIVFFlat`) | Chroma DB / Qdrant | In-memory execution, low latency, zero external database setup. |
| **Lexical Search** | `rank_bm25` (Python) | Elasticsearch / Meilisearch | Lightweight, zero-dependency Python implementation. |
| **Reranker Model** | `cross-encoder/ms-marco-MiniLM-L-6-v2` | Cohere Rerank API | Outstanding accuracy boost for top-$k$ candidates. |
| **LLM Provider** | OpenAI `gpt-4o-mini` / Local Ollama (`llama3.2`) | Anthropic Claude 3.5 Haiku | High instruction-following adherence and low latency. |
