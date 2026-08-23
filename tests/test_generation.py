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
from app.generation.context_builder import build_context_prompt  # noqa: E402
from app.generation.llm import get_llm_provider, MockLLMProvider  # noqa: E402
from app.generation.prompts import SYSTEM_GROUNDING_PROMPT, format_user_prompt  # noqa: E402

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


def test_context_builder_formatting():
    """Test context builder formats candidate chunks with metadata and source IDs."""
    chunks = [
        {
            "chunk_id": "c1",
            "document_id": "doc1",
            "document_name": "capstonproject.pdf",
            "page_numbers": [3],
            "text": "Project titled 'SentriMail: Intelligent Complaint Management System'.",
            "score": 0.92
        }
    ]
    context_str, sources = build_context_prompt(chunks, query="project title", max_chunks=5)
    assert "[Source 1]" in context_str
    assert "Document: capstonproject.pdf" in context_str
    assert "Page: 3" in context_str
    assert len(sources) == 1
    assert sources[0]["document_name"] == "capstonproject.pdf"


def test_mock_llm_provider_generation():
    """Test MockLLMProvider generates grounded answer with source citation."""
    llm = MockLLMProvider()
    context = "[Source 1]\nDocument: report.pdf\nPage: 1\nChunk ID: c1\n\nContent:\nThe annual tuition fee amount is ₹25,000."
    prompt = format_user_prompt(context, "What is the fee amount?")
    answer = llm.generate_answer(prompt, SYSTEM_GROUNDING_PROMPT)
    assert "₹25,000" in answer
    assert "[Source 1]" in answer


# =====================================================================
# REQUIRED 8 TEST CASES FOR GROUNDED RAG ANSWER GENERATION
# =====================================================================

def test_1_project_name_extraction_regression():
    """
    TEST 1: Regression Test for 'name of the project'.
    MUST NOT produce 'r N, Yash Kumar, hereby declare...'.
    MUST produce direct answer containing 'SentriMail: Intelligent Complaint Management System Using AI and Predictive Analytics'.
    """
    pdf_text = [
        "Capston Project Report Page 1.",
        "Page 2: Abstract.",
        "DECLARATION: I, r N, Yash Kumar, hereby declare that the project work titled 'SentriMail: Intelligent Complaint Management System Using AI and Predictive Analytics' is an original work carried out by us."
    ]
    pdf_bytes = helper_create_pdf_bytes(pdf_text)
    upload_res = client.post("/api/documents/upload", files={"file": ("capstonproject.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    assert upload_res.status_code == 200
    doc_id = upload_res.json()["document_id"]

    query_payload = {
        "query": "name of the project",
        "top_k": 5,
        "document_id": doc_id,
        "retrieval_method": "hybrid_reranked"
    }

    res = client.post("/api/query", json=query_payload)
    assert res.status_code == 200
    data = res.json()

    answer = data["answer"]
    assert "SentriMail" in answer
    assert "Intelligent Complaint Management System Using AI and Predictive Analytics" in answer
    assert "r N, Yash Kumar, hereby declare" not in answer
    assert len(data["sources"]) >= 1
    assert data["sources"][0]["document_name"] == "capstonproject.pdf"


def test_2_team_members_extraction():
    """TEST 2: Query 'Who are the team members?' identifies names from document."""
    pdf_text = [
        "DECLARATION: Submitted by team members: r N, Yash Kumar, and collaborators."
    ]
    pdf_bytes = helper_create_pdf_bytes(pdf_text)
    upload_res = client.post("/api/documents/upload", files={"file": ("team_doc.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    doc_id = upload_res.json()["document_id"]

    query_payload = {
        "query": "Who are the team members?",
        "top_k": 5,
        "document_id": doc_id,
        "retrieval_method": "hybrid_reranked"
    }

    res = client.post("/api/query", json=query_payload)
    assert res.status_code == 200
    data = res.json()
    answer = data["answer"]
    assert "Yash Kumar" in answer or "team" in answer.lower()


def test_3_speech_recognition_model():
    """TEST 3: Query 'What technology is used for speech recognition?' returns OpenAI Whisper."""
    pdf_bytes = helper_create_pdf_bytes(["System Architecture: Speech recognition module is powered by OpenAI Whisper."])
    upload_res = client.post("/api/documents/upload", files={"file": ("speech_doc.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    doc_id = upload_res.json()["document_id"]

    res = client.post("/api/query", json={"query": "What technology is used for speech recognition?", "document_id": doc_id, "retrieval_method": "hybrid_reranked"})
    assert res.status_code == 200
    data = res.json()
    assert "Whisper" in data["answer"]


def test_4_sentiment_analysis_model():
    """TEST 4: Query 'What model is used for sentiment analysis?' returns DistilBERT."""
    pdf_bytes = helper_create_pdf_bytes(["Text Classifier: The model used for sentiment analysis is DistilBERT."])
    upload_res = client.post("/api/documents/upload", files={"file": ("sentiment_doc.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    doc_id = upload_res.json()["document_id"]

    res = client.post("/api/query", json={"query": "What model is used for sentiment analysis?", "document_id": doc_id, "retrieval_method": "hybrid_reranked"})
    assert res.status_code == 200
    data = res.json()
    assert "DistilBERT" in data["answer"]


def test_5_emotion_detection_model():
    """TEST 5: Query 'What model is used for emotion detection?' returns DistilRoBERTa."""
    pdf_bytes = helper_create_pdf_bytes(["Emotion Classifier: The model used for emotion detection is DistilRoBERTa."])
    upload_res = client.post("/api/documents/upload", files={"file": ("emotion_doc.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    doc_id = upload_res.json()["document_id"]

    res = client.post("/api/query", json={"query": "What model is used for emotion detection?", "document_id": doc_id, "retrieval_method": "hybrid_reranked"})
    assert res.status_code == 200
    data = res.json()
    assert "DistilRoBERTa" in data["answer"]


def test_6_response_generation_model():
    """TEST 6: Query 'What model is used for response generation?' returns FLAN-T5."""
    pdf_bytes = helper_create_pdf_bytes(["LLM Component: Response generation is performed by FLAN-T5."])
    upload_res = client.post("/api/documents/upload", files={"file": ("generation_doc.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    doc_id = upload_res.json()["document_id"]

    res = client.post("/api/query", json={"query": "What model is used for response generation?", "document_id": doc_id, "retrieval_method": "hybrid_reranked"})
    assert res.status_code == 200
    data = res.json()
    assert "FLAN-T5" in data["answer"]


def test_7_fee_amount_exact_value():
    """TEST 7: Query 'What is the fee amount?' returns exact fee from document."""
    pdf_bytes = helper_create_pdf_bytes(["Financial Details: The total annual tuition fee amount is ₹25,000."])
    upload_res = client.post("/api/documents/upload", files={"file": ("financials.pdf", io.BytesIO(pdf_bytes), "application/pdf")})
    doc_id = upload_res.json()["document_id"]

    res = client.post("/api/query", json={"query": "What is the fee amount?", "document_id": doc_id, "retrieval_method": "hybrid_reranked"})
    assert res.status_code == 200
    data = res.json()
    assert "₹25,000" in data["answer"] or "25,000" in data["answer"]


def test_8_unanswerable_question_refusal():
    """TEST 8: Negative test query 'What is the CEO's phone number?' returns refusal."""
    res = client.post("/api/query", json={"query": "What is the CEO's phone number?", "retrieval_method": "hybrid_reranked"})
    assert res.status_code == 200
    data = res.json()
    assert data["answer"] == "I couldn't find the answer in the provided documents."
    assert data["cited_count"] == 0
