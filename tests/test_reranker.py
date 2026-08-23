import sys
import io
import fitz
from pathlib import Path
from fastapi.testclient import TestClient

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app  # noqa: E402
from app.retrieval.reranker import get_reranker, CrossEncoderReranker  # noqa: E402

client = TestClient(app)


def helper_create_pdf_bytes(pages_text: list) -> bytes:
    """Helper to generate PDF byte streams in memory using PyMuPDF."""
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        if text:
            page.insert_text((50, 50), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_reranker_model_loading():
    """Test CrossEncoderReranker model initialization."""
    reranker = get_reranker()
    assert reranker is not None
    assert isinstance(reranker, CrossEncoderReranker)


def test_reranker_candidate_scoring_and_ranking():
    """Test rerank() re-scores candidates and assigns rank metadata."""
    reranker = get_reranker()

    query = "What is the fee amount for tuition?"
    candidates = [
        {
            "chunk_id": "c1",
            "document_id": "doc1",
            "document_name": "fee_structure.pdf",
            "page_numbers": [1],
            "text": "The registration process requires submitting student details online.",
            "score": 0.85
        },
        {
            "chunk_id": "c2",
            "document_id": "doc1",
            "document_name": "fee_structure.pdf",
            "page_numbers": [2],
            "text": "The total tuition fee amount payable per semester is ₹25,000.",
            "score": 0.70
        }
    ]

    reranked = reranker.rerank(query, candidates, top_k=2)
    assert len(reranked) == 2

    # Chunk c2 (mentioning fee amount ₹25,000) should be reranked to rank 1
    top_chunk = reranked[0]
    assert top_chunk["chunk_id"] == "c2"
    assert top_chunk["rank"] == 1
    assert "rerank_score" in top_chunk
    assert "retrieval_score" in top_chunk
    assert top_chunk["retrieval_score"] == 0.70


def test_reranker_metadata_preservation():
    """Test reranker preserves all document, page, and chunk metadata fields."""
    reranker = get_reranker()
    query = "What is PyMuPDF?"
    candidates = [
        {
            "chunk_id": "docA_chunk_0005",
            "document_id": "docA",
            "document_name": "architecture.pdf",
            "page_numbers": [4, 5],
            "text": "PyMuPDF parses PDF streams in memory cleanly.",
            "score": 0.91
        }
    ]

    results = reranker.rerank(query, candidates, top_k=1)
    assert len(results) == 1
    item = results[0]

    assert item["chunk_id"] == "docA_chunk_0005"
    assert item["document_id"] == "docA"
    assert item["document_name"] == "architecture.pdf"
    assert item["page_numbers"] == [4, 5]
    assert item["text"] == candidates[0]["text"]


def test_reranker_empty_candidates():
    """Test reranker handles empty candidate list or blank query gracefully."""
    reranker = get_reranker()
    res1 = reranker.rerank("valid query", [], top_k=5)
    assert res1 == []

    res2 = reranker.rerank("   ", [{"chunk_id": "c1", "text": "sample"}], top_k=5)
    assert res2 == []


def test_reranker_duplicate_chunk_deduplication():
    """Test reranker deduplicates duplicate chunk IDs in candidate pool."""
    reranker = get_reranker()
    candidates = [
        {"chunk_id": "dup_c1", "text": "Sample chunk content 1", "score": 0.5},
        {"chunk_id": "dup_c1", "text": "Sample chunk content 1", "score": 0.6},
        {"chunk_id": "c2", "text": "Sample chunk content 2", "score": 0.7}
    ]

    results = reranker.rerank("Sample query", candidates, top_k=5)
    chunk_ids = [r["chunk_id"] for r in results]
    assert len(chunk_ids) == 2
    assert chunk_ids.count("dup_c1") == 1


def test_hybrid_reranked_search_api():
    """Test POST /api/search with retrieval_method='hybrid_reranked'."""
    pdf_bytes = helper_create_pdf_bytes(["Tuition fee details: Annual tuition fee amount is $15,000."])
    upload_res = client.post("/api/documents/upload", files={"file": ("fees.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    assert upload_res.status_code == 200

    search_payload = {
        "query": "What is the tuition fee amount?",
        "top_k": 3,
        "retrieval_method": "hybrid_reranked"
    }

    res = client.post("/api/search", json=search_payload)
    assert res.status_code == 200
    data = res.json()

    assert data["retrieval_method"] == "hybrid_reranked"
    assert len(data["results"]) >= 1

    top_item = data["results"][0]
    assert top_item["rerank_score"] is not None
    assert top_item["rank"] == 1


def test_hybrid_reranked_rag_query_api():
    """Test POST /api/query with retrieval_method='hybrid_reranked'."""
    query_payload = {
        "query": "What is the tuition fee amount?",
        "top_k": 3,
        "retrieval_method": "hybrid_reranked"
    }

    res = client.post("/api/query", json=query_payload)
    assert res.status_code == 200
    data = res.json()

    assert data["retrieval"]["method"] == "hybrid_reranked"
    assert "answer" in data
    assert len(data["sources"]) >= 1
