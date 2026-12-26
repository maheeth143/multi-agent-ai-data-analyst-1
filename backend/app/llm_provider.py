"""Typed structured responses for mock-first orchestration."""

from collections.abc import Mapping
from typing import Protocol

from pydantic import BaseModel


class LLMProvider(Protocol):
    def generate_structured[ResponseT: BaseModel](
        self, prompt: str, response_model: type[ResponseT]
    ) -> ResponseT:
        """Return a response validated against the requested model."""
        ...


class MockLLMProvider:
    """Replay fixture JSON by exact prompt, with no mutable call history."""

    def __init__(self, responses: Mapping[str, str]) -> None:
        self._responses = dict(responses)

    def generate_structured[ResponseT: BaseModel](
        self, prompt: str, response_model: type[ResponseT]
    ) -> ResponseT:
        try:
            response = self._responses[prompt]
        except KeyError:
            raise LookupError("no mock response configured for the supplied prompt") from None
        return response_model.model_validate_json(response, strict=True)
