"""A2A agents service — exposes all review agents via the Agent-to-Agent protocol.

Run with:
    uvicorn app.agents.a2a_app:app --host 0.0.0.0 --port 9000
"""

import logging
from contextlib import AsyncExitStack, asynccontextmanager

from starlette.applications import Starlette
from starlette.routing import Mount

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

logger = logging.getLogger(__name__)


def create_a2a_app() -> Starlette:
    """Create the A2A ASGI application with all review and extraction agents."""
    from app.agents.consistency.agent import consistency_agent
    from app.agents.grammar.agent import grammar_agent
    from app.agents.markdown_fixer.agent import markdown_fixer_agent
    from app.agents.page_extractor.agent import page_extractor_agent
    from app.agents.style.agent import style_agent

    grammar_a2a = grammar_agent.to_a2a(
        name="Grammar Review Agent",
        url="http://localhost:9000/grammar",
        description="Reviews documents for grammar and spelling errors.",
    )
    style_a2a = style_agent.to_a2a(
        name="Style Review Agent",
        url="http://localhost:9000/style",
        description="Reviews documents for style and clarity issues.",
    )
    consistency_a2a = consistency_agent.to_a2a(
        name="Consistency Review Agent",
        url="http://localhost:9000/consistency",
        description="Reviews documents for consistency issues.",
    )
    extractor_a2a = page_extractor_agent.to_a2a(
        name="Page Extractor",
        url="http://localhost:9000/extractor",
        description="Extracts markdown content from document page images.",
    )
    fixer_a2a = markdown_fixer_agent.to_a2a(
        name="Markdown Fixer",
        url="http://localhost:9000/markdown_fixer",
        description="Cleans up and reformats raw OCR-extracted markdown.",
    )

    sub_apps = [grammar_a2a, style_a2a, consistency_a2a, extractor_a2a, fixer_a2a]

    @asynccontextmanager
    async def lifespan(app: Starlette):
        """Start all A2A sub-app lifespans (workers, brokers, etc.)."""
        async with AsyncExitStack() as stack:
            for sub in sub_apps:
                ctx = sub.router.lifespan_context(sub)
                await stack.enter_async_context(ctx)
            logger.info("All A2A agent workers started")
            yield
        logger.info("All A2A agent workers stopped")

    a2a_app = Starlette(
        routes=[
            Mount("/grammar", grammar_a2a),
            Mount("/style", style_a2a),
            Mount("/consistency", consistency_a2a),
            Mount("/extractor", extractor_a2a),
            Mount("/markdown_fixer", fixer_a2a),
        ],
        lifespan=lifespan,
    )
    logger.info("A2A agents service ready — grammar, style, consistency, extractor, markdown_fixer")
    return a2a_app


app = create_a2a_app()
