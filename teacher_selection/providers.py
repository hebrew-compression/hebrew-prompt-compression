"""One OpenAI-compatible chat client for every teacher (vLLM and DeepSeek)."""

from typing import Any

import openai
from teachers import Teacher

from hebrew_token_tax.llm import (
    LLMRequest,
    Reply,
    is_retryable_status,
    mentions_billing,
    require_key,
)


class ChatCompletionsProvider:
    """Chat Completions API of one teacher, at the server's default sampling settings."""

    pause_seconds = 0.0

    def __init__(self, teacher: Teacher) -> None:
        """Take the endpoint settings from `teacher`; no client is created yet."""
        self.teacher = teacher
        self.name = teacher.provider
        self.max_workers = teacher.max_workers
        self._client: openai.OpenAI | None = None
        self._model_reported = False

    def _get_client(self) -> openai.OpenAI:
        """Create the client on first use, so the spend guard runs before the key is needed."""
        if self._client is None:
            key_name = self.teacher.api_key_env
            self._client = openai.OpenAI(
                base_url=self.teacher.base_url,
                api_key=require_key(key_name) if key_name else "EMPTY",
                max_retries=0,
                timeout=self.teacher.timeout_seconds,
            )
        return self._client

    def generate(self, request: LLMRequest) -> Reply:
        """Send one prompt; a reply that did not end with "stop" is returned with an error."""
        options: dict[str, Any] = {}
        if self.teacher.reasoning_effort:
            options["reasoning_effort"] = self.teacher.reasoning_effort
        if self.teacher.send_max_tokens:
            options["max_tokens"] = request.max_output_tokens
        response = self._get_client().chat.completions.create(
            model=request.model,
            messages=[{"role": "user", "content": request.prompt}],
            extra_body=self.teacher.extra_body,
            **options,
        )
        if not self._model_reported:
            self._model_reported = True
            print(f"{self.name}: serving model {response.model}")
        choice, usage = response.choices[0], response.usage
        text = strip_spilled_thinking(choice.message.content or "")
        error = finish_error(choice.finish_reason)
        return Reply(text, usage.prompt_tokens, usage.completion_tokens, error)

    def is_retryable(self, error: Exception) -> bool:
        """True for 429, 5xx and connection errors."""
        return is_retryable_status(error, openai.APIStatusError, openai.APIConnectionError)

    def is_billing_error(self, error: Exception) -> bool:
        """True when the account is out of credit."""
        return mentions_billing(error, openai.APIStatusError)


def strip_spilled_thinking(text: str) -> str:
    """Keep only the text after the last </think>; unchanged when there is none.

    When a thinking cap is hit, DictaLM keeps reasoning in the answer and closes it
    with </think> (curl test, 13 Dec 2026).
    """
    if "</think>" in text:
        return text.rsplit("</think>", 1)[1].lstrip()
    return text


def finish_error(reason: str) -> str:
    """The Reply error for a finish reason; empty for a normal stop."""
    if reason == "stop":
        return ""
    # llm.py detects cut-off replies by the "max_tokens" marker.
    return "max_tokens (finish_reason=length)" if reason == "length" else f"finish_reason={reason}"