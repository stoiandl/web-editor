"""Grammar and spelling review agent using pydantic-ai."""

from pathlib import Path

from pydantic_ai import Agent

from app.common.models import get_text_model
from app.common.prompts import load_prompts
from app.models.schemas import GrammarReviewResult

_prompts = load_prompts(Path(__file__).parent / "prompts.yaml")

grammar_agent = Agent(
    model=get_text_model(),
    output_type=GrammarReviewResult,
    instructions=_prompts["system_prompt"],
)


async def run_grammar_review(document_markdown: str) -> GrammarReviewResult:
    """Run grammar/spelling review on the document.

    Args:
        document_markdown: The full document as markdown text.

    Returns:
        GrammarReviewResult with list of errors found.
    """
    user_prompt = _prompts["user_prompt"].format(document=document_markdown)
    result = await grammar_agent.run(user_prompt)
    return result.output
