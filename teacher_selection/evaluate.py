"""Eval stage: Test 3's chatbot and judge on every teacher's compressions, plus the report."""

import argparse
import json
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from config import (
    ACCURACY_BAR,
    BUDGET_CAPS,
    CACHE_DIR,
    CHATBOT,
    DATA_DIR,
    DEFAULT_OUTPUT_TOKENS,
    EVAL_PRICES,
    FAKE,
    FAKE_DIR,
    JUDGE,
    KEEP_RATE,
    LANGUAGE_NAMES,
    LANGUAGES,
    MAX_FAILED,
    ORIGINAL_RANGE,
    RELATIVE_MAX_DROP,
    REPO_ROOT,
    SAVINGS_BAR,
    SAVINGS_BORDERLINE,
    SPEC_PATH,
    TRIAL_CASES,
    results_path,
)
from dotenv import load_dotenv
from matplotlib.figure import Figure
from teachers import TEACHERS

from hebrew_token_tax.llm import (
    AnthropicProvider,
    FakeProvider,
    LLMClient,
    LLMRequest,
    OpenAIProvider,
    guard_spend,
)
from hebrew_token_tax.test3 import (
    QUESTION_TYPES,
    JsonStore,
    Method,
    Role,
    answer_jobs,
    answer_requests,
    context,
    fake_reply,
    judge_jobs,
    judge_requests,
    load_cases,
    load_prompts,
    markdown_table,
    question_type_table,
    record_key,
    resolve_roles,
    run_answers,
    run_judge,
    score_rows,
    summarize,
)

ORIGINAL_NAME = "original"
TEST3_SUMMARY = REPO_ROOT / "feasibility_test" / "results" / "03_summary.csv"
TEST3_METHODS = {
    "original": "original",
    "teacher_sol": "Sol",
    "teacher_opus": "Opus",
    "llmlingua2_large": "LLMLingua-2",
    "translate+llmlingua2_large": "Translate+LLMLingua-2",
}
TODAY, TEST3 = "today", "Test 3"
NOT_APPLICABLE = "-"
CORRECT_FACTS_PNG = "correct_facts.png"
SAVED_CORRECT_PNG = "saved_vs_correct.png"
BLUE, ORANGE, GREEN, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
GRAY, INK = "#666666", "#191919"
DOT_STYLES = {
    TODAY: (("o", GRAY), ("s", BLUE), ("^", ORANGE), ("D", GREEN), ("v", VIOLET)),
    TEST3: (("o", INK), ("P", INK), ("X", INK), ("h", INK), ("*", INK)),
}
BAR_WIDTH = 0.38


@dataclass(frozen=True)
class EvalInputs:
    """What the answer and judge stages share."""

    roles: dict[str, Role]
    prompts: dict[str, str]
    cases: dict[str, list[dict[str, Any]]]
    methods: list[Method]
    compressions: JsonStore

    @property
    def trial_cases(self) -> dict[str, list[dict[str, Any]]]:
        """The cases a full paid run must have evaluated before."""
        return {language: cases[:TRIAL_CASES] for language, cases in self.cases.items()}


def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--teachers", nargs="+", choices=TEACHERS, help="default: all with a compressions.json"
    )
    parser.add_argument("--lang", choices=LANGUAGES, required=True)
    parser.add_argument("--limit", type=int, help="only the first N cases (default: all)")
    parser.add_argument("--fake", action="store_true", help="offline replies, separate cache")
    parser.add_argument("--confirm-spend", action="store_true", help="allow paid calls")
    return parser.parse_args()


def find_teachers(results_dir: Path) -> list[str]:
    """Every teacher that has a compressions.json; exits if there is none."""
    found = [name for name in TEACHERS if (results_dir / name / "compressions.json").exists()]
    if not found:
        sys.exit(f"no compressions.json under {results_dir}; run compress.py first")
    return found


def load_compressions(
    results_dir: Path, language: str, teachers: Sequence[str], cases: list[dict[str, Any]]
) -> JsonStore:
    """The original texts plus every teacher's compressions; exits if a case is missing."""
    originals = JsonStore(None)
    original = Method(language, ORIGINAL_NAME, None)
    for case in cases:
        record = {"text": context(case), "latency_ms": 0.0, "teacher_failed": False, "attempts": 0}
        originals.set(record_key(case, original), record)
    stores = []
    for teacher in teachers:
        path = results_dir / teacher / "compressions.json"
        if not path.exists():
            sys.exit(f"{teacher}: no compressions.json at {path}; run compress.py first")
        store = JsonStore(path)
        method = Method(language, teacher, TEACHERS[teacher].keep_rate)
        # A teacher stage that stopped early leaves a partial file, which score_rows would accept.
        missing = sum(record_key(case, method) not in store for case in cases)
        if missing:
            sys.exit(
                f"{teacher}: {missing} of {len(cases)} cases missing from {path}; "
                "run compress.py first"
            )
        stores.append(store)
    return JsonStore.combined(originals, *stores)


def load_teacher_stats(results_dir: Path, teachers: Sequence[str]) -> pd.DataFrame:
    """Cut-offs, time and output tokens per teacher, from its compress_summary.json."""
    columns = ("cut_offs", "minutes_per_case", "output_tokens_per_call")
    stats = {ORIGINAL_NAME: dict.fromkeys(columns, NOT_APPLICABLE)}
    for teacher in teachers:
        path = results_dir / teacher / "compress_summary.json"
        if not path.exists():
            sys.exit(f"{teacher}: no compress_summary.json at {path}; copy it from the VM")
        summary = json.loads(path.read_text(encoding="utf-8"))
        usage = summary["usage"][0]
        values = (usage["cut_off"], summary["minutes_per_case"], usage["mean_output_tokens"])
        stats[teacher] = dict(zip(columns, values, strict=True))
    return pd.DataFrame.from_dict(stats, orient="index")


def build_client(fake: bool) -> LLMClient:
    """The cached chatbot and judge client; fake replies go to their own cache."""
    if fake:
        return LLMClient(FAKE_DIR / "llm", {FAKE: FakeProvider(fake_reply)}, {})
    providers = {"openai": OpenAIProvider(), "anthropic": AnthropicProvider()}
    return LLMClient(CACHE_DIR / "llm", providers, EVAL_PRICES, BUDGET_CAPS)


def check_spend(
    client: LLMClient,
    stage: str,
    requests: Sequence[LLMRequest],
    trial_requests: Sequence[LLMRequest],
    args: argparse.Namespace,
) -> None:
    """Stop unless the spend is confirmed and a full run was preceded by the trial cases."""
    estimate = client.estimate(requests, DEFAULT_OUTPUT_TOKENS)
    guard_spend(client, estimate, args.confirm_spend, stage)
    is_full_paid_run = args.limit is None and not args.fake
    if is_full_paid_run and not all(client.is_cached(request) for request in trial_requests):
        sys.exit(f"run --limit {TRIAL_CASES} first")


def answer_stage(
    client: LLMClient, inputs: EvalInputs, answers: JsonStore, args: argparse.Namespace
) -> None:
    """Ask the chatbot about every compression that has no answers yet."""
    roles, prompts, compressions = inputs.roles, inputs.prompts, inputs.compressions
    jobs = answer_jobs(inputs.cases, inputs.methods, compressions, answers, prompts)
    trial_jobs = answer_jobs(
        inputs.trial_cases, inputs.methods, compressions, JsonStore(None), prompts
    )
    requests = answer_requests(roles, prompts, jobs, compressions)
    trial_requests = answer_requests(roles, prompts, trial_jobs, compressions)
    check_spend(client, "answers", requests, trial_requests, args)
    run_answers(client, roles, prompts, jobs, compressions, answers)


def judge_stage(
    client: LLMClient,
    inputs: EvalInputs,
    answers: JsonStore,
    judgements: JsonStore,
    args: argparse.Namespace,
) -> None:
    """Judge every answer set that has no judgement yet."""
    roles, prompts = inputs.roles, inputs.prompts
    jobs = judge_jobs(inputs.cases, inputs.methods, answers, judgements, prompts)
    trial_jobs = judge_jobs(inputs.trial_cases, inputs.methods, answers, JsonStore(None), prompts)
    requests = judge_requests(roles, prompts, jobs, answers)
    trial_requests = judge_requests(roles, prompts, trial_jobs, answers)
    check_spend(client, "judge", requests, trial_requests, args)
    run_judge(client, roles, prompts, jobs, answers, judgements)


def method_numbers(rows: pd.DataFrame, teacher_stats: pd.DataFrame) -> pd.DataFrame:
    """One row per method: savings and failures over all cases, quality over successful ones."""
    successful = rows[rows["teacher_failed"] == 0]
    quality = summarize(successful).set_index("method")
    numbers = summarize(rows).set_index("method")
    quality_columns = ["accuracy_pct", "accuracy_drop", "facts_kept_pct",
                       *[f"q{i + 1}_accuracy_pct" for i in range(len(QUESTION_TYPES))]]
    numbers[quality_columns] = quality[quality_columns]
    # accuracy_drop is original minus method on the same cases, so this recovers the original.
    numbers["original_correct_pct"] = numbers["accuracy_pct"] + numbers["accuracy_drop"]
    numbers["length_misses"] = rows.groupby("method")["length_miss"].sum()
    numbers["mean_actual_keep"] = successful.groupby("method")["actual_keep"].mean()
    return numbers.join(teacher_stats).reset_index().assign(run=TODAY)


def test3_numbers(language: str) -> pd.DataFrame:
    """Test 3's rows for one language at the same keep rate, in method_numbers' columns."""
    summary = pd.read_csv(TEST3_SUMMARY)
    chosen = summary[
        (summary["language"] == language)
        & summary["method"].isin(TEST3_METHODS)
        & (summary["rate"].isna() | (summary["rate"] == KEEP_RATE))
    ]
    return chosen.assign(
        method=chosen["method"].map(TEST3_METHODS),
        run=TEST3,
        original_correct_pct=NOT_APPLICABLE,
        cut_offs=NOT_APPLICABLE,
        minutes_per_case=NOT_APPLICABLE,
    )


def results_table(comparison: pd.DataFrame) -> pd.DataFrame:
    """The report's main table with readable column names."""
    columns = {
        "method": "method",
        "run": "run",
        "savings_pct": "saved %",
        "accuracy_pct": "correct %",
        "accuracy_drop": "drop vs own original",
        "original_correct_pct": "original correct % (same cases)",
        "facts_kept_pct": "facts kept %",
        "teacher_failures": "failed",
        "cut_offs": "cut-off calls",
        "minutes_per_case": "min/case",
    }
    # + 0.0 turns a rounded -0.0 into 0.0.
    table = comparison.assign(accuracy_drop=comparison["accuracy_drop"].round(1) + 0.0)
    return table[[*columns]].rename(columns=columns)


def accuracy_bar(original_correct: float) -> tuple[float, str]:
    """The accuracy bar that applies today, and one line saying why."""
    low, high = ORIGINAL_RANGE
    is_absolute = low <= original_correct <= high
    bar = ACCURACY_BAR if is_absolute else original_correct - RELATIVE_MAX_DROP
    kind = "absolute" if is_absolute else f"relative: original − {RELATIVE_MAX_DROP}"
    position = "inside" if is_absolute else "outside"
    return bar, (
        f"Accuracy bar: {bar:.1f}% ({kind}), because today's original scored "
        f"{original_correct:.1f}%, {position} {low}–{high}%."
    )


def rule_check(numbers: pd.DataFrame, bar: float) -> pd.DataFrame:
    """Pass or fail per teacher and rule; no overall verdict."""
    teachers = numbers[numbers["method"] != ORIGINAL_NAME]
    marks = {True: "✓", False: "✗"}
    saved = (teachers["savings_pct"] >= SAVINGS_BAR).map(marks)
    is_borderline = (teachers["savings_pct"] - SAVINGS_BAR).abs() <= SAVINGS_BORDERLINE
    note = " borderline: recount with a second tokenizer"
    return pd.DataFrame(
        {
            "teacher": teachers["method"],
            "correct ≥ bar": (teachers["accuracy_pct"] >= bar).map(marks),
            f"saved ≥ {SAVINGS_BAR}%": saved.where(~is_borderline, saved + note),
            f"failed ≤ {MAX_FAILED}": (teachers["teacher_failures"] <= MAX_FAILED).map(marks),
        }
    )


def chart_labels(comparison: pd.DataFrame) -> list[str]:
    """Method names for the charts; Test 3 rows say so."""
    return [
        f"{row.method} ({TEST3})" if row.run == TEST3 else row.method
        for row in comparison.itertuples()
    ]


def plot_correct_facts(comparison: pd.DataFrame, path: Path) -> None:
    """Grouped bars per method: correct % and facts kept %; Test 3 bars are hatched."""
    fig = Figure(figsize=(2 + 1.7 * len(comparison), 5), layout="constrained")
    ax = fig.subplots()
    hatches = ["//" if run == TEST3 else "" for run in comparison["run"]]
    series = (("accuracy_pct", "Correct %", BLUE), ("facts_kept_pct", "Facts kept %", ORANGE))
    for index, (column, label, color) in enumerate(series):
        positions = [x + (index - 0.5) * BAR_WIDTH for x in range(len(comparison))]
        bars = ax.bar(
            positions, comparison[column], BAR_WIDTH, label=label, color=color,
            edgecolor="white", hatch=hatches,
        )
        ax.bar_label(bars, fmt="%.1f", fontsize=12, padding=2)
    ticks = [label.replace(" (", "\n(") for label in chart_labels(comparison)]
    ax.set_xticks(range(len(comparison)), ticks, fontsize=12, rotation=20, ha="right")
    ax.tick_params(axis="y", labelsize=11)
    ax.set_ylim(0, 100)
    ax.spines[["top", "right"]].set_visible(False)
    fig.legend(loc="outside upper center", ncols=len(series), fontsize=12, frameon=False)
    fig.savefig(path, dpi=150)


def plot_saved_vs_correct(comparison: pd.DataFrame, bar: float, path: Path) -> None:
    """One dot per method, named in the legend, with dashed lines at the two bars; Test 3
    dots are hollow."""
    fig = Figure(figsize=(9, 6.5), layout="constrained")
    ax = fig.subplots()
    ax.axhline(bar, color=GRAY, linestyle="--", linewidth=1)
    ax.axvline(SAVINGS_BAR, color=GRAY, linestyle="--", linewidth=1)
    labelled = comparison.assign(label=chart_labels(comparison))
    for run, group in labelled.groupby("run", sort=False):
        for position, row in enumerate(group.itertuples()):
            marker, color = DOT_STYLES[run][position]
            ax.scatter(
                row.savings_pct, row.accuracy_pct, marker=marker, edgecolors=color,
                # Larger and hollow, so a Test 3 dot rings today's dot instead of hiding it.
                s=260 if run == TEST3 else 110,
                facecolors="none" if run == TEST3 else color,
                linewidths=1.5,
                label=f"{row.label}: {row.savings_pct:.1f}, {row.accuracy_pct:.1f}",
                clip_on=False,  # the originals sit on the y-axis
            )
    ax.set_xlabel(f"Tokens saved (%), dashed line: {SAVINGS_BAR}", fontsize=12)
    ax.set_ylabel(f"Correct (%), dashed line: {bar:.1f}", fontsize=12)
    # Wide axes, so gaps under 5 points (noise, per the README) do not look large.
    ax.set_xlim(0, max(60, comparison["savings_pct"].max() + 5))
    ax.set_ylim(min(50, comparison["accuracy_pct"].min() - 5), 100)
    ax.tick_params(labelsize=11)
    ax.spines[["top", "right"]].set_visible(False)
    fig.legend(loc="outside upper center", ncols=2, fontsize=12, frameon=False)
    fig.savefig(path, dpi=150)


def write_report(
    results_dir: Path,
    language: str,
    numbers: pd.DataFrame,
    teachers: Sequence[str],
    n_cases: int,
    spend: float,
) -> None:
    """Write both charts and summary.md."""
    original = numbers[numbers["method"] == ORIGINAL_NAME]
    bar, bar_reason = accuracy_bar(original["accuracy_pct"].item())
    comparison = pd.concat([numbers, test3_numbers(language)], ignore_index=True)
    plot_correct_facts(comparison, results_dir / CORRECT_FACTS_PNG)
    plot_saved_vs_correct(comparison, bar, results_dir / SAVED_CORRECT_PNG)
    questions = question_type_table(comparison).assign(run=comparison["run"])
    blocks = [
        f"# {LANGUAGE_NAMES[language]} results",
        f"{time.strftime('%d %b %Y')} | teachers: {', '.join(teachers)} | {n_cases} cases",
        markdown_table(results_table(comparison)),
        "## Correct % per question type",
        markdown_table(questions[["method", "run", *QUESTION_TYPES]]),
        "## Rule check",
        markdown_table(rule_check(numbers, bar)),
        bar_reason,
        "## Charts",
        f"![Correct and facts kept per method]({CORRECT_FACTS_PNG})",
        f"![Tokens saved vs. correct]({SAVED_CORRECT_PNG})",
        f"Spend on this eval: ${spend:.3f}",
    ]
    (results_dir / "summary.md").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def main() -> None:
    """Run the eval stages for the chosen teachers and write the report."""
    args = parse_args()
    if not args.fake:
        load_dotenv()
    lang = args.lang
    results_dir = results_path(lang, args.fake)
    teachers = args.teachers or find_teachers(results_dir)
    cases = load_cases(DATA_DIR, lang, args.limit)
    roles = {"chatbot": CHATBOT, "judge": JUDGE}
    inputs = EvalInputs(
        roles=resolve_roles(roles, FAKE if args.fake else None, {FAKE: FAKE}),
        prompts=load_prompts(SPEC_PATH),
        cases={lang: cases},
        methods=[
            Method(lang, ORIGINAL_NAME, None),
            *[Method(lang, t, TEACHERS[t].keep_rate) for t in teachers],
        ],
        compressions=load_compressions(results_dir, lang, teachers, cases),
    )
    teacher_stats = load_teacher_stats(results_dir, teachers)

    client = build_client(args.fake)
    answers = JsonStore(results_dir / "eval" / "answers.json")
    judgements = JsonStore(results_dir / "eval" / "judgements.json")
    answer_stage(client, inputs, answers, args)
    judge_stage(client, inputs, answers, judgements, args)

    rows = score_rows(inputs.cases, inputs.methods, inputs.compressions, answers, judgements)
    rows.to_csv(results_dir / "summary.csv", index=False)
    numbers = method_numbers(rows, teacher_stats)
    # The cache also holds teacher calls, which are not part of the eval.
    spend = sum(row["cost $"] for row in client.spend_by_stage() if row["stage"] in roles)
    write_report(results_dir, lang, numbers, teachers, len(cases), spend)
    console_columns = ["method", "length_misses", "mean_actual_keep", "output_tokens_per_call",
                       "json_failures"]
    print(numbers[console_columns].to_string(index=False, float_format="%.3f"))
    print(f"new calls: {client.ledger.calls.total()}, spend ${spend:.2f} -> {results_dir}")


if __name__ == "__main__":
    main()
