import uuid
import logging
from typing import List, Optional
from fastapi import APIRouter, File, UploadFile, HTTPException, status
from pydantic import BaseModel

from app.config import settings
from app.ingestion.pdf_extractor import extract_pdf_text, PDFExtractionError

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/documents",
    tags=["documents"]
)


class PageExtract(BaseModel):
    page_number: int
    text: str


class DocumentUploadResponse(BaseModel):
    document_id: str
    document_name: str
    page_count: int
    extracted_pages: int
    status: str
    message: Optional[str] = None
    pages: List[PageExtract]


ALLOWED_EXTENSIONS = {".pdf"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/acrobat",
    "applications/vnd.pdf",
    "text/pdf",
    "text/x-pdf",
    "application/octet-stream",  # Browsers sometimes upload PDFs with generic stream type
}


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload and extract text from a PDF document",
    description="Validates PDF format and size limit, extracts page-by-page text, and preserves page metadata.",
)
async def upload_document(file: UploadFile = File(...)):
    # 1. Validate file presence
    if not file or not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file uploaded. Please select a valid PDF file."
        )

    filename = file.filename
    lower_filename = filename.lower()

    # 2. Validate file extension
    if not any(lower_filename.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Only PDF files (.pdf) are allowed. Received: '{filename}'"
        )

    # 3. Validate MIME content type (if provided and explicitly invalid)
    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file content type '{file.content_type}'. Expected PDF document."
        )

    # 4. Read file content and validate size limit
    try:
        content = await file.read()
    except Exception as e:
        logger.error(f"Failed to read uploaded file stream: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read uploaded file content."
        )

    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum upload limit of {settings.MAX_UPLOAD_SIZE_MB}MB."
        )

    # 5. Extract text page-by-page using PyMuPDF
    try:
        extraction_result = extract_pdf_text(pdf_bytes=content, filename=filename)
    except PDFExtractionError as e:
        logger.warning(f"PDF extraction validation failed for '{filename}': {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Unexpected error during PDF processing for '{filename}': {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred while processing the document."
        )

    # 6. Generate unique Document ID
    document_id = str(uuid.uuid4())

    return DocumentUploadResponse(
        document_id=document_id,
        document_name=extraction_result["document_name"],
        page_count=extraction_result["page_count"],
        extracted_pages=extraction_result["extracted_pages"],
        status=extraction_result["status"],
        message=extraction_result.get("message"),
        pages=[
            PageExtract(
                page_number=page["page_number"],
                text=page["text"]
            )
            for page in extraction_result["pages"]
        ]
    )
