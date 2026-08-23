import time
import logging
from typing import List, Dict, Any
from app.retrieval.hybrid import get_hybrid_retriever
from tests.evaluation.metrics import (
    calculate_recall_at_k,
    calculate_mrr,
    calculate_precision_at_k,
    calculate_latency_stats
)

logger = logging.getLogger(__name__)


def evaluate_retrieval_strategy(
    dataset: List[Dict[str, Any]],
    retrieval_method: str,
    doc_id: str,
    max_k: int = 10
) -> Dict[str, Any]:
    """
    Evaluates a specific retrieval method over the evaluation dataset.

    Args:
        dataset (List[Dict[str, Any]]): List of ground-truth evaluation items.
        retrieval_method (str): 'vector', 'bm25', 'hybrid', or 'hybrid_reranked'.
        doc_id (str): Document ID of indexed evaluation document.
        max_k (int): Maximum K for search.

    Returns:
        Dict[str, Any]: Evaluation metrics dictionary for the strategy.
    """
    retriever = get_hybrid_retriever()

    retrieved_results_per_query: List[List[List[int]]] = []
    ground_truth_pages_per_query: List[List[int]] = []
    latencies_ms: List[float] = []

    failures: List[Dict[str, Any]] = []

    for item in dataset:
        qid = item["id"]
        query = item["question"]
        gt_pages = item.get("relevant_page_numbers", [])
        ground_truth_pages_per_query.append(gt_pages)

        # Measure timing of search
        start_time = time.perf_counter()
        results = retriever.search(
            query=query,
            top_k=max_k,
            document_id=doc_id,
            retrieval_method=retrieval_method
        )
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        latencies_ms.append(elapsed_ms)

        retrieved_chunk_pages = [r.get("page_numbers", [1]) for r in results]
        retrieved_results_per_query.append(retrieved_chunk_pages)

        # Failure check if question is answerable but not hit in top-5
        if gt_pages:
            hit_in_top5 = any(
                bool(set(cp).intersection(set(gt_pages)))
                for cp in retrieved_chunk_pages[:5]
            )
            if not hit_in_top5:
                failures.append({
                    "id": qid,
                    "query": query,
                    "category": item.get("category", "unknown"),
                    "retrieval_method": retrieval_method,
                    "expected_page_numbers": gt_pages,
                    "retrieved_pages": [cp for cp in retrieved_chunk_pages[:5]],
                    "failure_type": "RETRIEVAL_FAILURE"
                })

    recall_3 = calculate_recall_at_k(retrieved_results_per_query, ground_truth_pages_per_query, k=3)
    recall_5 = calculate_recall_at_k(retrieved_results_per_query, ground_truth_pages_per_query, k=5)
    recall_10 = calculate_recall_at_k(retrieved_results_per_query, ground_truth_pages_per_query, k=10)

    mrr_score = calculate_mrr(retrieved_results_per_query, ground_truth_pages_per_query, k=10)

    precision_3 = calculate_precision_at_k(retrieved_results_per_query, ground_truth_pages_per_query, k=3)
    precision_5 = calculate_precision_at_k(retrieved_results_per_query, ground_truth_pages_per_query, k=5)

    latency_metrics = calculate_latency_stats(latencies_ms)

    return {
        "method": retrieval_method,
        "recall_at_3": recall_3,
        "recall_at_5": recall_5,
        "recall_at_10": recall_10,
        "mrr": mrr_score,
        "precision_at_3": precision_3,
        "precision_at_5": precision_5,
        "latency_ms": latency_metrics,
        "failures": failures
    }
