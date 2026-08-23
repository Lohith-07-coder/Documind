import sys
import json
import io
import fitz
from pathlib import Path
from fastapi.testclient import TestClient

# Add backend to sys.path
backend_dir = Path(__file__).resolve().parent.parent.parent / "backend"
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.main import app  # noqa: E402

client = TestClient(app)


def run_benchmark():
    eval_file = Path(__file__).resolve().parent / "retrieval_eval.json"
    if not eval_file.exists():
        print(f"Benchmark file {eval_file} not found.")
        return

    with open(eval_file, "r", encoding="utf-8") as f:
        eval_set = json.load(f)

    print(f"Loaded {len(eval_set)} evaluation questions.")

    # Create dummy multi-page PDF covering benchmark topics
    pages_text = [
        "DocuMind uses Retrieval-Augmented Generation (RAG) to ground AI responses in source document context. PyMuPDF is used for page-by-page text extraction.",
        "SentenceTransformers model all-MiniLM-L6-v2 produces 384-dimensional dense embeddings. FAISS IndexFlatIP computes Cosine Similarity via Inner Product.",
        "Reciprocal Rank Fusion (RRF) combines vector and keyword search ranks. Text chunking uses CHUNK_SIZE=500 and CHUNK_OVERLAP=50.",
        "BM25 sparse lexical keyword search uses BM25Okapi tokenization. Maximum context sent to LLM is MAX_CONTEXT_CHUNKS=5.",
        "DocuMind handles low similarity scores using SIMILARITY_THRESHOLD=0.20 for refusal messages. Source citations include page_numbers and chunk_id.",
        "FastAPI endpoint POST /api/query handles RAG question answering. FAISS files index.faiss and metadata.json are persisted to data/vector_store.",
        "LLM temperature is set to 0.0 for deterministic factual answers. Duplicate document uploads trigger remove_document clean rebuild for document isolation.",
        "Backend FastAPI settings allow CORS origins localhost:5173 and 127.0.0.1:5173."
    ]

    doc = fitz.open()
    for text in pages_text:
        page = doc.new_page()
        page.insert_text((50, 50), text)
    pdf_bytes = doc.tobytes()
    doc.close()

    upload_res = client.post(
        "/api/documents/upload",
        files={"file": ("rag_architecture_guide.pdf", io.BytesIO(pdf_bytes), "application/pdf")}
    )

    if upload_res.status_code != 200:
        print(f"Failed to upload evaluation document: {upload_res.text}")
        return

    methods = ["vector", "bm25", "hybrid", "hybrid_reranked"]
    metrics = {m: {"recall_3": 0, "recall_5": 0, "mrr_sum": 0.0} for m in methods}

    total_q = len(eval_set)

    for item in eval_set:
        query = item["question"]
        expected_keywords = item["expected_keywords"]

        for m in methods:
            res = client.post("/api/search", json={"query": query, "top_k": 5, "retrieval_method": m})
            if res.status_code != 200:
                continue

            results = res.json().get("results", [])

            # Check matching ranks
            found_rank = None
            for idx, r in enumerate(results, start=1):
                chunk_text = r.get("text", "")
                if any(kw.lower() in chunk_text.lower() for kw in expected_keywords):
                    if found_rank is None:
                        found_rank = idx
                    break

            if found_rank is not None:
                if found_rank <= 3:
                    metrics[m]["recall_3"] += 1
                if found_rank <= 5:
                    metrics[m]["recall_5"] += 1
                metrics[m]["mrr_sum"] += (1.0 / found_rank)

    print("\n================ RETRIEVAL BENCHMARK RESULTS ================")
    print(f"{'Method':<16} | {'Recall@3':<10} | {'Recall@5':<10} | {'MRR':<10}")
    print("-" * 56)

    results_summary = {}
    for m in methods:
        r3 = round(metrics[m]["recall_3"] / total_q, 4)
        r5 = round(metrics[m]["recall_5"] / total_q, 4)
        mrr = round(metrics[m]["mrr_sum"] / total_q, 4)
        results_summary[m] = {"recall@3": r3, "recall@5": r5, "mrr": mrr}
        print(f"{m.upper():<16} | {r3:<10} | {r5:<10} | {mrr:<10}")

    print("=============================================================\n")
    return results_summary


if __name__ == "__main__":
    run_benchmark()
