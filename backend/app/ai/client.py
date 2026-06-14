"""OpenAI client (JSON mode, retries)."""
import json
import logging
from typing import TypeVar, Type
from pydantic import BaseModel
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from openai import RateLimitError, APITimeoutError, APIConnectionError

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_client: AsyncOpenAI | None = None


def get_openai_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    return _client


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((RateLimitError, APITimeoutError, APIConnectionError)),
    reraise=True,
)
async def call_structured(
    system_prompt: str,
    user_prompt: str,
    response_schema: dict,
    temperature: float | None = None,
) -> dict:
    """Call OpenAI with JSON mode; returns a parsed dict."""
    client = get_openai_client()
    effective_temp = temperature if temperature is not None else settings.OPENAI_TEMPERATURE

    response = await client.chat.completions.create(
        model=settings.OPENAI_MODEL,
        temperature=effective_temp,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    raw = response.choices[0].message.content
    if not raw:
        raise ValueError("Empty response from OpenAI")

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse OpenAI JSON response: {raw[:500]}")
        raise ValueError(f"Invalid JSON in response: {e}") from e

    return parsed


async def call_and_parse(
    system_prompt: str,
    user_prompt: str,
    response_model: Type[T],
    response_schema: dict | None = None,
    temperature: float | None = None,
) -> T:
    """Like call_structured, validated to a Pydantic model."""
    raw = await call_structured(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        response_schema=response_schema or {},
        temperature=temperature,
    )

    try:
        return response_model.model_validate(raw)
    except Exception as e:
        logger.error(f"Response failed schema validation: {raw}")
        raise ValueError(f"Response validation failed: {e}") from e
