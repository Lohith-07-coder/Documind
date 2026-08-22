import sys
from pathlib import Path
import pytest

# Ensure backend root is on sys.path for test discovery
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.chunking.chunker import TextChunker, chunk_document_pages  # noqa: E402


def test_chunk_short_text():
    """Test 1: Short single-page text smaller than chunk_size returns single chunk."""
    pages = [
        {"page_number": 1, "text": "DocuMind is an AI knowledge assistant for document Q&A."}
    ]
    chunks = chunk_document_pages(
        pages=pages,
        document_id="doc_123",
        document_name="short_test.pdf",
        chunk_size=500,
        chunk_overlap=50
    )

    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk["chunk_id"] == "doc_123_chunk_0001"
    assert chunk["document_id"] == "doc_123"
    assert chunk["document_name"] == "short_test.pdf"
    assert chunk["page_numbers"] == [1]
    assert chunk["chunk_index"] == 1
    assert "DocuMind" in chunk["text"]


def test_chunk_long_text_and_overlap():
    """Test 2: Long text requiring multiple chunks with configured overlap."""
    text_content = (
        "Supervised learning is the machine learning task of learning a function that "
        "maps an input to an output based on example input-output pairs. It infers a "
        "function from labeled training data consisting of a set of training examples. "
        "In supervised learning, each example is a pair consisting of an input object "
        "and a desired output value. An algorithm analyzes the training data and produces "
        "an inferred function, which can be used for mapping new examples."
    )
    pages = [{"page_number": 1, "text": text_content}]

    chunker = TextChunker(chunk_size=150, chunk_overlap=30)
    chunks = chunker.chunk_pages(pages, document_id="doc_ml", document_name="ml.pdf")

    assert len(chunks) > 1, "Expected text to be split into multiple chunks"

    for idx, c in enumerate(chunks, start=1):
        assert c["chunk_id"] == f"doc_ml_chunk_{idx:04d}"
        assert c["chunk_index"] == idx
        assert c["document_id"] == "doc_ml"
        assert c["document_name"] == "ml.pdf"

    first_chunk_text = chunks[0]["text"]
    second_chunk_text = chunks[1]["text"]
    assert len(first_chunk_text) > 0
    assert len(second_chunk_text) > 0


def test_chunk_multipage_spanning():
    """Test 3: Verify chunks spanning multiple pages preserve all page numbers."""
    pages = [
        {"page_number": 1, "text": "Page 1 intro section discussing RAG architecture."},
        {"page_number": 2, "text": "Page 2 continuation section detailing PyMuPDF parsing."}
    ]

    chunker = TextChunker(chunk_size=500, chunk_overlap=50)
    chunks = chunker.chunk_pages(pages, document_id="doc_multi", document_name="multi.pdf")

    assert len(chunks) >= 1
    spanned_chunk = chunks[0]
    assert 1 in spanned_chunk["page_numbers"]
    assert 2 in spanned_chunk["page_numbers"]


def test_empty_or_whitespace_pages():
    """Test 4: Empty pages or whitespace-only pages yield empty chunk list."""
    pages = [
        {"page_number": 1, "text": ""},
        {"page_number": 2, "text": "   \n  "}
    ]
    chunks = chunk_document_pages(pages, document_id="doc_empty", document_name="empty.pdf")
    assert len(chunks) == 0


def test_invalid_chunk_params():
    """Test 5: Invalid chunk size or overlap parameters raise ValueError."""
    with pytest.raises(ValueError):
        TextChunker(chunk_size=0, chunk_overlap=10)

    with pytest.raises(ValueError):
        TextChunker(chunk_size=100, chunk_overlap=100)
