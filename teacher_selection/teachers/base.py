"""The settings one teacher needs."""

from dataclasses import dataclass
from typing import Any

from config import KEEP_RATE

from hebrew_token_tax.llm import Price


@dataclass(frozen=True)
class Teacher:
    """One candidate teacher behind an OpenAI-compatible chat endpoint."""

    id: str
    provider: str
    base_url: str
    model: str
    reasoning: str
    extra_body: dict[str, Any]
    reasoning_effort: str | None
    api_key_env: str | None
    send_max_tokens: bool
    max_output_tokens: int
    max_workers: int
    timeout_seconds: float
    price: Price
    keep_rate: float = KEEP_RATE # if not initalzed the keep rate is 0.5 
    extra_rule: str = ""  # one rule inserted into the teacher prompt; empty = original sepc prompt unchanged