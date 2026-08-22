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
from app.config import settings  # noqa: E402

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


def test_upload_valid_pdf():
    """Test 1: Upload a valid PDF file and verify structured output."""
    pdf_bytes = helper_create_pdf_bytes(["Introduction to Machine Learning with DocuMind."])
    files = {"file": ("machine_learning.pdf", io.BytesIO(pdf_bytes), "application/pdf")}

    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"

    data = response.json()
    assert "document_id" in data
    assert data["document_name"] == "machine_learning.pdf"
    assert data["page_count"] == 1
    assert data["extracted_pages"] == 1
    assert data["status"] in ["processed", "indexed"]
    assert len(data["pages"]) == 1
    assert data["pages"][0]["page_number"] == 1
    assert "Machine Learning" in data["pages"][0]["text"]


def test_upload_non_pdf():
    """Test 2: Upload a non-PDF file (.jpg) and verify rejection."""
    fake_image_bytes = b"\xFF\xD8\xFF\xE0\x00\x10JFIF\x00\x01"
    files = {"file": ("sample_photo.jpg", io.BytesIO(fake_image_bytes), "image/jpeg")}

    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    data = response.json()
    assert "Unsupported file type" in data["detail"] or "Invalid file content type" in data["detail"]


def test_upload_oversized_file(monkeypatch):
    """Test 3: Exceed configured MAX_UPLOAD_SIZE_MB and verify 413 status."""
    # Temporarily set max upload size to 1 KB for test efficiency
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 1)  # 1 MB
    oversized_bytes = b"0" * (1 * 1024 * 1024 + 100)  # > 1MB

    files = {"file": ("large_file.pdf", io.BytesIO(oversized_bytes), "application/pdf")}
    response = client.post("/api/documents/upload", files=files)

    assert response.status_code == 413
    data = response.json()
    assert "File size exceeds" in data["detail"]


def test_upload_corrupted_pdf():
    """Test 4: Upload corrupted binary bytes as PDF and verify 400 status."""
    corrupted_bytes = b"%PDF-1.4 malformed header and junk data $$$$$"
    files = {"file": ("corrupted.pdf", io.BytesIO(corrupted_bytes), "application/pdf")}

    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 400
    data = response.json()
    assert "Failed to parse PDF" in data["detail"] or "corrupted" in data["detail"]


def test_upload_scanned_or_empty_pdf():
    """Test 5: Upload PDF page with no extractable text (simulating scanned/image PDF)."""
    empty_pdf_bytes = helper_create_pdf_bytes([""])  # 1 blank page
    files = {"file": ("scanned_doc.pdf", io.BytesIO(empty_pdf_bytes), "application/pdf")}

    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "no_text_found"
    assert "No extractable text found" in data["message"]
    assert data["page_count"] == 1
    assert len(data["pages"]) == 1
    assert data["pages"][0]["page_number"] == 1


def test_upload_multipage_pdf():
    """Test 6: Upload a multi-page PDF and verify page sequence preservation."""
    pages_input = [
        "Page 1: Overview of Phase 2 ingestion.",
        "Page 2: Deep Dive into PyMuPDF text extraction.",
        "Page 3: FastAPI async route validation and status codes."
    ]
    pdf_bytes = helper_create_pdf_bytes(pages_input)
    files = {"file": ("architecture_spec.pdf", io.BytesIO(pdf_bytes), "application/pdf")}

    response = client.post("/api/documents/upload", files=files)
    assert response.status_code == 200

    data = response.json()
    assert data["page_count"] == 3
    assert data["extracted_pages"] == 3
    assert len(data["pages"]) == 3

    for idx, expected_text in enumerate(pages_input):
        page_item = data["pages"][idx]
        assert page_item["page_number"] == idx + 1
        assert "Page " in page_item["text"]
