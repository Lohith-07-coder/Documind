import logging
from typing import List, Optional
import numpy as np

logger = logging.getLogger(__name__)

_EMBEDDER_INSTANCE: Optional["SentenceTransformerEmbedder"] = None


class SentenceTransformerEmbedder:
    """
    Sentence Transformers Embedding Wrapper for DocuMind.
    Encodes text chunks and search queries into dense vector representations.
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the embedding model.

        Args:
            model_name (str): SentenceTransformer model name.
        """
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading SentenceTransformer model '{model_name}'...")
            self.model_name = model_name
            self.model = SentenceTransformer(model_name)
            if hasattr(self.model, "get_embedding_dimension"):
                self._dimension = self.model.get_embedding_dimension()
            else:
                self._dimension = self.model.get_sentence_embedding_dimension()

            logger.info(f"Loaded '{model_name}' successfully (Dimension: {self._dimension}).")
        except Exception as e:
            logger.error(f"Failed to load embedding model '{model_name}': {e}")
            raise RuntimeError(f"Embedding model initialization failed: {e}")

    @property
    def dimension(self) -> int:
        """Returns the embedding vector dimension size (e.g. 384 for all-MiniLM-L6-v2)."""
        return self._dimension

    def embed_texts(
        self,
        texts: List[str],
        batch_size: int = 32,
        normalize: bool = True
    ) -> np.ndarray:
        """
        Encodes a list of text strings into a 2D float32 numpy array of embeddings.

        Args:
            texts (List[str]): Input text strings to embed.
            batch_size (int): Number of texts to encode per batch.
            normalize (bool): If True, L2-normalizes vectors so inner product equals cosine similarity.

        Returns:
            np.ndarray: 2D numpy array of shape (N, dimension) and dtype float32.
        """
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        try:
            embeddings = self.model.encode(
                texts,
                batch_size=batch_size,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=normalize
            )
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embeddings for batch of {len(texts)} texts: {e}")
            raise RuntimeError(f"Embedding generation failed: {e}")

    def embed_query(self, query: str, normalize: bool = True) -> np.ndarray:
        """
        Encodes a single query string into a 1D float32 numpy array vector.

        Args:
            query (str): Search query string.
            normalize (bool): If True, L2-normalizes the vector.

        Returns:
            np.ndarray: 1D numpy array of shape (dimension,) and dtype float32.
        """
        if not query or not query.strip():
            raise ValueError("Search query string cannot be empty.")

        embeddings = self.embed_texts([query.strip()], batch_size=1, normalize=normalize)
        return embeddings[0]


def get_embedder(model_name: str = "all-MiniLM-L6-v2") -> SentenceTransformerEmbedder:
    """
    Returns a global singleton instance of SentenceTransformerEmbedder to avoid repeated model loading.
    """
    global _EMBEDDER_INSTANCE
    if _EMBEDDER_INSTANCE is None or _EMBEDDER_INSTANCE.model_name != model_name:
        _EMBEDDER_INSTANCE = SentenceTransformerEmbedder(model_name=model_name)
    return _EMBEDDER_INSTANCE
