"""Chat client: any OpenAI-compatible API (vLLM, DeepSeek, OpenRouter, Ollama /v1).

Origin: original generate_batch.py line 506 (Message), lines 575-621 (Reply, ChatClient,
OpenAIChat), and lines 857-875 (build_llm).
Changes: grouped the chat message alias, client classes, and build_llm factory into one
module; logic unchanged.
"""

from __future__ import annotations

import argparse
import os
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

Message = dict[str, str]  # {"role": "system" | "user", "content": "..."}


@dataclass
class Reply:
    """The model's answer text, its reasoning (thinking mode only) and why it stopped."""
    text: str
    finish_reason: str | None = None  # "length" means the answer was cut off
    reasoning: str = ""  # Gemma's thinking, when --thinking is on and the server separates it


class ChatClient(Protocol):
    """Anything that can send chat messages and return a Reply (real server or test fake)."""
    def complete(self, messages: Sequence[Message], max_tokens: int | None) -> Reply:
        """Send the messages and return the model's reply."""
        ...


class OpenAIChat:
    """Calls an OpenAI-compatible chat endpoint with the `openai` library."""

    def __init__(self, *, base_url: str, api_key: str, model: str, temperature: float,
                 seed: int | None, timeout: float, json_mode: bool, thinking: bool = False) -> None:
        """Create the client for one server and model."""
        from openai import OpenAI

        self.client = OpenAI(base_url=base_url, api_key=api_key, timeout=timeout, max_retries=2)
        self.model, self.temperature, self.seed, self.json_mode = model, temperature, seed, json_mode
        self.thinking = thinking

    def complete(self, messages: Sequence[Message], max_tokens: int | None) -> Reply:
        """Call the chat endpoint once and return the reply text and finish reason."""
        extra: dict = {}
        if self.json_mode:
            extra["response_format"] = {"type": "json_object"}
        if self.seed is not None:
            extra["seed"] = self.seed
        if max_tokens is not None:
            extra["max_tokens"] = max_tokens
        if self.thinking:
            # Gemma 4 thinks only when asked; the server needs --reasoning-parser gemma4
            # to return the thinking separately from the answer.
            extra["extra_body"] = {"chat_template_kwargs": {"enable_thinking": True}}
        resp = self.client.chat.completions.create(
            model=self.model, messages=list(messages), temperature=self.temperature, **extra
        )
        choice = resp.choices[0]
        msg = choice.message
        reasoning = getattr(msg, "reasoning", None) or getattr(msg, "reasoning_content", None) or ""
        return Reply(text=msg.content or "", finish_reason=choice.finish_reason, reasoning=reasoning)


def build_llm(args: argparse.Namespace) -> ChatClient:
    """Any OpenAI-compatible server. For the local vLLM server no key is needed.
    For a hosted API, put the key in an environment variable (e.g. in .env, never
    in git) and pass its NAME with --api-key-env; the key is never printed."""
    api_key = "EMPTY"  # vLLM does not check it
    if args.api_key_env:
        api_key = os.environ.get(args.api_key_env, "")
        if not api_key:
            raise SystemExit(f"environment variable {args.api_key_env} is not set")
    return OpenAIChat(
        base_url=args.base_url,
        api_key=api_key,
        model=args.model,
        temperature=args.temperature,
        seed=args.seed,
        timeout=args.timeout,
        json_mode=args.json_mode,
        thinking=args.thinking,
    )
