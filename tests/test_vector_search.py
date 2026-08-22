import sys
import os
import tempfile
from pathlib import Path
import numpy as np
import pytest

# Ensure backend root is on sys.path for test discovery
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.retrieval.vector_store import FAISSVectorStore  # noqa: E402


def test_vector_store_add_and_search():
    """Test 1: Create FAISS store, add chunks/embeddings, and execute semantic search."""
    store = FAISSVectorStore(dimension=384)

    chunks = [
        {
            "chunk_id": "doc_1_chunk_0001",
            "document_id": "doc_1",
            "document_name": "ai_overview.pdf",
            "page_numbers": [1],
            "chunk_index": 1,
            "text": "Machine learning algorithms learn patterns from data."
        },
        {
            "chunk_id": "doc_1_chunk_0002",
            "document_id": "doc_1",
            "document_name": "ai_overview.pdf",
            "page_numbers": [2],
            "chunk_index": 2,
            "text": "Cooking recipes use ingredients like flour, sugar, and butter."
        }
    ]

    v1 = np.random.randn(384).astype(np.float32)
    v1 /= np.linalg.norm(v1)

    v2 = np.random.randn(384).astype(np.float32)
    v2 /= np.linalg.norm(v2)

    embeddings = np.vstack([v1, v2])

    count = store.add_chunks(chunks, embeddings)
    assert count == 2
    assert store.total_chunks == 2

    results = store.search(query_vector=v1, top_k=2)
    assert len(results) == 2
    top_res = results[0]
    assert top_res["chunk_id"] == "doc_1_chunk_0001"
    assert top_res["document_name"] == "ai_overview.pdf"
    assert pytest.approx(top_res["score"], abs=1e-3) == 1.0


def test_vector_store_persistence():
    """Test 2: Save vector store index and metadata to disk, then reload and verify search."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        store_save = FAISSVectorStore(dimension=384)
        chunks = [{
            "chunk_id": "persist_chunk_0001",
            "document_id": "doc_p",
            "document_name": "persistence_test.pdf",
            "page_numbers": [3],
            "chunk_index": 1,
            "text": "Vector store persistence preserves FAISS index and metadata across restarts."
        }]

        v = np.random.randn(384).astype(np.float32)
        v /= np.linalg.norm(v)

        store_save.add_chunks(chunks, np.expand_dims(v, axis=0))
        store_save.save(tmp_dir)

        assert os.path.exists(os.path.join(tmp_dir, "index.faiss"))
        assert os.path.exists(os.path.join(tmp_dir, "metadata.json"))

        store_load = FAISSVectorStore(dimension=384)
        loaded = store_load.load(tmp_dir)

        assert loaded is True
        assert store_load.total_chunks == 1

        results = store_load.search(query_vector=v, top_k=1)
        assert len(results) == 1
        assert results[0]["chunk_id"] == "persist_chunk_0001"
        assert results[0]["document_name"] == "persistence_test.pdf"


def test_vector_store_document_isolation():
    """Test 3: Verify document_id filtering isolates search scope."""
    store = FAISSVectorStore(dimension=384)

    chunk_a = {
        "chunk_id": "doc_A_chunk_0001",
        "document_id": "doc_A",
        "document_name": "doc_A.pdf",
        "page_numbers": [1],
        "chunk_index": 1,
        "text": "Content belonging to Document A."
    }

    chunk_b = {
        "chunk_id": "doc_B_chunk_0001",
        "document_id": "doc_B",
        "document_name": "doc_B.pdf",
        "page_numbers": [1],
        "chunk_index": 1,
        "text": "Content belonging to Document B."
    }

    v_a = np.random.randn(384).astype(np.float32)
    v_a /= np.linalg.norm(v_a)

    v_b = np.random.randn(384).astype(np.float32)
    v_b /= np.linalg.norm(v_b)

    store.add_chunks([chunk_a, chunk_b], np.vstack([v_a, v_b]))

    results = store.search(query_vector=v_a, top_k=2, document_id="doc_B")
    assert len(results) == 1
    assert results[0]["document_id"] == "doc_B"
