"""Asynchronous access to a locally served Ollama language model."""

from __future__ import annotations

import asyncio
import inspect
import math
from collections.abc import Mapping, Sequence


class OllamaClient:
    """Send chat prompts to a configurable Ollama model."""

    def __init__(self, host: str, model: str, timeout: float = 300.0) -> None:
        from ollama import AsyncClient

        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Ollama timeout must be a positive finite number.")
        self._client = AsyncClient(host=host, timeout=timeout)
        self.model = model
        self.timeout = timeout

    async def __aenter__(self) -> OllamaClient:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Close the transport through the public API when available.

        Older Ollama client releases do not provide a public close method.
        Avoid depending on the package's private internals in that case.
        """
        for name in ("close", "aclose"):
            method = getattr(self._client, name, None)
            if callable(method):
                result = method()
                if inspect.isawaitable(result):
                    await result
                return

    async def chat(self, messages: Sequence[Mapping[str, str]]) -> str:
        """Request a zero-temperature completion within the configured timeout."""
        # The HTTP client has its own I/O timeouts. Bound the total request
        # duration too, including the time spent waiting for model generation.
        async with asyncio.timeout(self.timeout):
            response = await self._client.chat(
                model=self.model,
                messages=[dict(message) for message in messages],
                options={"temperature": 0},
            )
        return response["message"]["content"]
