import logging
from typing import List, Dict, Any, Optional
from app.config import settings
from app.embeddings.embedder import get_embedder
from app.retrieval.vector_store import get_vector_store
from app.retrieval.bm25 import get_bm25_retriever
from app.retrieval.reranker import get_reranker

logger = logging.getLogger(__name__)

_HYBRID_RETRIEVER_INSTANCE: Optional["HybridRetriever"] = None


def get_chunk_identity_key(chunk: Dict[str, Any]) -> str:
    """
    Computes a stable logical identity key for a chunk based on document name and text content.
    Prevents duplicate indexing records from appearing multiple times in retrieval rankings.
    """
    doc_name = chunk.get("document_name", "doc")
    chunk_text = chunk.get("text", "").strip()
    norm_text = " ".join(chunk_text.lower().split())
    return f"{doc_name}::{norm_text}"


def reciprocal_rank_fusion(
    vector_results: List[Dict[str, Any]],
    bm25_results: List[Dict[str, Any]],
    rrf_k: int = settings.RRF_K
) -> List[Dict[str, Any]]:
    """
    Executes Reciprocal Rank Fusion (RRF) to merge dense vector search rankings
    and sparse BM25 lexical search rankings into a single unified candidate ranking of unique logical chunks.

    RRF Formula:
        RRF_Score(d) = sum( 1.0 / (rrf_k + rank_m(d)) )

    Args:
        vector_results (List[Dict[str, Any]]): Top ranked chunks from FAISS vector store.
        bm25_results (List[Dict[str, Any]]): Top ranked chunks from BM25 retriever.
        rrf_k (int): RRF smoothing constant (default: 60).

    Returns:
        List[Dict[str, Any]]: Unified unique candidate list ordered by descending RRF score.
    """
    rrf_scores: Dict[str, float] = {}
    chunk_map: Dict[str, Dict[str, Any]] = {}
    vector_ranks: Dict[str, int] = {}
    bm25_ranks: Dict[str, int] = {}

    # 1. Process Vector Search rankings
    for rank, chunk in enumerate(vector_results, start=1):
        key = get_chunk_identity_key(chunk)
        if key not in chunk_map:
            chunk_map[key] = chunk
            vector_ranks[key] = rank
            rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (rrf_k + rank))

    # 2. Process BM25 Search rankings
    for rank, chunk in enumerate(bm25_results, start=1):
        key = get_chunk_identity_key(chunk)
        if key not in chunk_map:
            chunk_map[key] = chunk
        if key not in bm25_ranks:
            bm25_ranks[key] = rank
            rrf_scores[key] = rrf_scores.get(key, 0.0) + (1.0 / (rrf_k + rank))

    # 3. Sort chunk keys by descending RRF score
    sorted_keys = sorted(rrf_scores.keys(), key=lambda k: rrf_scores[k], reverse=True)

    hybrid_results: List[Dict[str, Any]] = []
    for key in sorted_keys:
        chunk_obj = dict(chunk_map[key])
        chunk_obj["score"] = round(float(rrf_scores[key]), 4)
        chunk_obj["vector_rank"] = vector_ranks.get(key)
        chunk_obj["bm25_rank"] = bm25_ranks.get(key)
        hybrid_results.append(chunk_obj)

    return hybrid_results


class HybridRetriever:
    """
    Unified Hybrid Retriever interface supporting vector, bm25, hybrid (RRF),
    and cross-encoder reranked (hybrid_reranked) retrieval pipelines.
    """

    def search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None,
        retrieval_method: str = "hybrid_reranked"
    ) -> List[Dict[str, Any]]:
        """
        Executes query retrieval across configured retrieval method.

        Args:
            query (str): Natural language query string.
            top_k (int): Target number of top chunks to return.
            document_id (Optional[str]): Optional document filter.
            retrieval_method (str): "vector", "bm25", "hybrid", "hybrid_reranked", etc.

        Returns:
            List[Dict[str, Any]]: Ranked results with scores and metadata.
        """
        method = (retrieval_method or "hybrid_reranked").lower()
        is_reranked = method.endswith("_reranked")

        if is_reranked:
            base_method = method.replace("_reranked", "")
            if not base_method:
                base_method = "hybrid"
        else:
            base_method = method

        embedder = get_embedder(settings.EMBEDDING_MODEL_NAME)
        vector_store = get_vector_store(settings.VECTOR_STORE_DIR, dimension=embedder.dimension)
        bm25_retriever = get_bm25_retriever()

        # If reranking requested, retrieve candidate pool of RETRIEVAL_CANDIDATES (top 20)
        candidate_k = max(top_k, settings.RETRIEVAL_CANDIDATES) if is_reranked else top_k

        # 1. Base Retrieval
        if base_method == "vector":
            if vector_store.total_chunks == 0:
                candidates = []
            else:
                query_vector = embedder.embed_query(query, normalize=True)
                candidates = vector_store.search(query_vector, top_k=candidate_k, document_id=document_id)

        elif base_method == "bm25":
            candidates = bm25_retriever.search(query, top_k=candidate_k, document_id=document_id)

        else:  # hybrid
            fetch_k = candidate_k * 3
            vector_results = []
            if vector_store.total_chunks > 0:
                query_vector = embedder.embed_query(query, normalize=True)
                vector_results = vector_store.search(query_vector, top_k=fetch_k, document_id=document_id)

            bm25_results = bm25_retriever.search(query, top_k=fetch_k, document_id=document_id)

            if not vector_results and not bm25_results:
                candidates = []
            elif not bm25_results:
                candidates = vector_results[:candidate_k]
            elif not vector_results:
                candidates = bm25_results[:candidate_k]
            else:
                candidates = reciprocal_rank_fusion(vector_results, bm25_results, rrf_k=settings.RRF_K)[:candidate_k]

        if not candidates:
            return []

        # 2. Cross-Encoder Reranking Stage
        if is_reranked:
            reranker = get_reranker()
            return reranker.rerank(query=query, candidates=candidates, top_k=top_k)

        # 3. Base retrieval return
        return candidates[:top_k]


def get_hybrid_retriever() -> HybridRetriever:
    """
    Returns global singleton instance of HybridRetriever.
    """
    global _HYBRID_RETRIEVER_INSTANCE
    if _HYBRID_RETRIEVER_INSTANCE is None:
        _HYBRID_RETRIEVER_INSTANCE = HybridRetriever()
    return _HYBRID_RETRIEVER_INSTANCE
