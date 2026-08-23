import logging
from typing import List, Dict, Any, Optional
from sentence_transformers import CrossEncoder

from app.config import settings

logger = logging.getLogger(__name__)

_RERANKER_INSTANCE: Optional["CrossEncoderReranker"] = None


class CrossEncoderReranker:
    """
    Cross-Encoder Reranker using SentenceTransformers CrossEncoder architecture.
    Performs joint attention over (query, candidate_chunk) pairs to re-score
    and re-rank candidate pools retrieved from first-stage retrieval.
    """

    def __init__(self, model_name: str = settings.RERANKER_MODEL_NAME):
        self.model_name = model_name
        self.model: Optional[CrossEncoder] = None
        self._load_model()

    def _load_model(self):
        try:
            logger.info(f"Loading CrossEncoder model '{self.model_name}'...")
            self.model = CrossEncoder(self.model_name)
            logger.info(f"Loaded CrossEncoder model '{self.model_name}' successfully.")
        except Exception as e:
            logger.error(f"Failed to load CrossEncoder model '{self.model_name}': {e}", exc_info=True)
            self.model = None

    def rerank(
        self,
        query: str,
        candidates: List[Dict[str, Any]],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Re-ranks a candidate list of chunk objects for a query using cross-encoder batch inference.
        Deduplicates candidate pool using stable logical chunk identity keys.

        Args:
            query (str): Search query string.
            candidates (List[Dict[str, Any]]): First-stage candidate chunks (e.g. top 20).
            top_k (int): Number of top reranked items to return.

        Returns:
            List[Dict[str, Any]]: Re-ordered unique chunks with rerank_score, retrieval_score, and rank.
        """
        if not candidates or not query.strip():
            return []

        # Deduplicate candidate chunks by document_name and text content while preserving initial RRF rank order
        seen_keys = set()
        unique_candidates = []
        for c in candidates:
            doc_name = c.get("document_name", "doc")
            norm_text = " ".join(c.get("text", "").strip().lower().split())
            chunk_key = f"{doc_name}::{norm_text}"
            if chunk_key not in seen_keys:
                seen_keys.add(chunk_key)
                unique_candidates.append(c)

        if not unique_candidates:
            return []

        if self.model is None:
            logger.warning("CrossEncoder model unavailable. Returning original candidate ranking.")
            results = []
            for rank, c in enumerate(unique_candidates[:top_k], start=1):
                item = dict(c)
                item["retrieval_score"] = float(c.get("score", 0.0))
                item["rerank_score"] = float(c.get("score", 0.0))
                item["rank"] = rank
                results.append(item)
            return results

        # Build pair tuples for batch prediction
        pairs = [(query, c.get("text", "")) for c in unique_candidates]

        try:
            scores = self.model.predict(pairs)
            if not isinstance(scores, (list, tuple)):
                scores = scores.tolist()
            if isinstance(scores, float):
                scores = [scores]
        except Exception as e:
            logger.error(f"Error during CrossEncoder batch prediction: {e}", exc_info=True)
            scores = [float(c.get("score", 0.0)) for c in unique_candidates]

        # Combine candidates with scores
        scored_candidates = []
        for idx, chunk in enumerate(unique_candidates):
            r_score = float(scores[idx]) if idx < len(scores) else 0.0
            item = dict(chunk)
            item["retrieval_score"] = float(chunk.get("score", 0.0))
            item["rerank_score"] = round(r_score, 4)
            scored_candidates.append(item)

        # Sort candidate pool by descending rerank_score
        scored_candidates.sort(key=lambda item: item["rerank_score"], reverse=True)

        # Assign final 1-indexed rank and format output
        final_results = []
        for rank, item in enumerate(scored_candidates[:top_k], start=1):
            item["rank"] = rank
            item["score"] = item["rerank_score"]  # primary display score
            final_results.append(item)

        return final_results


def get_reranker(model_name: str = settings.RERANKER_MODEL_NAME) -> CrossEncoderReranker:
    """
    Factory returning global singleton instance of CrossEncoderReranker.
    """
    global _RERANKER_INSTANCE
    if _RERANKER_INSTANCE is None:
        _RERANKER_INSTANCE = CrossEncoderReranker(model_name=model_name)
    return _RERANKER_INSTANCE
