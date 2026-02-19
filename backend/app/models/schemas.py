"""Pydantic models for API requests and responses."""

from enum import Enum

from pydantic import BaseModel, Field


# ── Document ──────────────────────────────────────────────────────────────────


class DocumentUploadResponse(BaseModel):
    """Response returned after a successful document upload."""

    document_id: str = Field(description="Unique 12-character hex identifier")
    page_count: int = Field(description="Number of pages extracted from the PDF")
    message: str = "Document uploaded successfully"

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "document_id": "8d22b2c58fb8",
                    "page_count": 4,
                    "message": "Document uploaded successfully",
                }
            ]
        }
    }


class PageMarkdown(BaseModel):
    """Markdown content extracted from a single PDF page."""

    page_number: int = Field(description="1-based page number")
    markdown: str = Field(description="Markdown text extracted by the vision LLM")


class DocumentContent(BaseModel):
    """Full extracted content of an uploaded document."""

    document_id: str = Field(description="Unique document identifier")
    page_count: int = Field(description="Total number of pages")
    pages: list[PageMarkdown] = Field(description="Per-page extracted markdown")
    full_markdown: str = Field(description="All pages concatenated with page separators")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "document_id": "8d22b2c58fb8",
                    "page_count": 2,
                    "pages": [
                        {"page_number": 1, "markdown": "# Title\n\nFirst page content."},
                        {"page_number": 2, "markdown": "## Section 2\n\nSecond page."},
                    ],
                    "full_markdown": "# Title\n\nFirst page content.\n\n---\n\n## Section 2\n\nSecond page.",
                }
            ]
        }
    }


# ── Errors / Review ──────────────────────────────────────────────────────────


class ErrorSeverity(str, Enum):
    """How severe the identified issue is."""

    info = "info"
    warning = "warning"
    error = "error"


class ErrorCategory(str, Enum):
    """The category of the review issue."""

    grammar = "grammar"
    spelling = "spelling"
    style = "style"
    consistency = "consistency"


class DocumentError(BaseModel):
    """A single issue found during document review."""

    id: str = Field(description="Unique error identifier")
    category: ErrorCategory
    severity: ErrorSeverity
    message: str = Field(description="Human-readable error description")
    suggestion: str | None = Field(default=None, description="Suggested fix")
    text: str = Field(description="The erroneous text snippet")
    offset_start: int = Field(description="Character offset start in full markdown")
    offset_end: int = Field(description="Character offset end in full markdown")
    page_number: int | None = Field(default=None, description="Source page number")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "id": "a1b2c3d4",
                    "category": "grammar",
                    "severity": "error",
                    "message": "Subject-verb disagreement",
                    "suggestion": "The results show",
                    "text": "The results shows",
                    "offset_start": 142,
                    "offset_end": 159,
                    "page_number": 1,
                }
            ]
        }
    }


class ReviewResponse(BaseModel):
    """Combined result of all review agents for a document."""

    document_id: str = Field(description="The reviewed document's ID")
    errors: list[DocumentError] = Field(description="All issues found, sorted by position")
    summary: str = Field(description="Brief human-readable summary of the review")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "document_id": "8d22b2c58fb8",
                    "errors": [
                        {
                            "id": "a1b2c3d4",
                            "category": "consistency",
                            "severity": "warning",
                            "message": "Inconsistent heading capitalisation",
                            "suggestion": "Use title case: 'Investor Information'",
                            "text": "Investor information",
                            "offset_start": 55,
                            "offset_end": 75,
                            "page_number": 1,
                        }
                    ],
                    "summary": "Found 1 issue(s): 0 grammar/spelling, 0 style/clarity, 1 consistency.",
                }
            ]
        }
    }


# ── Agent output models (structured output from LLMs) ────────────────────────


class ExtractedPage(BaseModel):
    """Output from the vision agent for a single page."""
    markdown: str = Field(description="Markdown representation of the page")


class GrammarError(BaseModel):
    text: str = Field(description="The text containing the error")
    message: str = Field(description="Description of the grammar/spelling issue")
    suggestion: str = Field(description="Corrected version")
    offset_start: int = Field(description="Character offset start")
    offset_end: int = Field(description="Character offset end")
    severity: ErrorSeverity = ErrorSeverity.error


class GrammarReviewResult(BaseModel):
    errors: list[GrammarError]


class StyleIssue(BaseModel):
    text: str = Field(description="The text with the style issue")
    message: str = Field(description="Description of the style issue")
    suggestion: str = Field(description="Improved version")
    offset_start: int = Field(description="Character offset start")
    offset_end: int = Field(description="Character offset end")
    severity: ErrorSeverity = ErrorSeverity.warning


class StyleReviewResult(BaseModel):
    errors: list[StyleIssue]


class ConsistencyIssue(BaseModel):
    text: str = Field(description="The inconsistent text")
    message: str = Field(description="Description of the inconsistency")
    suggestion: str = Field(description="Suggested consistent version")
    offset_start: int = Field(description="Character offset start")
    offset_end: int = Field(description="Character offset end")
    severity: ErrorSeverity = ErrorSeverity.warning


class ConsistencyReviewResult(BaseModel):
    errors: list[ConsistencyIssue]
