"""Teacher registry, eval models, prices, budget caps and paths for teacher selection."""

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from hebrew_token_tax.llm import FREE, Price
from hebrew_token_tax.test3 import Role

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "feasibility_test" / "data" / "03"
SPEC_PATH = REPO_ROOT / "feasibility_test" / "notebooks" / "03_spec.md"
LANGUAGES = ("he", "en")
LANGUAGE_NAMES = {"he": "Hebrew", "en": "English"}
RESULTS_ROOT = REPO_ROOT / "teacher_selection" / "results"
CACHE_DIR = REPO_ROOT / "teacher_selection" / "data" / "cache"
FAKE = "fake"
FAKE_DIR = CACHE_DIR / FAKE

def results_path(language: str, fake: bool = False) -> Path:
    """Where one language's teacher outputs, eval answers and report live."""
    return (FAKE_DIR / "results" if fake else RESULTS_ROOT) / language

KEEP_RATE = 0.5
TRIAL_CASES = 3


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
    keep_rate: float = KEEP_RATE #if not initalzed the keep rate is 0.5 
    extra_rule: str = ""  # one rule inserted into the teacher prompt; empty = original sepc prompt unchanged


GEMMA_REGULAR = Teacher(
    id="gemma_regular",
    provider="vllm",
    base_url="http://127.0.0.1:8000/v1",
    model="google/gemma-4-31B-it",
    reasoning="off",
    extra_body={"chat_template_kwargs": {"enable_thinking": False}},
    reasoning_effort=None,
    api_key_env=None,
    send_max_tokens=False,
    max_output_tokens=10_000,
    max_workers=2,
    timeout_seconds=1800,
    price=FREE,
)
# `reasoning` must differ: it is the only field here that reaches the cache key.
GEMMA_THINKING = replace(
    GEMMA_REGULAR,
    id="gemma_thinking",
    reasoning="on",
    extra_body={"chat_template_kwargs": {"enable_thinking": True}},
)

GEMMA_THINK_4K = replace(
    GEMMA_THINKING,
    id="gemma_think_4k",
    reasoning="on-4k",
    extra_body={"chat_template_kwargs": {"enable_thinking": True}, "thinking_token_budget": 4096},
)



DEEPSEEK_V4_PRO = Teacher(
    id="deepseek_v4_pro",
    provider="deepseek",
    base_url="https://api.deepseek.com",
    model="deepseek-v4-pro",
    reasoning="high",
    extra_body={"thinking": {"type": "enabled"}},
    reasoning_effort="high",
    api_key_env="DEEPSEEK_API_KEY",
    send_max_tokens=True,
    max_output_tokens=32_000,  # [verify] DeepSeek's max output
    max_workers=4,
    timeout_seconds=900,
    price=Price(1.32, 3.96),  # peak price, checked 13 Dec 2026
)

DEEPSEEK_V4_PRO_NO_THINK = replace(
    DEEPSEEK_V4_PRO,
    id="deepseek_v4_pro_no_think",
    reasoning="off",
    extra_body={"thinking": {"type": "disabled"}},
    reasoning_effort=None,
)

DEEPSEEK_V4_PRO_THINK_LOW = replace(
    DEEPSEEK_V4_PRO,
    id="deepseek_v4_pro_think_low",
    reasoning="low",
    reasoning_effort="low",
)

DEEPSEEK_FLASH_NO_THINK = replace(
    DEEPSEEK_V4_PRO_NO_THINK,
    id="deepseek_flash_no_think",
    model="deepseek-flash",
    price=Price(0.30, 1.20),
)

DEEPSEEK_FLASH_THINK_LOW = replace(
    DEEPSEEK_V4_PRO_THINK_LOW,
    id="deepseek_flash_think_low",
    model="deepseek-flash",
    price=Price(0.30, 1.20),
)

DEEPSEEK_FLASH_THINK_HIGH = replace(
    DEEPSEEK_FLASH_THINK_LOW,
    id="deepseek_flash_think_high",
    reasoning="high",
    reasoning_effort="high",
    max_output_tokens=64_000,
)

DICTALM_THINKING = replace(
    GEMMA_REGULAR,
    id="dictalm_thinking",
    model="dicta-il/DictaLM-3.0-24B-Thinking",
    reasoning="on",
    extra_body={},   # drop Gemma's enable_thinking flag; DictaLM always thinks
)

DICTALM_THINK_4K = replace(
    DICTALM_THINKING,
    id="dictalm_think_4k",
    reasoning="on-4k",
    extra_body={"thinking_token_budget": 4096},
    max_workers=7,
)

DEEPSEEK_FLASH_THINK_HIGH_K54 = replace(
    DEEPSEEK_FLASH_THINK_HIGH,
    id="deepseek_flash_think_high_k54",
    keep_rate=0.54,
)


KEEP_CONTEXT_RULE = (
    "The shortened text must still make clear what each kept number, date or name refers to. "
    "Keep the words that say who did what and when (for example, keep 'the refund was approved' "
    "together with 'on 3 March', not 'on 3 March' alone). "
    "To make room, delete greetings, thanks, politeness, filler and anything already said earlier first."
)
DEEPSEEK_FLASH_THINK_HIGH_V2 = replace(
    DEEPSEEK_FLASH_THINK_HIGH,
    id="deepseek_flash_think_high_v2",
    extra_rule=KEEP_CONTEXT_RULE,
)

DEEPSEEK_FLASH_THINK_HIGH_V2_K40 = replace(
    DEEPSEEK_FLASH_THINK_HIGH_V2,
    id="deepseek_flash_think_high_v2_k40",
    keep_rate=0.4,
)


TEACHERS = {t.id: t for t in (GEMMA_REGULAR, GEMMA_THINKING, GEMMA_THINK_4K, DICTALM_THINKING, DICTALM_THINK_4K, DEEPSEEK_V4_PRO, DEEPSEEK_V4_PRO_NO_THINK, DEEPSEEK_V4_PRO_THINK_LOW, DEEPSEEK_FLASH_NO_THINK, DEEPSEEK_FLASH_THINK_LOW, DEEPSEEK_FLASH_THINK_HIGH,DEEPSEEK_FLASH_THINK_HIGH_K54,DEEPSEEK_FLASH_THINK_HIGH_V2,DEEPSEEK_FLASH_THINK_HIGH_V2_K40)}

CHATBOT = Role("openai", "gpt-6.1-terra", "low", 4000)
JUDGE = Role("anthropic", "claude-sonnet-5-5", "medium", 8000)
EVAL_PRICES = {"gpt-6.1-terra": Price(1.0, 5.0), "claude-sonnet-5-5": Price(2.0, 10.0)}

BUDGET_CAPS = {"openai": 3.0, "anthropic": 3.0, "deepseek": 12.0}

DEFAULT_OUTPUT_TOKENS = {
    "deepseek_v4_pro": 8000,
    "deepseek_v4_pro_no_think": 1500,
    "deepseek_v4_pro_think_low": 5000,
    "deepseek_flash_no_think": 1500,
    "deepseek_flash_think_low": 5000,
    "deepseek_flash_think_high": 30000,
    "deepseek_flash_think_high_k54": 30000,
    "deepseek_flash_think_high_v2": 30000,
    "deepseek_flash_think_high_v2_k40": 40000,
    "chatbot": 800,
    "judge": 1500,
}

# The README's decision rule, in percent; set before running.
ACCURACY_BAR = 92
SAVINGS_BAR = 40
SAVINGS_BORDERLINE = 2
MAX_FAILED = 2
ORIGINAL_RANGE = (92, 98)
RELATIVE_MAX_DROP = 3
