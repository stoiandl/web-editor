"""Page extractor agent: converts a page screenshot to markdown via vision LLM."""

import asyncio
from pathlib import Path

from pydantic_ai import Agent, BinaryContent

from app.common.models import get_vision_model
from app.common.prompts import load_prompts
from app.models.schemas import ExtractedPage

_prompts = load_prompts(Path(__file__).parent / "prompts.yaml")

page_extractor_agent = Agent(
    model=get_vision_model(),
    output_type=str,
    instructions=_prompts["system_prompt"],
)


async def extract_page_markdown(
    image_png_bytes: bytes,
    page_number: int,
) -> ExtractedPage:
    """Send a page screenshot to the vision LLM and get back markdown.

    Args:
        image_png_bytes: Raw PNG bytes of the page screenshot.
        page_number: Page number (used in the prompt).

    Returns:
        ExtractedPage with the markdown content.
    """
    user_prompt = _prompts["user_prompt"].format(page_number=page_number)

    result = await page_extractor_agent.run(
        [
            user_prompt,
            BinaryContent(data=image_png_bytes, media_type="image/png"),
        ],
    )
    return ExtractedPage(markdown=result.output)


async def extract_all_pages(
    page_images: list[bytes],
) -> list[ExtractedPage]:
    """Process pages sequentially via the vision LLM.

    Pages are processed one at a time to avoid exceeding the model's
    context window with multiple concurrent large image requests.

    Args:
        page_images: List of raw PNG bytes, one per page.

    Returns:
        List of ExtractedPage results, ordered by page number.
    """
    results: list[ExtractedPage] = []
    for page_num, img in enumerate(page_images, start=1):
        result = await extract_page_markdown(img, page_num)
        results.append(result)
    return results
