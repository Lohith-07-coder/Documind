import re
from typing import List, Dict, Any, Optional


class TextChunker:
    """
    Token-aware and page-preserving text chunker for DocuMind.
    Splits document text into semantic chunks while maintaining source traceability.
    """

    SEPARATORS = ["\n\n", "\n", ". ", "? ", "! ", "; ", " ", ""]

    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        """
        Initialize chunker with configurable chunk size and overlap.

        Args:
            chunk_size (int): Target maximum characters/tokens per chunk.
            chunk_overlap (int): Overlap size between adjacent chunks.
        """
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than 0.")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and < chunk_size.")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_pages(
        self,
        pages: List[Dict[str, Any]],
        document_id: str,
        document_name: str
    ) -> List[Dict[str, Any]]:
        """
        Splits page text into structured chunks with page tracking and metadata.

        Args:
            pages (List[Dict[str, Any]]): List of page objects containing 'page_number' and 'text'.
            document_id (str): Unique document identifier.
            document_name (str): Original filename of the document.

        Returns:
            List[Dict[str, Any]]: List of chunk metadata objects.
        """
        if not pages:
            return []

        # 1. Build concatenated text stream with page boundary tracking
        combined_text_parts: List[str] = []
        page_char_ranges: List[Dict[str, Any]] = []
        current_offset = 0

        for page in pages:
            page_num = page.get("page_number", 1)
            raw_text = page.get("text", "") or ""
            text = raw_text.strip()

            if not text:
                continue

            start_idx = current_offset
            combined_text_parts.append(text)
            # Account for space separator between pages
            current_offset += len(text) + 1  
            end_idx = current_offset

            page_char_ranges.append({
                "page_number": page_num,
                "start": start_idx,
                "end": end_idx
            })

        full_text = " ".join(combined_text_parts)
        if not full_text.strip():
            return []

        # 2. Slice text into chunks using recursive split boundaries
        raw_chunks = self._recursive_split(full_text)

        # 3. Assemble structured chunk metadata objects
        structured_chunks: List[Dict[str, Any]] = []

        for idx, (chunk_text, start_char, end_char) in enumerate(raw_chunks, start=1):
            # Identify all pages spanning this character range
            spanned_pages = [
                p_range["page_number"]
                for p_range in page_char_ranges
                if not (end_char <= p_range["start"] or start_char >= p_range["end"])
            ]

            # Fallback to page 1 if no range matched
            if not spanned_pages:
                spanned_pages = [1]

            chunk_id = f"{document_id}_chunk_{idx:04d}"

            structured_chunks.append({
                "chunk_id": chunk_id,
                "document_id": document_id,
                "document_name": document_name,
                "page_numbers": sorted(list(set(spanned_pages))),
                "chunk_index": idx,
                "text": chunk_text,
                "start_char": start_char,
                "end_char": end_char
            })

        return structured_chunks

    def _recursive_split(self, text: str) -> List[tuple[str, int, int]]:
        """
        Recursively splits text into chunks of target size with overlap.

        Returns:
            List[tuple[str, int, int]]: List of (chunk_text, start_char_index, end_char_index)
        """
        if len(text) <= self.chunk_size:
            return [(text.strip(), 0, len(text))]

        chunks: List[tuple[str, int, int]] = []
        start_idx = 0
        text_length = len(text)

        while start_idx < text_length:
            end_idx = min(start_idx + self.chunk_size, text_length)

            if end_idx < text_length:
                # Find best separator before end_idx
                best_split_point = -1
                for sep in self.SEPARATORS:
                    if not sep:
                        continue
                    last_sep_pos = text.rfind(sep, start_idx + self.chunk_overlap, end_idx)
                    if last_sep_pos != -1:
                        best_split_point = last_sep_pos + len(sep)
                        break

                if best_split_point != -1 and best_split_point > start_idx:
                    end_idx = best_split_point

            chunk_content = text[start_idx:end_idx].strip()
            if chunk_content:
                chunks.append((chunk_content, start_idx, end_idx))

            if end_idx >= text_length:
                break

            # Move start index forward with overlap
            next_start = end_idx - self.chunk_overlap
            if next_start <= start_idx:
                next_start = start_idx + 1
            start_idx = next_start

        return chunks


def chunk_document_pages(
    pages: List[Dict[str, Any]],
    document_id: str,
    document_name: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> List[Dict[str, Any]]:
    """
    Convenience function to instantiate TextChunker and slice pages into chunks.
    """
    chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return chunker.chunk_pages(pages=pages, document_id=document_id, document_name=document_name)
