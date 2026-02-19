"""PDF to page screenshots using PyMuPDF."""

from pathlib import Path

import pymupdf


def pdf_to_page_images(pdf_path: str | Path, dpi: int = 100) -> list[bytes]:
    """Convert each page of a PDF to raw PNG bytes.

    Args:
        pdf_path: Path to the PDF file.
        dpi: Resolution for rendering. 100 works well for most vision LLMs.

    Returns:
        List of raw PNG bytes, one per page.
    """
    doc = pymupdf.open(str(pdf_path))
    images: list[bytes] = []

    for page in doc:
        zoom = dpi / 72  # 72 is the default PDF DPI
        matrix = pymupdf.Matrix(zoom, zoom)
        pixmap = page.get_pixmap(matrix=matrix)
        png_bytes = pixmap.tobytes("png")
        images.append(png_bytes)

    doc.close()
    return images


def get_page_count(pdf_path: str | Path) -> int:
    """Return the number of pages in a PDF."""
    doc = pymupdf.open(str(pdf_path))
    count = len(doc)
    doc.close()
    return count
