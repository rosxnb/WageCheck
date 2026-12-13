"""One small client for free, OpenAI-compatible APIs."""

import json
import logging
import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

log = logging.getLogger(__name__)

ATTEMPTS = 5
LONGEST_WAIT = 65  # seconds: rides out a per-minute limit, but not a daily quota


@dataclass(frozen=True)
class Provider:
    url: str
    key_variable: str
    model: str


PROVIDERS = {
    "groq": Provider(
        "https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "openai/gpt-oss-120b"
    ),
    "gemini": Provider(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "GEMINI_API_KEY",
        "gemini-3.1-flash-lite",
    ),
}


class LLMError(Exception):
    """The model could not give a usable answer."""


class LLMNotConfigured(LLMError):
    pass


class LLMQuotaExceeded(LLMError):
    pass


class LLM(Protocol):
    name: str

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]: ...


class LLMClient:
    def __init__(
        self,
        provider: str | None = None,
        model: str | None = None,
        http: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        chosen = provider or os.environ.get("WAGECHECK_LLM") or "groq"
        if chosen not in PROVIDERS:
            raise LLMNotConfigured(f"WAGECHECK_LLM must be one of {sorted(PROVIDERS)}")
        self._provider = PROVIDERS[chosen]
        self._model = model or self._provider.model
        key = os.environ.get(self._provider.key_variable)
        if not key:
            raise LLMNotConfigured(f"Set {self._provider.key_variable} to use {chosen}")
        self._headers = {"Authorization": f"Bearer {key}"}
        self._http = http or httpx.Client(timeout=90)
        self._sleep = sleep
        self.name = f"{chosen}/{self._model}"

    def complete_json(self, system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]:
        body = {
            "model": self._model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            },
        }
        response = self._post(body)
        try:
            answer = json.loads(response.json()["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise LLMError(f"{self.name} did not return the requested JSON") from error
        if not isinstance(answer, dict):
            raise LLMError(f"{self.name} did not return a JSON object")
        return answer

    def _post(self, body: dict[str, Any]) -> httpx.Response:
        problem = "no attempt was made"
        for attempt in range(ATTEMPTS):
            wait = min(2.0**attempt, LONGEST_WAIT)
            try:
                response = self._http.post(self._provider.url, headers=self._headers, json=body)
            except httpx.TransportError as error:
                problem = type(error).__name__
            else:
                if response.status_code == 200:
                    return response
                problem = f"HTTP {response.status_code}"
                if response.status_code == 429:
                    wait = _retry_after(response, wait)
                    if wait > LONGEST_WAIT:
                        raise LLMQuotaExceeded(f"{self.name} is out of quota for {wait:.0f}s")
                elif response.status_code < 500:
                    # The body can explain a bad request. It never contains the key.
                    raise LLMError(f"{self.name}: {problem}: {response.text[:300]}")
            if attempt < ATTEMPTS - 1:
                log.warning("%s: %s, retrying in %.0fs", self.name, problem, wait)
                self._sleep(wait)
        kind = LLMQuotaExceeded if problem == "HTTP 429" else LLMError
        raise kind(f"{self.name} failed {ATTEMPTS} times, last with {problem}")


def _retry_after(response: httpx.Response, default: float) -> float:
    """Groq sends a header. Gemini puts the wait in the error body, as "41s"."""
    if header := response.headers.get("retry-after"):
        match = re.fullmatch(r"[\d.]+", header)
    else:
        match = re.search(r'"retryDelay":\s*"([\d.]+)s"', response.text)
    if match is None:
        return default
    return float(match.group(match.lastindex or 0)) + 1  # the figure is rounded down
