from typing import List, Dict, Any, Tuple
from app.config import settings


def build_context_prompt(
    chunks: List[Dict[str, Any]],
    query: str,
    max_chunks: int = settings.MAX_CONTEXT_CHUNKS
) -> Tuple[str, List[Dict[str, Any]]]:
    """
    Formats retrieved candidate chunks into numbered context blocks for prompt injection,
    deduplicating redundant texts while preserving source metadata for citation mapping.

    Args:
        chunks (List[Dict[str, Any]]): Retrieved chunk metadata objects.
        query (str): User question.
        max_chunks (int): Maximum number of chunks to include in context window.

    Returns:
        Tuple[str, List[Dict[str, Any]]]: (formatted_context_string, clean_retrieved_sources_list)
    """
    if not chunks:
        return "No relevant context found.", []

    context_blocks: List[str] = []
    retrieved_sources: List[Dict[str, Any]] = []

    seen_keys = set()
    source_counter = 1

    for chunk in chunks:
        doc_name = chunk.get("document_name", "document.pdf")
        doc_id = chunk.get("document_id", "")
        pages = chunk.get("page_numbers", [1])
        pages_str = ", ".join(map(str, pages))
        chunk_id = chunk.get("chunk_id", f"chunk_{source_counter:04d}")
        text = chunk.get("text", "").strip()

        # Deduplicate exact/near-duplicate chunk text by document name and normalized text
        norm_text = " ".join(text.lower().split())
        chunk_key = f"{doc_name}::{norm_text}"
        if chunk_key in seen_keys:
            continue
        seen_keys.add(chunk_key)

        retrieval_score = float(chunk.get("retrieval_score", chunk.get("score", 0.0)))
        rerank_score = float(chunk.get("rerank_score", chunk.get("score", 0.0)))

        block = f"[Source {source_counter}]\nDocument: {doc_name}\nPage: {pages_str}\nChunk ID: {chunk_id}\n\nContent:\n{text}"
        context_blocks.append(block)

        retrieved_sources.append({
            "source_id": f"source_{source_counter}",
            "source_index": source_counter,
            "document_id": doc_id,
            "document_name": doc_name,
            "page_numbers": pages,
            "chunk_id": chunk_id,
            "text": text,
            "retrieval_score": round(retrieval_score, 4),
            "rerank_score": round(rerank_score, 4),
            "score": round(rerank_score, 4)
        })

        source_counter += 1
        if len(context_blocks) >= max_chunks:
            break

    formatted_context = "\n\n".join(context_blocks)
    return formatted_context, retrieved_sources
