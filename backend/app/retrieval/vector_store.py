import os
import json
import logging
from typing import List, Dict, Any, Optional
import numpy as np
import faiss

logger = logging.getLogger(__name__)

_VECTOR_STORE_INSTANCE: Optional["FAISSVectorStore"] = None


class FAISSVectorStore:
    """
    FAISS-backed Vector Store for DocuMind semantic search.
    Stores normalized dense chunk embeddings with separate metadata persistence.
    """

    def __init__(self, dimension: int = 384):
        """
        Initialize FAISS IndexFlatIP (Inner Product for Cosine Similarity).

        Args:
            dimension (int): Embedding vector dimension (default: 384 for all-MiniLM-L6-v2).
        """
        self.dimension = dimension
        # IndexFlatIP calculates inner product. On L2-normalized vectors, this equals Cosine Similarity.
        self.index = faiss.IndexFlatIP(dimension)
        # Mapping from FAISS integer ID (0..N-1) to chunk metadata dict
        self.id_to_metadata: Dict[int, Dict[str, Any]] = {}
        # Mapping from document_id to list of FAISS integer IDs
        self.doc_to_faiss_ids: Dict[str, List[int]] = {}

    @property
    def total_chunks(self) -> int:
        """Returns total number of chunk vectors stored in the index."""
        return self.index.ntotal

    def add_chunks(self, chunks: List[Dict[str, Any]], embeddings: np.ndarray) -> int:
        """
        Adds text chunks and their vector embeddings to the FAISS index and metadata registry.
        Handles re-uploads of documents cleanly by purging previous vectors for existing document_name or document_id.

        Args:
            chunks (List[Dict[str, Any]]): List of chunk metadata objects.
            embeddings (np.ndarray): 2D float32 numpy array of shape (len(chunks), dimension).

        Returns:
            int: Number of vectors added.
        """
        if not chunks:
            return 0

        if len(chunks) != len(embeddings):
            raise ValueError(f"Chunk count ({len(chunks)}) does not match embedding count ({len(embeddings)}).")

        if embeddings.ndim != 2 or embeddings.shape[1] != self.dimension:
            raise ValueError(f"Embedding shape {embeddings.shape} incompatible with index dimension {self.dimension}.")

        # Ensure float32 contiguous array
        embeddings_f32 = np.ascontiguousarray(embeddings, dtype=np.float32)

        # Check for re-uploads of existing document_name or document_id and purge previous entries
        doc_names = {c.get("document_name") for c in chunks if c.get("document_name")}
        for doc_name in doc_names:
            self.remove_document_by_name(doc_name)

        doc_ids = {c.get("document_id") for c in chunks if c.get("document_id")}
        for doc_id in doc_ids:
            if doc_id in self.doc_to_faiss_ids:
                self.remove_document(doc_id)

        start_faiss_id = self.index.ntotal
        self.index.add(embeddings_f32)

        for offset, chunk in enumerate(chunks):
            faiss_id = start_faiss_id + offset
            doc_id = chunk["document_id"]

            self.id_to_metadata[faiss_id] = chunk
            if doc_id not in self.doc_to_faiss_ids:
                self.doc_to_faiss_ids[doc_id] = []
            self.doc_to_faiss_ids[doc_id].append(faiss_id)

        logger.info(f"Added {len(chunks)} chunks to FAISS vector index (Total vectors: {self.index.ntotal}).")
        return len(chunks)

    def remove_document_by_name(self, document_name: str) -> None:
        """
        Removes all vectors and metadata associated with a specific document_name (e.g. on re-upload).
        """
        if not document_name or self.index.ntotal == 0:
            return

        matching_doc_ids = set()
        for chunk in self.id_to_metadata.values():
            if chunk.get("document_name") == document_name:
                matching_doc_ids.add(chunk.get("document_id"))

        for doc_id in matching_doc_ids:
            if doc_id:
                logger.info(f"Purging existing vectors for document_name '{document_name}' (doc_id: '{doc_id}').")
                self.remove_document(doc_id)

    def remove_document(self, document_id: str) -> None:
        """
        Removes all vectors and metadata associated with a specific document_id by rebuilding index.
        """
        if document_id not in self.doc_to_faiss_ids:
            return

        old_faiss_ids = set(self.doc_to_faiss_ids.pop(document_id, []))
        if not old_faiss_ids:
            return

        # Rebuild index and metadata maps without old_faiss_ids
        remaining_ids = [fid for fid in range(self.index.ntotal) if fid not in old_faiss_ids]
        if not remaining_ids:
            self.index = faiss.IndexFlatIP(self.dimension)
            self.id_to_metadata.clear()
            self.doc_to_faiss_ids.clear()
            return

        # Re-extract remaining vectors
        remaining_vectors = np.zeros((len(remaining_ids), self.dimension), dtype=np.float32)
        for new_idx, old_fid in enumerate(remaining_ids):
            remaining_vectors[new_idx] = self.index.reconstruct(int(old_fid))

        # Reset index & rebuild metadata
        new_index = faiss.IndexFlatIP(self.dimension)
        new_index.add(remaining_vectors)
        self.index = new_index

        new_id_to_metadata = {}
        new_doc_to_faiss_ids = {}

        for new_idx, old_fid in enumerate(remaining_ids):
            chunk = self.id_to_metadata[old_fid]
            doc_id = chunk["document_id"]

            new_id_to_metadata[new_idx] = chunk
            if doc_id not in new_doc_to_faiss_ids:
                new_doc_to_faiss_ids[doc_id] = []
            new_doc_to_faiss_ids[doc_id].append(new_idx)

        self.id_to_metadata = new_id_to_metadata
        self.doc_to_faiss_ids = new_doc_to_faiss_ids

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int = 5,
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Executes k-Nearest Neighbor semantic similarity search over stored vectors.

        Args:
            query_vector (np.ndarray): 1D or 2D float32 numpy query vector.
            top_k (int): Number of top scoring chunk results to retrieve.
            document_id (Optional[str]): Optional document filter to isolate search scope.

        Returns:
            List[Dict[str, Any]]: Ranked search results with similarity score and metadata.
        """
        if self.index.ntotal == 0:
            return []

        if query_vector.ndim == 1:
            query_vector = np.expand_dims(query_vector, axis=0)

        query_matrix = np.ascontiguousarray(query_vector, dtype=np.float32)

        # Retrieve extra items if filtering by document_id
        fetch_k = min(top_k * 5 if document_id else top_k * 2, self.index.ntotal)

        distances, indices = self.index.search(query_matrix, fetch_k)

        results: List[Dict[str, Any]] = []
        seen_keys = set()

        for score, faiss_id in zip(distances[0], indices[0]):
            faiss_id = int(faiss_id)
            if faiss_id < 0 or faiss_id not in self.id_to_metadata:
                continue

            chunk_meta = self.id_to_metadata[faiss_id]

            if document_id and chunk_meta["document_id"] != document_id:
                continue

            # Deduplicate by logical chunk text key
            norm_text = " ".join(chunk_meta["text"].strip().lower().split())
            chunk_key = f"{chunk_meta['document_name']}::{norm_text}"
            if chunk_key in seen_keys:
                continue
            seen_keys.add(chunk_key)

            results.append({
                "score": round(float(score), 4),
                "chunk_id": chunk_meta["chunk_id"],
                "document_id": chunk_meta["document_id"],
                "document_name": chunk_meta["document_name"],
                "page_numbers": chunk_meta["page_numbers"],
                "text": chunk_meta["text"]
            })

            if len(results) >= top_k:
                break

        return results

    def save(self, directory: str) -> None:
        """
        Saves the FAISS index binary and metadata JSON file to disk.

        Args:
            directory (str): Target directory path (e.g. 'data/vector_store').
        """
        os.makedirs(directory, exist_ok=True)
        index_path = os.path.join(directory, "index.faiss")
        metadata_path = os.path.join(directory, "metadata.json")

        faiss.write_index(self.index, index_path)

        meta_payload = {
            "dimension": self.dimension,
            "total_chunks": self.index.ntotal,
            "id_to_metadata": {str(k): v for k, v in self.id_to_metadata.items()},
            "doc_to_faiss_ids": self.doc_to_faiss_ids
        }

        with open(metadata_path, "w", encoding="utf-8") as f:
            json.dump(meta_payload, f, indent=2)

        logger.info(f"Vector store saved successfully to '{directory}'.")

    def load(self, directory: str) -> bool:
        """
        Loads FAISS index binary and metadata JSON file from disk.

        Args:
            directory (str): Source directory path.

        Returns:
            bool: True if loaded successfully, False otherwise.
        """
        index_path = os.path.join(directory, "index.faiss")
        metadata_path = os.path.join(directory, "metadata.json")

        if not os.path.exists(index_path) or not os.path.exists(metadata_path):
            logger.warning(f"Vector store files not found in '{directory}'.")
            return False

        try:
            self.index = faiss.read_index(index_path)
            with open(metadata_path, "r", encoding="utf-8") as f:
                meta_payload = json.load(f)

            self.dimension = meta_payload.get("dimension", self.dimension)
            self.id_to_metadata = {int(k): v for k, v in meta_payload.get("id_to_metadata", {}).items()}
            self.doc_to_faiss_ids = meta_payload.get("doc_to_faiss_ids", {})

            logger.info(f"Vector store loaded successfully from '{directory}' ({self.index.ntotal} vectors).")
            return True
        except Exception as e:
            logger.error(f"Failed to load vector store from '{directory}': {e}")
            return False


def get_vector_store(directory: str = "data/vector_store", dimension: int = 384) -> FAISSVectorStore:
    """
    Returns global singleton instance of FAISSVectorStore, loading existing disk data if present.
    """
    global _VECTOR_STORE_INSTANCE
    if _VECTOR_STORE_INSTANCE is None:
        store = FAISSVectorStore(dimension=dimension)
        store.load(directory)
        _VECTOR_STORE_INSTANCE = store
    return _VECTOR_STORE_INSTANCE
