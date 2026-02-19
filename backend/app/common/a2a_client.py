"""A2A client — calls review agents via the Agent-to-Agent protocol."""

import asyncio
import base64
import logging
import uuid
from typing import TypeVar

from fasta2a.client import A2AClient
from fasta2a.schema import Message
from pydantic import BaseModel

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

POLL_INTERVAL = 0.5  # seconds
MAX_POLL_TIME = 300  # 5 minutes


async def _poll_until_done(client: A2AClient, task_id: str) -> dict:
    """Poll a task until it reaches a terminal state."""
    elapsed = 0.0
    while True:
        await asyncio.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL
        if elapsed > MAX_POLL_TIME:
            raise TimeoutError(f"Agent did not complete within {MAX_POLL_TIME}s")

        response = await client.get_task(task_id)
        result = response.get("result")
        if not result:
            error = response.get("error", {})
            raise RuntimeError(f"A2A get_task error: {error}")

        state = result["status"]["state"]
        if state in ("completed", "failed", "canceled"):
            return result


def _parse_structured_output(task: dict, result_type: type[T]) -> T:
    """Extract and parse a Pydantic model from the task's artifacts."""
    artifacts = task.get("artifacts", [])
    for artifact in artifacts:
        for part in artifact.get("parts", []):
            if part["kind"] == "data":
                return result_type.model_validate(part["data"]["result"])
            if part["kind"] == "text":
                return result_type.model_validate_json(part["text"])
    raise RuntimeError("No parseable output in A2A response artifacts")


def _parse_text_output(task: dict) -> str:
    """Extract plain text output from the task's artifacts."""
    artifacts = task.get("artifacts", [])
    for artifact in artifacts:
        for part in artifact.get("parts", []):
            if part["kind"] == "text":
                return part["text"]
    raise RuntimeError("No text output in A2A response artifacts")


async def call_text_agent(
    base_url: str,
    document_markdown: str,
    result_type: type[T],
) -> T:
    """Send document text to an A2A review agent and return a parsed result.

    Args:
        base_url: Full URL of the A2A agent (e.g. http://agents:9000/grammar).
        document_markdown: The document content to review.
        result_type: Pydantic model class to parse the result into.

    Returns:
        Parsed result of the given type.
    """
    client = A2AClient(base_url=base_url)

    message: Message = {
        "role": "user",
        "parts": [{"kind": "text", "text": document_markdown}],
        "kind": "message",
        "message_id": str(uuid.uuid4()),
    }

    logger.info("Sending message to A2A agent at %s", base_url)
    response = await client.send_message(message)
    result = response.get("result")
    if not result:
        error = response.get("error", {})
        raise RuntimeError(f"A2A send_message error: {error}")

    task_id = result["id"]
    state = result["status"]["state"]
    logger.debug("Task %s created (state=%s)", task_id, state)

    if state not in ("completed", "failed", "canceled"):
        result = await _poll_until_done(client, task_id)
        state = result["status"]["state"]

    if state == "failed":
        msg = result["status"].get("message", "unknown error")
        raise RuntimeError(f"A2A agent task failed: {msg}")

    return _parse_structured_output(result, result_type)


async def call_text_agent_str(
    base_url: str,
    text: str,
) -> str:
    """Send text to an A2A agent and return a plain string result.

    Args:
        base_url: Full URL of the A2A agent.
        text: The text to send.

    Returns:
        Plain text output from the agent.
    """
    client = A2AClient(base_url=base_url)

    message: Message = {
        "role": "user",
        "parts": [{"kind": "text", "text": text}],
        "kind": "message",
        "message_id": str(uuid.uuid4()),
    }

    logger.info("Sending text to A2A agent at %s", base_url)
    response = await client.send_message(message)
    result = response.get("result")
    if not result:
        error = response.get("error", {})
        raise RuntimeError(f"A2A send_message error: {error}")

    task_id = result["id"]
    state = result["status"]["state"]

    if state not in ("completed", "failed", "canceled"):
        result = await _poll_until_done(client, task_id)
        state = result["status"]["state"]

    if state == "failed":
        raise RuntimeError("A2A text agent task failed")

    return _parse_text_output(result)


async def call_vision_agent(
    base_url: str,
    image_bytes: bytes,
    prompt: str,
) -> str:
    """Send an image to a vision A2A agent and return the extracted text.

    Args:
        base_url: Full URL of the A2A agent (e.g. http://agents:9000/extractor).
        image_bytes: Raw PNG bytes of the page image.
        prompt: Text prompt to send alongside the image.

    Returns:
        Extracted text/markdown from the vision agent.
    """
    client = A2AClient(base_url=base_url)

    message: Message = {
        "role": "user",
        "parts": [
            {"kind": "text", "text": prompt},
            {
                "kind": "file",
                "file": {
                    "bytes": base64.b64encode(image_bytes).decode(),
                    "mime_type": "image/png",
                },
            },
        ],
        "kind": "message",
        "message_id": str(uuid.uuid4()),
    }

    logger.info("Sending image to vision A2A agent at %s", base_url)
    response = await client.send_message(message)
    result = response.get("result")
    if not result:
        error = response.get("error", {})
        raise RuntimeError(f"A2A send_message error: {error}")

    task_id = result["id"]
    state = result["status"]["state"]

    if state not in ("completed", "failed", "canceled"):
        result = await _poll_until_done(client, task_id)
        state = result["status"]["state"]

    if state == "failed":
        raise RuntimeError("Vision A2A agent task failed")

    return _parse_text_output(result)
