import time
import logging
from typing import List, Dict, Any
from app.api.documents import perform_rag_query, QueryRequest
from tests.evaluation.metrics import calculate_latency_stats

logger = logging.getLogger(__name__)


def evaluate_generation_pipeline(
    dataset: List[Dict[str, Any]],
    doc_id: str,
    retrieval_method: str = "hybrid_reranked"
) -> Dict[str, Any]:
    """
    Evaluates end-to-end RAG answer generation, citation accuracy, faithfulness,
    and hallucination refusal over the evaluation dataset.

    Args:
        dataset (List[Dict[str, Any]]): Ground-truth evaluation dataset items.
        doc_id (str): Document ID of indexed evaluation document.
        retrieval_method (str): Strategy to use for evaluation.

    Returns:
        Dict[str, Any]: Generation evaluation metrics and failure classification log.
    """
    total_queries = len(dataset)
    answerable_queries = [item for item in dataset if item.get("relevant_page_numbers")]
    unanswerable_queries = [item for item in dataset if not item.get("relevant_page_numbers")]

    total_answerable = len(answerable_queries)
    total_unanswerable = len(unanswerable_queries)

    correct_answers = 0
    correct_citations = 0
    refusal_successes = 0

    generation_latencies_ms: List[float] = []
    failures: List[Dict[str, Any]] = []

    for item in dataset:
        qid = item["id"]
        query = item["question"]
        expected_answer = item.get("expected_answer", "")
        gt_pages = item.get("relevant_page_numbers", [])
        is_negative = len(gt_pages) == 0

        query_req = QueryRequest(
            query=query,
            top_k=5,
            document_id=doc_id,
            retrieval_method=retrieval_method
        )

        start_time = time.perf_counter()
        response = perform_rag_query(query_req)
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        generation_latencies_ms.append(elapsed_ms)

        gen_answer = response.answer
        cited_sources = response.sources
        retrieved_sources = response.retrieved_sources

        # 1. Evaluate Negative / Unanswerable queries
        if is_negative:
            if "couldn't find the answer" in gen_answer.lower() and response.cited_count == 0:
                refusal_successes += 1
            else:
                failures.append({
                    "id": qid,
                    "query": query,
                    "category": item.get("category", "F_unanswerable"),
                    "failure_type": "HALLUCINATION_FAILURE",
                    "generated_answer": gen_answer,
                    "expected_answer": expected_answer,
                    "cited_sources": [s.model_dump() for s in cited_sources]
                })
            continue

        # 2. Evaluate Answer Groundedness / Accuracy for answerable queries
        ans_clean = gen_answer.lower()
        exp_clean = expected_answer.lower()

        # Check key entity presence in answer
        is_ans_correct = any(
            token in ans_clean
            for token in exp_clean.split()
            if len(token) > 3 and token not in {"this", "that", "from", "using", "with", "system"}
        )

        if is_ans_correct:
            correct_answers += 1
        else:
            failures.append({
                "id": qid,
                "query": query,
                "category": item.get("category", "unknown"),
                "failure_type": "GENERATION_FAILURE",
                "generated_answer": gen_answer,
                "expected_answer": expected_answer,
                "retrieved_pages": [s.page_numbers for s in retrieved_sources]
            })

        # 3. Evaluate Citation Accuracy
        if cited_sources:
            cited_pages = set()
            for src in cited_sources:
                cited_pages.update(src.page_numbers)

            has_correct_citation = bool(cited_pages.intersection(set(gt_pages)))
            if has_correct_citation:
                correct_citations += 1
            else:
                failures.append({
                    "id": qid,
                    "query": query,
                    "category": item.get("category", "unknown"),
                    "failure_type": "CITATION_FAILURE",
                    "generated_answer": gen_answer,
                    "expected_page_numbers": gt_pages,
                    "cited_pages": list(cited_pages)
                })
        elif is_ans_correct:
            # Answer was correct but no citation attached
            failures.append({
                "id": qid,
                "query": query,
                "category": item.get("category", "unknown"),
                "failure_type": "CITATION_FAILURE",
                "generated_answer": gen_answer,
                "expected_page_numbers": gt_pages,
                "cited_pages": []
            })

    faithfulness_score = round(correct_answers / total_answerable, 4) if total_answerable > 0 else 1.0
    citation_accuracy_score = round(correct_citations / total_answerable, 4) if total_answerable > 0 else 1.0
    hallucination_refusal_rate = round(refusal_successes / total_unanswerable, 4) if total_unanswerable > 0 else 1.0

    latency_stats = calculate_latency_stats(generation_latencies_ms)

    return {
        "total_queries": total_queries,
        "answerable_queries": total_answerable,
        "unanswerable_queries": total_unanswerable,
        "faithfulness": faithfulness_score,
        "answer_relevance": faithfulness_score,
        "citation_accuracy": citation_accuracy_score,
        "hallucination_refusal_rate": hallucination_refusal_rate,
        "latency_ms": latency_stats,
        "failures": failures
    }
