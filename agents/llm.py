"""LLM clients for the QA agents.

Design rule: the LLM *proposes*, deterministic code *verifies*. No agent acts on an LLM
answer without a check that does not depend on the LLM, and no agent changes anything
on its own – it writes drafts that a human reviews.

Backends (environment variable ``QA_AGENT_LLM``, default ``mock``):

- ``mock``   : offline, free, deterministic. Each agent supplies a rule-based responder.
               Used by the test suite and by CI.
- ``ollama`` : a local model through Ollama (https://ollama.com), no API key, no data
               leaves the machine. ``OLLAMA_URL`` (default http://localhost:11434) and
               ``QA_AGENT_MODEL`` (default llama3.1) can be set.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

import requests

MockResponder = Callable[[str, str], str]
DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_MODEL = "llama3.1"


@dataclass
class LLMCall:
    """One request/response pair, kept so a report can show what the model was asked."""

    system: str
    prompt: str
    response: str


class LLMClient(Protocol):
    name: str
    calls: list[LLMCall]

    def complete(self, system: str, prompt: str) -> str: ...


@dataclass
class MockLLM:
    """Offline stand-in for a real model, backed by a plain Python function."""

    responder: MockResponder
    name: str = "mock"
    calls: list[LLMCall] = field(default_factory=list)

    def complete(self, system: str, prompt: str) -> str:
        response = self.responder(system, prompt)
        self.calls.append(LLMCall(system, prompt, response))
        return response


@dataclass
class OllamaLLM:
    """Local model through the Ollama chat API, asked to answer in JSON."""

    model: str = DEFAULT_MODEL
    base_url: str = DEFAULT_OLLAMA_URL
    timeout_s: float = 120.0
    name: str = "ollama"
    calls: list[LLMCall] = field(default_factory=list)

    def complete(self, system: str, prompt: str) -> str:
        resp = requests.post(
            f"{self.base_url.rstrip('/')}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0},
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": prompt}],
            },
            timeout=self.timeout_s,
        )
        resp.raise_for_status()
        content = resp.json()["message"]["content"]
        self.calls.append(LLMCall(system, prompt, content))
        return content


def make_llm(mock_responder: MockResponder, backend: str | None = None) -> LLMClient:
    """Create the client selected by ``backend`` or the ``QA_AGENT_LLM`` environment variable."""
    backend = (backend or os.getenv("QA_AGENT_LLM", "mock")).lower()
    if backend == "mock":
        return MockLLM(mock_responder)
    if backend == "ollama":
        return OllamaLLM(model=os.getenv("QA_AGENT_MODEL", DEFAULT_MODEL),
                         base_url=os.getenv("OLLAMA_URL", DEFAULT_OLLAMA_URL))
    raise ValueError(f"unknown LLM backend '{backend}' (use mock or ollama)")
