"""Document upload and review endpoints."""

import asyncio
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile

from app.common.a2a_client import call_text_agent, call_text_agent_str, call_vision_agent
from app.common.settings import get_settings
from app.models.schemas import (
    ConsistencyReviewResult,
    DocumentContent,
    DocumentError,
    DocumentUploadResponse,
    ErrorCategory,
    ExtractedPage,
    GrammarReviewResult,
    PageMarkdown,
    ReviewResponse,
    StyleReviewResult,
)
from app.services.pdf_screenshots import pdf_to_page_images

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])

# In-memory store (swap for a database later)
_documents: dict[str, DocumentContent] = {}

# Maps agent name → (result type, error category)
_AGENT_SPECS: dict[str, tuple[type, ErrorCategory]] = {
    "grammar": (GrammarReviewResult, ErrorCategory.grammar),
    "style": (StyleReviewResult, ErrorCategory.style),
    "consistency": (ConsistencyReviewResult, ErrorCategory.consistency),
}


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=200,
    summary="Upload a PDF document",
    response_description="The newly created document ID and page count.",
    responses={
        400: {"description": "Invalid file type (only PDF supported)"},
        413: {"description": "File exceeds maximum upload size"},
        422: {"description": "PDF could not be rendered"},
        502: {"description": "Vision LLM failed to extract content"},
    },
)
async def upload_document(file: UploadFile):
    """
    Upload a PDF document for content extraction.

    The document is saved to disk, each page is rendered to an image,
    and a vision LLM extracts the content as markdown.  The extracted
    content is stored in memory and can be retrieved or reviewed later.
    """
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    settings = get_settings()

    # Check file size
    contents = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Max {settings.max_upload_size_mb}MB.",
        )

    # Save PDF to disk
    doc_id = uuid.uuid4().hex[:12]
    upload_dir = Path(settings.upload_dir) / doc_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = upload_dir / file.filename
    pdf_path.write_bytes(contents)
    logger.info("Saved PDF %s (%d bytes, id=%s)", file.filename, len(contents), doc_id)

    # Screenshot each page
    try:
        page_images = pdf_to_page_images(pdf_path)
    except Exception:
        logger.exception("Failed to render PDF pages for doc %s", doc_id)
        raise HTTPException(status_code=422, detail="Could not process the PDF file.")

    page_count = len(page_images)
    logger.info("Rendered %d page(s) for doc %s", page_count, doc_id)

    # Extract markdown from each page via vision LLM (A2A)
    try:
        extractor_url = f"{settings.agents_service_url}/extractor"
        extracted_pages: list[ExtractedPage] = []
        for page_num, img in enumerate(page_images, start=1):
            prompt = f"Convert this document page (page {page_num}) to Markdown."
            markdown = await call_vision_agent(extractor_url, img, prompt)
            extracted_pages.append(ExtractedPage(markdown=markdown))
    except Exception:
        logger.exception("Vision LLM extraction failed for doc %s", doc_id)
        raise HTTPException(
            status_code=502,
            detail="Failed to extract content from PDF pages. Is the agents service running?",
        )

    # Build raw markdown from all pages
    pages = [
        PageMarkdown(page_number=i + 1, markdown=ep.markdown)
        for i, ep in enumerate(extracted_pages)
    ]

    # Clean up each page's markdown individually via the fixer agent (per-page
    # is faster and more reliable than sending the entire document at once).
    fixer_url = f"{settings.agents_service_url}/markdown_fixer"
    fixed_pages: list[str] = []
    for page in pages:
        try:
            fixed = await asyncio.wait_for(
                call_text_agent_str(fixer_url, page.markdown),
                timeout=120,
            )
            fixed_pages.append(fixed)
            logger.info("Fixed markdown for page %d of doc %s", page.page_number, doc_id)
        except Exception:
            logger.warning(
                "Markdown fixer failed for page %d of doc %s, using raw",
                page.page_number, doc_id, exc_info=True,
            )
            fixed_pages.append(page.markdown)

    full_markdown = "\n\n---\n\n".join(fixed_pages)

    doc_content = DocumentContent(
        document_id=doc_id,
        page_count=page_count,
        pages=pages,
        full_markdown=full_markdown,
    )
    _documents[doc_id] = doc_content

    logger.info("Document %s processed successfully (%d pages)", doc_id, page_count)
    return DocumentUploadResponse(
        document_id=doc_id,
        page_count=page_count,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentContent,
    summary="Get document content",
    response_description="The extracted markdown content for every page.",
    responses={
        404: {"description": "Document not found"},
    },
)
async def get_document(document_id: str):
    """
    Retrieve the extracted markdown content for a previously uploaded document.

    Returns per-page markdown as well as the full concatenated markdown.
    """
    doc = _documents.get(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.post(
    "/{document_id}/review",
    response_model=ReviewResponse,
    summary="Review a document",
    response_description="A list of identified issues with their locations and suggestions.",
    responses={
        404: {"description": "Document not found"},
        502: {"description": "All review agents failed"},
    },
)
async def review_document(document_id: str):
    """
    Run AI review agents on the document in parallel.

    Three independent agents analyse the extracted markdown:

    - **Grammar** — spelling and grammatical errors
    - **Style** — clarity, conciseness, and readability
    - **Consistency** — terminology, formatting, and notation uniformity

    If some agents fail, the response still contains results from the
    successful agents and notes which ones failed in the summary.
    """
    doc = _documents.get(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    markdown = doc.full_markdown
    logger.info("Starting review for doc %s (%d chars)", document_id, len(markdown))

    settings = get_settings()
    base = settings.agents_service_url

    agent_names = list(_AGENT_SPECS.keys())

    # Run all review agents in parallel via A2A
    results = await asyncio.gather(
        *(
            call_text_agent(f"{base}/{name}", markdown, _AGENT_SPECS[name][0])
            for name in agent_names
        ),
        return_exceptions=True,
    )

    # Log failures but don't abort the whole review
    failed_agents: list[str] = []
    for name, result in zip(agent_names, results):
        if isinstance(result, Exception):
            logger.error("%s agent failed: %s", name.capitalize(), result)
            failed_agents.append(name)

    if len(failed_agents) == len(agent_names):
        raise HTTPException(
            status_code=502,
            detail="All review agents failed. Is the agents service running?",
        )

    # Merge all errors into a unified list
    errors: list[DocumentError] = []
    for name, result in zip(agent_names, results):
        if isinstance(result, Exception):
            continue
        _, category = _AGENT_SPECS[name]
        for err in result.errors:
            errors.append(
                DocumentError(
                    id=uuid.uuid4().hex[:8],
                    category=category,
                    severity=err.severity,
                    message=err.message,
                    suggestion=err.suggestion,
                    text=err.text,
                    offset_start=err.offset_start,
                    offset_end=err.offset_end,
                )
            )

    errors.sort(key=lambda e: e.offset_start)

    counts = {cat: 0 for cat in ErrorCategory}
    for e in errors:
        counts[e.category] += 1

    summary = (
        f"Found {len(errors)} issue(s): "
        f"{counts[ErrorCategory.grammar]} grammar/spelling, "
        f"{counts[ErrorCategory.style]} style/clarity, "
        f"{counts[ErrorCategory.consistency]} consistency."
    )
    if failed_agents:
        summary += f" (Note: {', '.join(failed_agents)} agent(s) failed)"

    logger.info("Review complete for doc %s: %d issues found", document_id, len(errors))
    return ReviewResponse(
        document_id=document_id,
        errors=errors,
        summary=summary,
    )
