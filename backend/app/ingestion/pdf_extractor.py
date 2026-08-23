import fitz  # PyMuPDF
from typing import Dict, Any, List


class PDFExtractionError(Exception):
    """Custom exception raised when PDF extraction fails or PDF is corrupted."""
    pass


def extract_pdf_text(pdf_bytes: bytes, filename: str) -> Dict[str, Any]:
    """
    Extracts text page-by-page from a PDF byte stream using PyMuPDF (fitz).
    Validates PDF header signature and structure before processing.

    Args:
        pdf_bytes (bytes): Raw binary content of the PDF file.
        filename (str): Name of the uploaded document.

    Returns:
        Dict[str, Any]: Structured dictionary containing document metadata and page text.

    Raises:
        PDFExtractionError: If the PDF stream is invalid, empty, corrupted, or lacks %PDF- header.
    """
    if not pdf_bytes or len(pdf_bytes) == 0:
        raise PDFExtractionError("PDF file content is empty.")

    # Validate PDF magic header signature in first 1024 bytes
    if b"%PDF-" not in pdf_bytes[:1024]:
        raise PDFExtractionError("Corrupted or invalid PDF structure. Missing '%PDF-' header signature.")

    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        raise PDFExtractionError(f"Failed to parse PDF document. File may be corrupted or encrypted: {str(e)}")

    try:
        page_count = len(doc)
        if page_count == 0:
            raise PDFExtractionError("PDF document contains 0 pages.")

        pages: List[Dict[str, Any]] = []
        total_text_length = 0

        for i in range(page_count):
            page = doc.load_page(i)
            text = page.get_text() or ""
            stripped_text = text.strip()
            total_text_length += len(stripped_text)

            pages.append({
                "page_number": i + 1,
                "text": text
            })

        has_text = total_text_length > 0
        status = "processed" if has_text else "no_text_found"
        message = (
            "Successfully extracted text page-by-page."
            if has_text
            else "No extractable text found in this PDF. It may be scanned or image-based."
        )

        return {
            "document_name": filename,
            "page_count": page_count,
            "extracted_pages": page_count,
            "status": status,
            "message": message,
            "has_extractable_text": has_text,
            "pages": pages
        }
    except PDFExtractionError:
        raise
    except Exception as e:
        raise PDFExtractionError(f"Error during page-by-page PDF extraction: {str(e)}")
    finally:
        if 'doc' in locals() and doc:
            doc.close()
