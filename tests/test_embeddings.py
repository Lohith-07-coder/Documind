import sys
from pathlib import Path
import pytest
import numpy as np

# Ensure backend root is on sys.path for test discovery
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.embeddings.embedder import SentenceTransformerEmbedder, get_embedder  # noqa: E402


def test_embedder_initialization_and_dimension():
    """Test 1: Embedder loads model and reports dimension 384 for all-MiniLM-L6-v2."""
    embedder = get_embedder("all-MiniLM-L6-v2")
    assert embedder.dimension == 384


def test_embed_texts_single_and_batch():
    """Test 2: Single and batch encoding returns 2D float32 array with correct shape."""
    embedder = get_embedder("all-MiniLM-L6-v2")
    texts = [
        "Retrieval-Augmented Generation improves LLM accuracy.",
        "FAISS vector indices allow fast k-nearest neighbor lookups."
    ]

    embeddings = embedder.embed_texts(texts, batch_size=2, normalize=True)

    assert isinstance(embeddings, np.ndarray)
    assert embeddings.dtype == np.float32
    assert embeddings.shape == (2, 384)


def test_embedding_normalization():
    """Test 3: L2-normalized embeddings have norm equal to 1.0 (within float tolerance)."""
    embedder = get_embedder("all-MiniLM-L6-v2")
    text = "Testing L2 normalization of sentence embeddings."

    embeddings = embedder.embed_texts([text], normalize=True)
    norm = np.linalg.norm(embeddings[0])

    assert pytest.approx(norm, abs=1e-4) == 1.0


def test_embed_query():
    """Test 4: embed_query returns 1D vector of dimension 384."""
    embedder = get_embedder("all-MiniLM-L6-v2")
    query_vec = embedder.embed_query("What is supervised learning?", normalize=True)

    assert isinstance(query_vec, np.ndarray)
    assert query_vec.shape == (384,)
    assert pytest.approx(np.linalg.norm(query_vec), abs=1e-4) == 1.0


def test_embed_empty_texts():
    """Test 5: Empty input array returns empty 2D array."""
    embedder = get_embedder("all-MiniLM-L6-v2")
    embeddings = embedder.embed_texts([])
    assert embeddings.shape == (0, 384)
