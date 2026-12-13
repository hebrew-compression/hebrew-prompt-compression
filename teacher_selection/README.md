# Teacher selection

Choose the open-weight teacher that will label the training data for the student.

## Why
In Test 3 the teachers were GPT-6.1 Sol and Claude Opus 5.5. Their terms restrict training other models on their outputs, so we use them only as the quality ceiling (evaluation use is allowed). The training teacher has to be open-weight, under a license that allows distillation.

## Candidates


| ID | Model | Runs on | Thinking | Cost | License | Verdict (12–13 Dec 2026) |
|---|---|---|---|---|---|---|
| `gemma_regular` | Gemma 4 31B (FP8 on load) | vLLM on the college VM | off | free | Apache 2.0 | ❌ 14/48 failed (bar ≤ 2); keep 0.60; 2.35 attempts per case |
| `gemma_thinking` | Gemma 4 31B (FP8 on load) | vLLM on the college VM | on | free | Apache 2.0 | ❌ Stopped after the 3-case trial: all 3 hit the 12,288-token limit (10.5K–11.5K output tokens) |
| `gemma_think_4k` | Gemma 4 31B (FP8 on load) | vLLM on the college VM | on, capped at 4,096 thinking tokens | free | Apache 2.0 | ❌ 19/48 failed, 15 cut-off calls (thinking spills into the answer); keep 0.60; 2.73 attempts; run past the stop rule, for the record |
| `dictalm_thinking` | DictaLM 3.0 24B Thinking (Dicta, Israel; built on Mistral-Small-3.1; FP8 on load) | vLLM on the college VM | always on, uncapped; 12,288-token limit per request (same as Gemma) | free | Apache 2.0 | ❌ Stopped after the 3-case trial: all 3 hit the 12,288-token limit |
| `dictalm_think_4k` | DictaLM 3.0 24B Thinking (FP8 on load) | vLLM on the college VM | always on, capped at 4,096 thinking tokens | free | Apache 2.0 | ❌ 3-case trial: keep 0.997 vs target 0.5 (outputs ≈ the full text); 1/3 failed, 2 length misses, 3 attempts per case; 1 cut-off; ~5 min per case. Not run on 48 |
| `deepseek_flash_no_think` | DeepSeek V4.1-Flash (size not published [verify]) | DeepSeek API | off | $0.30 / $1.20 per 1M tokens in/out at peak, half off-peak (checked 13 Dec 2026) | API terms §4.2 allow distillation; weights licence [verify] | ⏳ next |
| `deepseek_flash_think_low` | DeepSeek V4.1-Flash | DeepSeek API | on, low effort | same as above | same as above | ⏳ next |
| `deepseek_v4_pro_no_think` | DeepSeek V4-Pro (1.6T total / 49B active, MoE) | DeepSeek API | off | $1.32 / $3.96 per 1M tokens in/out at peak, half off-peak (checked 13 Dec 2026) | MIT weights; API terms §4.2 allow distillation | ⏳ next |
| `deepseek_v4_pro_think_low` | DeepSeek V4-Pro (1.6T total / 49B active, MoE) | DeepSeek API | on, low effort | same as above | same as above | ⏳ next |

13 Dec 2026, before any DeepSeek call: test in order of projected 10K cost; choose the cheapest that passes the rule.

13 Dec 2026, before any DeepSeek call: test in order of projected 10K cost; choose the cheapest that passes the rule.

- **Order:** both Gemma variants first (free). DeepSeek runs only if neither Gemma variant qualifies.
- **Fallbacks if no candidate qualifies:** Qwen3.5-397B, GLM-5.3-Flash (not through Z.ai's own API), then DictaLM 3.0 24B Thinking.

## Fixed setup (same as Test 3; only the teacher changes)
- Hebrew only: `feasibility_test/data/03/cases_he.json` (48 test cases), keep rate 0.5.
- Same teacher prompt, length feedback, deletion-only validator, chatbot (GPT-6.1 Terra, low) and judge (Claude Sonnet 5.5, medium). The prompts are loaded from `feasibility_test/notebooks/03_spec.md`.
- Same teacher loop: up to 3 attempts per case. Invalid output is retried; output more than 0.10 above the keep rate is retried with length feedback; the closest valid output is kept.
- Output is text (as in Test 3), so Test 3 scores carry over.
- No sampling settings are sent. Every model runs at its provider default, as Sol and Opus did (temperature ≈ 1.0; Gemma: 1.0 / top_p 0.95 / top_k 64).

## Reference: Test 3, Hebrew, keep 0.5

| Method | Tokens saved | Correct | Facts kept | Failed cases |
|---|---|---|---|---|
| Original | 0% | 95.1% | 100% | – |
| Sol | 43.3% | 94.4% | 93.5% | 0 / 48 |
| Opus | 44.6% | 95.1% | 84.5% | 0 / 48 |
| LLMLingua-2 large | 50.8% | 86.1% | 74.1% | – |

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
- **gemma_think_4k (added 12 Dec 2026, before its trial):** uncapped thinking hit the 12,288-token limit on 3/3 trial cases, so thinking is capped at 4,096 tokens (vLLM `thinking_token_budget`), the most that still fits 2 requests in parallel. Same rule as the others. Stop if its 3-case trial breaks the rule as often as gemma_regular did.
13 Dec 2026, before the dictalm_think_4k trial: replies are read from the text after the last </think>, if present. This applies to every teacher (no effect when the marker is absent). Reason: when the thinking cap is hit, DictaLM continues reasoning in the answer and closes it with </think> (curl test, 13 Dec).

## What we measure
- Tokens saved (%)
- Answers correct (%): overall and per question type (Q1 numbers/dates, Q2 negations/conditions, Q3 from history)
- Facts kept (%)
- Failed cases (fallback to the original text), length misses (closest valid output kept; not a failure) and cut-offs (the reply hit the output limit)
- Output tokens per case (thinking included), time per case, cost

Accuracy and facts kept are computed **on the successful cases only**, and next to them we report `original`'s score **on the same cases**, so a teacher that fails on the hardest cases does not look better than it is.

## Files

| File | Runs on | What it does |
|---|---|---|
| `config.py` | – | Teacher registry, eval models, prices, budget caps, paths |
| `providers.py` | – | `ChatCompletionsProvider`: one OpenAI-compatible client for vLLM and DeepSeek |
| `compress.py` | VM | Teacher stage → `results/<teacher_id>/compressions.json` + `compress_summary.json` |
| `evaluate.py` | Windows | Chatbot + judge for the teachers and `original` → `results/summary.md`, `summary.csv` (one row per case and method), `correct_facts.png`, `saved_vs_correct.png` |
| `requirements-vm.txt` | VM | Slim install without torch, transformers or llmlingua |



