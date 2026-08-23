import sys
import io
import fitz
from pathlib import Path
from fastapi.testclient import TestClient

# Ensure backend directory is on sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app  # noqa: E402
from app.retrieval.bm25 import BM25Retriever  # noqa: E402
from app.retrieval.hybrid import reciprocal_rank_fusion, HybridRetriever  # noqa: E402

client = TestClient(app)


def helper_create_pdf_bytes(pages_text: list) -> bytes:
    """Helper to generate PDF byte streams in memory using PyMuPDF."""
    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        if text:
            rect = fitz.Rect(50, 50, 550, 750)
            page.insert_textbox(rect, text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_bm25_tokenization_and_search():
    """Test BM25 indexing and exact keyword search functionality."""
    bm25 = BM25Retriever()
    sample_chunks = [
        {
            "chunk_id": "c1",
            "document_id": "docA",
            "document_name": "ai.pdf",
            "page_numbers": [1],
            "text": "Deep Learning models like ResNet-50 use convolutional layers for image classification."
        },
        {
            "chunk_id": "c2",
            "document_id": "docA",
            "document_name": "ai.pdf",
            "page_numbers": [2],
            "text": "Reciprocal Rank Fusion RRF merges vector and BM25 search rankings cleanly."
        }
    ]

    indexed_count = bm25.build_index(sample_chunks)
    assert indexed_count == 2
    assert bm25.total_chunks == 2

    # Query matching exact term 'ResNet-50'
    results = bm25.search("What is ResNet-50?", top_k=2)
    assert len(results) >= 1
    assert results[0]["chunk_id"] == "c1"
    assert "ResNet-50" in results[0]["text"]
    assert results[0]["score"] >= 0.0


def test_reciprocal_rank_fusion_rrf_scoring():
    """Test Reciprocal Rank Fusion formula and candidate ordering with rank merging."""
    vector_results = [
        {"chunk_id": "chunk_A", "document_name": "docA.pdf", "score": 0.95, "text": "Unique text block A"},
        {"chunk_id": "chunk_B", "document_name": "docA.pdf", "score": 0.85, "text": "Unique text block B"},
        {"chunk_id": "chunk_C", "document_name": "docA.pdf", "score": 0.75, "text": "Unique text block C"}
    ]

    bm25_results = [
        {"chunk_id": "chunk_B", "document_name": "docA.pdf", "score": 4.50, "text": "Unique text block B"},
        {"chunk_id": "chunk_A", "document_name": "docA.pdf", "score": 2.10, "text": "Unique text block A"},
        {"chunk_id": "chunk_D", "document_name": "docA.pdf", "score": 1.20, "text": "Unique text block D"}
    ]

    rrf_results = reciprocal_rank_fusion(vector_results, bm25_results, rrf_k=60)
    assert len(rrf_results) == 4  # A, B, C, D strictly unique

    # Check merged candidate attributes
    item_b = next(r for r in rrf_results if r["text"] == "Unique text block B")
    assert item_b["vector_rank"] == 2
    assert item_b["bm25_rank"] == 1
    assert "score" in item_b


def test_hybrid_retriever_methods():
    """Test HybridRetriever supports 'vector', 'bm25', and 'hybrid' modes."""
    retriever = HybridRetriever()

    res_vec = retriever.search("test query", top_k=3, retrieval_method="vector")
    res_bm25 = retriever.search("test query", top_k=3, retrieval_method="bm25")
    res_hyb = retriever.search("test query", top_k=3, retrieval_method="hybrid")

    assert isinstance(res_vec, list)
    assert isinstance(res_bm25, list)
    assert isinstance(res_hyb, list)


def test_retrieval_deduplication_multi_query():
    """
    Test multi-query retrieval uniqueness across 7 required test queries.
    Asserts no duplicate logical text chunks are returned in top-k.
    """
    doc_text = [
        "Capston Project Report Page 1. Document title: SentriMail.",
        "Page 2: Team members: Yash Kumar, r N, and collaborators.",
        "Page 3: System architecture uses PyMuPDF, SentenceTransformers, FAISS, and BM25 RRF.",
        "Page 4: Machine learning models: Speech recognition uses OpenAI Whisper, sentiment analysis uses DistilBERT, emotion detection uses DistilRoBERTa, response generation uses FLAN-T5.",
        "Page 5: Functional requirements detail document upload, PDF text extraction, vector indexing, and grounded LLM QA."
    ]
    pdf_bytes = helper_create_pdf_bytes(doc_text)
    upload_res = client.post("/api/documents/upload", files={"file": ("dedup_test.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    assert upload_res.status_code == 200
    doc_id = upload_res.json()["document_id"]

    test_queries = [
        "name of the project",
        "who are the team members",
        "what model is used for sentiment analysis",
        "what model is used for emotion detection",
        "what model is used for response generation",
        "what is the system architecture",
        "what are the functional requirements"
    ]

    for q in test_queries:
        res = client.post("/api/search", json={"query": q, "top_k": 5, "document_id": doc_id, "retrieval_method": "hybrid_reranked"})
        assert res.status_code == 200
        results = res.json().get("results", [])

        # Verify all returned search items have distinct text
        texts = [r["text"].strip().lower() for r in results]
        assert len(texts) == len(set(texts)), f"Duplicate chunks detected for query: '{q}'"
