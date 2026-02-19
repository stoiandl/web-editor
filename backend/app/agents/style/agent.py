"""Style and clarity review agent using pydantic-ai."""

from pathlib import Path

from pydantic_ai import Agent

from app.common.models import get_text_model
from app.common.prompts import load_prompts
from app.models.schemas import StyleReviewResult

_prompts = load_prompts(Path(__file__).parent / "prompts.yaml")

style_agent = Agent(
    model=get_text_model(),
    output_type=StyleReviewResult,
    instructions=_prompts["system_prompt"],
)


async def run_style_review(document_markdown: str) -> StyleReviewResult:
    """Run style/clarity review on the document.

    Args:
        document_markdown: The full document as markdown text.

    Returns:
        StyleReviewResult with list of issues found.
    """
    user_prompt = _prompts["user_prompt"].format(document=document_markdown)
    result = await style_agent.run(user_prompt)
    return result.output
