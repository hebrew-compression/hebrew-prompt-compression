# Teacher selection

Choose the open-weight teacher that will label the training data for the student.

- [Hebrew results: all teacher runs and charts](results/he/summary.md)
- [English results: all teacher runs and charts](results/en/summary.md)

**Candidates, results and conclusions: [results_and_conclusions.md](results_and_conclusions.md).**


## Why
In Test 3 the teachers were GPT-6.1 Sol and Claude Opus 5.5. Their terms restrict training other models on their outputs, so we use them only as the quality ceiling (evaluation use is allowed). The training teacher has to be open-weight, under a license that allows distillation.

## Hebrew and English
**The project continues in Hebrew only** (agreed with Yair, 23 Dec 2026). English was tested once, at the teacher stage, to see whether the result is specific to Hebrew. The student will be trained and tested in Hebrew.

The same teacher (`deepseek_flash_think_high_v2_k40`) on the 48 cases of each language:

| Language | Original correct | Teacher saved | Teacher correct | LLMLingua-2 saved | LLMLingua-2 correct |
|---|---|---|---|---|---|
| Hebrew | 95.8% | 54.6% | 93.6% | 50.8% | 86.1% |
| English | 96.5% | 55.6% | 95.1% | 52.4% | 94.4% |

In English the teacher and LLMLingua-2 are within noise of each other, so there is little left to improve. In Hebrew LLMLingua-2 loses about 9 points of accuracy, and that is the gap this project works on. LLMLingua-2 is from Test 3.

Folder layout. One copy of the code serves both languages; only the outputs are split by language:

```
teacher_selection/
  config.py                       settings: paths, languages, eval models, prices, budget caps, bars
  teachers/
    selected.py                   the teachers in use: v2 (keep 0.5) and v2_k40 (keep 0.4)
    archived.py                   the other 12 teachers, kept so their results can be reproduced
    base.py                       the Teacher class
    __init__.py                   joins both lists into TEACHERS
  compress.py  evaluate.py        the two stages (language set with --lang)
  providers.py                    API client for DeepSeek and vLLM
  data/cache/                     LLM response cache, shared (the key is the full prompt, so languages do not collide)
  results/
    he/                           Hebrew outputs
      <teacher_id>/               compressions.json, compress_summary.json
      eval/                       answers.json, judgements.json
      summary.md, summary.csv, correct_facts.png, saved_vs_correct.png, hand-drawn charts
    en/                           same layout, for the one English run
    Teacher_Selection_Eval.pdf    one-page Hebrew summary of the latest results
```


## Candidates

Gemma 4 31B and DictaLM 3.0 24B (local, free, on the college VM), then DeepSeek V4.1-Flash and V4-Pro (API), each with thinking off and on. The full list with every result is in [results_and_conclusions.md](results_and_conclusions.md).

- **Fallbacks if no candidate qualifies:** Qwen3.5-397B, GLM-5.3-Flash (not through Z.ai's own API), then DictaLM 3.0 24B Thinking.

## Fixed setup (same as Test 3; only the teacher changes)
- Hebrew: `feasibility_test/data/03/cases_he.json` (48 test cases), keep rate 0.5 unless a teacher sets its own (`keep_rate` in `teachers/`; see the 14 Dec note).
- Same teacher prompt, length feedback, deletion-only validator, chatbot (GPT-6.1 Terra, low) and judge (Claude Sonnet 5.5, medium). The prompts are loaded from `feasibility_test/notebooks/03_spec.md`.
- Same teacher loop: up to 3 attempts per case. Invalid output is retried; output more than 0.10 above the keep rate is retried with length feedback; the closest valid output is kept.
- Output is text (as in Test 3), so Test 3 scores carry over.
- No sampling settings are sent. Every model runs at its provider default, as Sol and Opus did (temperature ≈ 1.0; Gemma: 1.0 / top_p 0.95 / top_k 64).

## Decision rule (set before running, 12 Dec 2026)
- **A teacher qualifies** with all three:
  - **≥ 92% correct**, measured on its successful cases;
  - **about 40% or more tokens saved**;
  - **at most 2 failed cases out of 48**. A case fails when none of its 3 attempts is valid; it then falls back to the original text.
- Savings within 38–42% are borderline: recount that result with a second tokenizer before deciding.
- **Control:** `original` (uncompressed text) is run again today with the same chatbot and judge.
  - If it scores 92–98% (within ±3 points of Test 3's 95.1%), the absolute 92% bar holds.
  - If it scores outside that range, the chatbot or judge has changed, and the bar becomes relative: no more than 3 points below today's original.
- **Choosing between Gemma variants:** a variant wins if it is ≥ 5 points better. Under 5 points it is a tie (48 cases give about ±2–4 points of noise); then compare failures, cut-offs, facts kept and Q2 (negations and conditions).
- **Gemma vs DeepSeek:** if both qualify, use Gemma (clean provenance, free, runs on our GPU). If only DeepSeek qualifies, use it, disclose where the labels came from, and keep the teacher pluggable. If neither qualifies, try the fallbacks.

## Notes added during the runs (dated)
- **12 Dec 2026, before its trial (gemma_think_4k):** uncapped thinking hit the 12,288-token limit on 3/3 trial cases, so thinking is capped at 4,096 tokens (vLLM `thinking_token_budget`), the most that still fits 2 requests in parallel. Same rule as the others. Stop if its 3-case trial breaks the rule as often as gemma_regular did.
- **13 Dec 2026, before the dictalm_think_4k trial:** replies are read from the text after the last `</think>`, if present. This applies to every teacher (no effect when the marker is absent). Reason: when the thinking cap is hit, DictaLM continues reasoning in the answer and closes it with `</think>` (curl test, 13 Dec).
- **13 Dec 2026, before any DeepSeek call:** test in order of projected 10K cost; choose the cheapest that passes the rule.
- **13 Dec 2026, before evaluation:** `deepseek_flash_think_low` failed 3/48 cases, one more than the pre-registered ≤ 2. We accept this as a documented deviation: in label generation a failed case is dropped (about 6% extra cost, no wrong label), and one case is within noise on 48. The accuracy and savings bars stay unchanged.
  - Outcome (13 Dec 2026): moot. `deepseek_flash_think_low` also failed the accuracy bar (77.0% vs 92%), so the deviation did not decide anything.
- **14 Dec 2026, keep 0.54 (`deepseek_flash_think_high_k54`):** Flash high at keep 0.5 saved 47.7% of tokens vs 43.3% (Sol) and 44.6% (Opus), so it was compared at a harder setting. Keep 0.54 was chosen to match their savings (~44%; estimated from tokens kept ≈ 1.04 × words kept). Same prompt, validator, chatbot, judge and bars. Decided before the run; this note was written to the README after the results.
- **19 Dec 2026, results layout:** the Hebrew results moved into `results/he/` (30 files, all 100% renames, content unchanged; commit `0b156b8`), and `RESULTS_DIR` in `config.py` now ends in the language. English results will go to `results/en/`.
- **14 Dec 2026, extra prompt rule (`deepseek_flash_think_high_v2`):** 94.4% correct at 45.3% saved, 0 failed. The rule was written after reading the failures on these 48 cases, so the result has to be confirmed on new cases. Note written after the results.
- **18 Dec 2026, keep 0.4 (`deepseek_flash_think_high_v2_k40`):** 93.6% correct at 54.6% saved, 1 failed. The 48 cases are now the dev set. Note written after the results.
- **20 Dec 2026, English run:** `deepseek_flash_think_high_v2_k40` on the 48 English cases: 95.1% correct at 55.6% saved, 0 failed (original 96.5%). The keep rate was not written here before the run, as we had planned.
- **23 Dec 2026, scope:** Hebrew only from here on (agreed with Yair).
- **26 Dec 2026, code layout:** the teachers moved from `config.py` to `teachers/`. All 14 are identical before and after. `--lang` replaced the fixed language in `config.py`.

## What we measure
- Tokens saved (%)
- Answers correct (%): overall and per question type (Q1 numbers/dates, Q2 negations/conditions, Q3 from history)
- Facts kept (%)
- Failed cases (fallback to the original text), length misses (closest valid output kept; not a failure) and cut-offs (the reply hit the output limit)
- Output tokens per case (thinking included), time per case, cost

Accuracy and facts kept are computed **on the successful cases only**, and next to them we report `original`'s score **on the same cases**, so a teacher that fails on the hardest cases does not look better than it is.
