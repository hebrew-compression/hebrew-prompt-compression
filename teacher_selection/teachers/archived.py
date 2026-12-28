"""Teachers we tested and are not using, kept so their results can be reproduced."""

from dataclasses import replace

from hebrew_token_tax.llm import FREE, Price

from .base import Teacher

# Gemma (local, on the college VM)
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

# DictaLM (local, on the college VM)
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



# DeepSeek V4-Pro (API)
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


# DeepSeek V4.1-Flash (API)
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


DEEPSEEK_FLASH_THINK_HIGH_K54 = replace(
    DEEPSEEK_FLASH_THINK_HIGH,
    id="deepseek_flash_think_high_k54",
    keep_rate=0.54,
)


ARCHIVED = (
    GEMMA_REGULAR,
    GEMMA_THINKING,
    GEMMA_THINK_4K,
    DICTALM_THINKING,
    DICTALM_THINK_4K,
    DEEPSEEK_V4_PRO,
    DEEPSEEK_V4_PRO_NO_THINK,
    DEEPSEEK_V4_PRO_THINK_LOW,
    DEEPSEEK_FLASH_NO_THINK,
    DEEPSEEK_FLASH_THINK_LOW,
    DEEPSEEK_FLASH_THINK_HIGH,
    DEEPSEEK_FLASH_THINK_HIGH_K54,
)