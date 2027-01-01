"""Context budget: request + answer must fit the server's max-model-len.

Origin: original generate_batch.py line 507 (TokenCounter) and lines 515-567
(ContextBudgetError, Budget, vllm_token_counter).
Changes: moved verbatim; Message (line 506) moved to llm/client.py and make_messages
(lines 510-512) moved to llm/prompt_builder.py; logic unchanged.
"""

from __future__ import annotations

import json
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from batchgen.llm.client import Message

TokenCounter = Callable[[Sequence[Message]], int]


class ContextBudgetError(RuntimeError):
    """The request leaves too little room for the answer. Raised before calling the model."""


@dataclass
class Budget:
    """Token limits used to size each answer so request + answer fit the server."""
    max_model_len: int = 12288  # must match the server's --max-model-len
    max_tokens: int = 8000  # upper limit for one answer
    min_tokens_per_case: int = 1000  # stop if the answer room is below this x cases
    safety: int = 64

    def answer_tokens(self, prompt_tokens: int, n_cases: int) -> int:
        """Max tokens for the answer; raises ContextBudgetError if too little room is left."""
        room = self.max_model_len - prompt_tokens - self.safety
        need = self.min_tokens_per_case * n_cases
        if room < need:
            raise ContextBudgetError(
                f"the request is {prompt_tokens} tokens, leaving {room} for the answer, "
                f"but {n_cases} cases need about {need}. The earlier-cases list has grown too long "
                f"for max-model-len {self.max_model_len}: lower --chunk-size, shorten the list, "
                "or raise the server's --max-model-len. Nothing was sent; the run can resume."
            )
        return min(self.max_tokens, room)


def vllm_token_counter(base_url: str, model: str) -> tuple[TokenCounter, int | None]:
    """Count tokens with vLLM's /tokenize endpoint (chat template included).

    Returns the counter and the server's max_model_len if the server reports it.
    Raises urllib.error.HTTPError 404 on servers without /tokenize (hosted APIs).
    """
    server = base_url.removesuffix("/").removesuffix("/v1")

    def post(messages: Sequence[Message]) -> dict:
        """Send messages to /tokenize and return the server's JSON reply."""
        body = json.dumps(
            {"model": model, "messages": list(messages), "add_generation_prompt": True}
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{server}/tokenize", data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))

    probe = post([{"role": "user", "content": "שלום"}])
    server_max = probe.get("max_model_len")

    def count(messages: Sequence[Message]) -> int:
        """Number of tokens the messages take, chat template included."""
        return int(post(messages)["count"])

    return count, int(server_max) if server_max else None
