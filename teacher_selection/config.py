"""Settings for teacher selection: paths, languages, eval models, prices, budget caps and bars."""

from pathlib import Path

from hebrew_token_tax.llm import Price
from hebrew_token_tax.test3 import Role

# Paths
REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "feasibility_test" / "data" / "03"
SPEC_PATH = REPO_ROOT / "feasibility_test" / "notebooks" / "03_spec.md"
RESULTS_ROOT = REPO_ROOT / "teacher_selection" / "results"
CACHE_DIR = REPO_ROOT / "teacher_selection" / "data" / "cache"
FAKE = "fake"
FAKE_DIR = CACHE_DIR / FAKE


# Run settings
LANGUAGES = ("he", "en")
LANGUAGE_NAMES = {"he": "Hebrew", "en": "English"}
KEEP_RATE = 0.5
TRIAL_CASES = 3

# Eval models
CHATBOT = Role("openai", "gpt-6.1-terra", "low", 4000)
JUDGE = Role("anthropic", "claude-sonnet-5-5", "medium", 8000)

# Spending: eval prices (USD per 1M tokens), caps (USD per provider), expected output tokens per call
EVAL_PRICES = {"gpt-6.1-terra": Price(1.0, 5.0), "claude-sonnet-5-5": Price(2.0, 10.0)}
BUDGET_CAPS = {"openai": 3.0, "anthropic": 3.0, "deepseek": 15.0}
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


def results_path(language: str, fake: bool = False) -> Path:
    """Where one language's teacher outputs, eval answers and report live."""
    return (FAKE_DIR / "results" if fake else RESULTS_ROOT) / language