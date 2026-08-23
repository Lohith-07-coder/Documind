import numpy as np
from typing import List, Dict, Any


def is_chunk_relevant(retrieved_pages: List[int], ground_truth_pages: List[int]) -> bool:
    """
    Determines if a retrieved chunk is relevant based on page number overlap with ground truth.
    """
    if not ground_truth_pages:
        return False
    return bool(set(retrieved_pages).intersection(set(ground_truth_pages)))


def calculate_recall_at_k(
    retrieved_results_per_query: List[List[List[int]]],
    ground_truth_pages_per_query: List[List[int]],
    k: int
) -> float:
    """
    Calculates Recall@K across all queries.
    Recall@K = (Number of queries with at least 1 relevant chunk in top-K) / Total Queries
    """
    if not ground_truth_pages_per_query:
        return 0.0

    valid_queries = 0
    hits = 0

    for retrieved_chunks, gt_pages in zip(retrieved_results_per_query, ground_truth_pages_per_query):
        if not gt_pages:
            # Skip unanswerable queries from retrieval recall calculation
            continue

        valid_queries += 1
        top_k_chunks = retrieved_chunks[:k]

        has_hit = any(is_chunk_relevant(chunk_pages, gt_pages) for chunk_pages in top_k_chunks)
        if has_hit:
            hits += 1

    if valid_queries == 0:
        return 0.0

    return round(float(hits / valid_queries), 4)


def calculate_mrr(
    retrieved_results_per_query: List[List[List[int]]],
    ground_truth_pages_per_query: List[List[int]],
    k: int = 10
) -> float:
    """
    Calculates Mean Reciprocal Rank (MRR) across all queries up to rank K.
    RR = 1.0 / rank_of_first_relevant_chunk (0.0 if not found in top-K).
    """
    if not ground_truth_pages_per_query:
        return 0.0

    rr_list = []
    for retrieved_chunks, gt_pages in zip(retrieved_results_per_query, ground_truth_pages_per_query):
        if not gt_pages:
            continue

        reciprocal_rank = 0.0
        for rank, chunk_pages in enumerate(retrieved_chunks[:k], start=1):
            if is_chunk_relevant(chunk_pages, gt_pages):
                reciprocal_rank = 1.0 / rank
                break

        rr_list.append(reciprocal_rank)

    if not rr_list:
        return 0.0

    return round(float(np.mean(rr_list)), 4)


def calculate_precision_at_k(
    retrieved_results_per_query: List[List[List[int]]],
    ground_truth_pages_per_query: List[List[int]],
    k: int
) -> float:
    """
    Calculates Precision@K across all queries.
    Precision@K = (Number of relevant chunks in top-K) / K
    """
    if not ground_truth_pages_per_query:
        return 0.0

    precisions = []
    for retrieved_chunks, gt_pages in zip(retrieved_results_per_query, ground_truth_pages_per_query):
        if not gt_pages:
            continue

        top_k_chunks = retrieved_chunks[:k]
        if not top_k_chunks:
            precisions.append(0.0)
            continue

        relevant_count = sum(1 for chunk_pages in top_k_chunks if is_chunk_relevant(chunk_pages, gt_pages))
        precisions.append(relevant_count / min(len(top_k_chunks), k))

    if not precisions:
        return 0.0

    return round(float(np.mean(precisions)), 4)


def calculate_latency_stats(latencies_ms: List[float]) -> Dict[str, float]:
    """
    Computes summary latency metrics (Mean, Min, Max, P50, P95) in milliseconds.
    """
    if not latencies_ms:
        return {"mean": 0.0, "min": 0.0, "max": 0.0, "p50": 0.0, "p95": 0.0}

    arr = np.array(latencies_ms, dtype=np.float64)
    return {
        "mean": round(float(np.mean(arr)), 2),
        "min": round(float(np.min(arr)), 2),
        "max": round(float(np.max(arr)), 2),
        "p50": round(float(np.percentile(arr, 50)), 2),
        "p95": round(float(np.percentile(arr, 95)), 2)
    }
