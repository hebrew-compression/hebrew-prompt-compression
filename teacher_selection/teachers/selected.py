"""The teachers we are using."""

from dataclasses import replace

from .archived import DEEPSEEK_FLASH_THINK_HIGH

KEEP_CONTEXT_RULE = (
    "The shortened text must still make clear what each kept number, date or name refers to. "
    "Keep the words that say who did what and when (for example, keep 'the refund was approved' "
    "together with 'on 3 March', not 'on 3 March' alone). "
    "To make room, delete greetings, thanks, politeness, filler and anything already said earlier first."
)

# Built on the archived Flash high teacher: don't change that one while these are in use.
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

SELECTED = (DEEPSEEK_FLASH_THINK_HIGH_V2, DEEPSEEK_FLASH_THINK_HIGH_V2_K40)