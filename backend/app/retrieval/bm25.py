import re
import logging
from typing import List, Dict, Any, Optional
from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

_BM25_RETRIEVER_INSTANCE: Optional["BM25Retriever"] = None


class BM25Retriever:
    """
    BM25 Sparse Lexical Keyword Retriever for DocuMind.
    Indexes chunk tokens using BM25Okapi and executes exact keyword search.
    """

    def __init__(self):
        self.bm25: Optional[BM25Okapi] = None
        self.chunks: List[Dict[str, Any]] = []
        self.tokenized_corpus: List[List[str]] = []

    @property
    def total_chunks(self) -> int:
        return len(self.chunks)

    @staticmethod
    def tokenize(text: str) -> List[str]:
        """
        Tokenizes text into lowercase alphanumeric terms.
        """
        if not text:
            return []
        return re.findall(r"\w+", text.lower())

    def build_index(self, chunks: List[Dict[str, Any]]) -> int:
        """
        Fits BM25 index over provided chunk objects. Handles clean re-indexing without duplicates.

        Args:
            chunks (List[Dict[str, Any]]): List of chunk metadata objects.

        Returns:
            int: Number of chunks indexed.
        """
        # Deduplicate incoming chunks by document_name and text
        seen_keys = set()
        unique_chunks = []
        for c in chunks:
            norm_text = " ".join(c.get("text", "").strip().lower().split())
            key = f"{c.get('document_name')}::{norm_text}"
            if key not in seen_keys:
                seen_keys.add(key)
                unique_chunks.append(c)

        self.chunks = unique_chunks
        if not self.chunks:
            self.bm25 = None
            self.tokenized_corpus = []
            return 0

        self.tokenized_corpus = [
            self.tokenize(c.get("text", "")) for c in self.chunks
        ]
        self.bm25 = BM25Okapi(self.tokenized_corpus)
        logger.info(f"Built BM25 index over {len(self.chunks)} unique text chunks.")
        return len(self.chunks)

    def search(
        self,
        query: str,
        top_k: int = 5,
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Executes BM25 keyword search for query string.

        Args:
            query (str): Natural language search query.
            top_k (int): Number of top results to return.
            document_id (Optional[str]): Optional document filter.

        Returns:
            List[Dict[str, Any]]: Ranked results with BM25 similarity score.
        """
        if not self.bm25 or not self.chunks or not query.strip():
            return []

        tokenized_query = self.tokenize(query)
        if not tokenized_query:
            return []

        scores = self.bm25.get_scores(tokenized_query)
        # Sort indices by score in descending order
        ranked_indices = sorted(
            range(len(scores)),
            key=lambda idx: scores[idx],
            reverse=True
        )

        results: List[Dict[str, Any]] = []
        seen_keys = set()
        max_score = float(max(scores)) if len(scores) > 0 else 0.0

        for idx in ranked_indices:
            score = float(scores[idx])
            # If max_score > 0, filter out non-positive scores
            if max_score > 0.0 and score <= 0.0:
                continue

            chunk = self.chunks[idx]
            if document_id and chunk.get("document_id") != document_id:
                continue

            norm_text = " ".join(chunk.get("text", "").strip().lower().split())
            key = f"{chunk.get('document_name')}::{norm_text}"
            if key in seen_keys:
                continue
            seen_keys.add(key)

            results.append({
                "score": round(score, 4),
                "chunk_id": chunk["chunk_id"],
                "document_id": chunk["document_id"],
                "document_name": chunk["document_name"],
                "page_numbers": chunk["page_numbers"],
                "text": chunk["text"]
            })

            if len(results) >= top_k:
                break

        return results


def get_bm25_retriever() -> BM25Retriever:
    """
    Returns global singleton instance of BM25Retriever.
    """
    global _BM25_RETRIEVER_INSTANCE
    if _BM25_RETRIEVER_INSTANCE is None:
        _BM25_RETRIEVER_INSTANCE = BM25Retriever()
    return _BM25_RETRIEVER_INSTANCE
