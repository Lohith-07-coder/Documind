import sys
import io
import fitz
from pathlib import Path
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path for test discovery
backend_dir = Path(__file__).resolve().parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app  # noqa: E402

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


def test_end_to_end_ingestion_and_semantic_search():
    """
    End-to-End Integration Test:
    1. Upload a multi-page PDF to POST /api/documents/upload.
    2. Assert extraction, chunking, embedding, and indexing response.
    3. Query POST /api/search.
    4. Assert top-k semantic search result matches relevant document chunk.
    """
    pages_input = [
        "DocuMind uses Retrieval-Augmented Generation (RAG) to ground AI responses in source document context.",
        "FAISS provides high performance vector indexing for high dimensional sentence embeddings.",
        "PyMuPDF extracts page text cleanly while preserving page number metadata."
    ]
    pdf_bytes = helper_create_pdf_bytes(pages_input)
    files = {"file": ("rag_architecture_guide.pdf", io.BytesIO(pdf_bytes), "application/pdf")}

    # 1. Upload & Index Document
    upload_res = client.post("/api/documents/upload", files=files)
    assert upload_res.status_code == 200, f"Upload failed: {upload_res.text}"

    data = upload_res.json()
    assert data["status"] == "indexed"
    assert data["page_count"] == 3
    assert data["chunks_created"] >= 1
    assert data["embeddings_created"] >= 1
    doc_id = data["document_id"]

    # 2. Execute Semantic Vector Search
    search_payload = {
        "query": "What vector index does DocuMind use for embeddings?",
        "top_k": 3
    }
    search_res = client.post("/api/search", json=search_payload)
    assert search_res.status_code == 200, f"Search failed: {search_res.text}"

    search_data = search_res.json()
    assert search_data["query"] == search_payload["query"]
    assert search_data["top_k"] == 3
    results = search_data["results"]
    assert len(results) > 0

    # Top result should be Page 2 chunk mentioning FAISS
    top_result = results[0]
    assert "FAISS" in top_result["text"] or "vector" in top_result["text"]
    assert top_result["document_name"] == "rag_architecture_guide.pdf"
    assert "score" in top_result
    assert isinstance(top_result["score"], float)
