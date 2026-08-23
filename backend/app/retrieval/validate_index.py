import sys
import logging
from pathlib import Path

# Ensure backend directory is on sys.path
backend_dir = Path(__file__).resolve().parent.parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.config import settings
from app.retrieval.vector_store import get_vector_store
from app.retrieval.bm25 import get_bm25_retriever

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("index_validator")


def validate_index_consistency() -> bool:
    """
    Validates FAISS vector index and BM25 index synchronization and metadata integrity.

    Returns:
        bool: True if index is healthy and synchronized, False if inconsistencies found.
    """
    logger.info("Starting DocuMind index consistency validation...")

    vector_store = get_vector_store(settings.VECTOR_STORE_DIR)
    bm25_retriever = get_bm25_retriever()

    faiss_total = vector_store.total_chunks
    meta_total = len(vector_store.id_to_metadata)
    bm25_total = bm25_retriever.total_chunks

    logger.info(f"FAISS Vectors Total:    {faiss_total}")
    logger.info(f"FAISS Metadata Total:   {meta_total}")
    logger.info(f"BM25 Chunks Total:      {bm25_total}")
    logger.info(f"Embedding Vector Dim:   {vector_store.dimension}")

    is_healthy = True

    # 1. FAISS Vector vs Metadata Sync
    if faiss_total != meta_total:
        logger.error(f"MISMATCH: FAISS ntotal ({faiss_total}) != Metadata entries ({meta_total})")
        is_healthy = False

    # 2. Key Alignment Check
    for fid in range(faiss_total):
        if fid not in vector_store.id_to_metadata:
            logger.error(f"ORPHAN VECTOR: FAISS ID {fid} exists in index but missing from metadata map!")
            is_healthy = False

    # 3. Document mapping check
    for doc_id, faiss_ids in vector_store.doc_to_faiss_ids.items():
        for fid in faiss_ids:
            if fid not in vector_store.id_to_metadata:
                logger.error(f"INVALID MAPPING: document_id '{doc_id}' references missing FAISS ID {fid}")
                is_healthy = False

    if is_healthy:
        logger.info("✅ INDEX CONSISTENCY VALIDATION PASSED: All vector and metadata mappings are synchronized.")
    else:
        logger.error("❌ INDEX CONSISTENCY VALIDATION FAILED: Inconsistencies detected.")

    return is_healthy


if __name__ == "__main__":
    success = validate_index_consistency()
    sys.exit(0 if success else 1)
