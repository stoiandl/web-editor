"""Markdown fixer agent: cleans up raw OCR-extracted markdown via text LLM."""

from pathlib import Path

from pydantic_ai import Agent

from app.common.models import get_text_model
from app.common.prompts import load_prompts

_prompts = load_prompts(Path(__file__).parent / "prompts.yaml")

markdown_fixer_agent = Agent(
    model=get_text_model(),
    output_type=str,
    instructions=_prompts["system_prompt"],
)


async def fix_markdown(raw_markdown: str) -> str:
    """Send raw extracted markdown to the text LLM for cleanup.

    Args:
        raw_markdown: The raw markdown extracted by the vision LLM.

    Returns:
        Cleaned and reformatted markdown string.
    """
    user_prompt = _prompts["user_prompt"].format(document=raw_markdown)
    result = await markdown_fixer_agent.run(user_prompt)
    return result.output
