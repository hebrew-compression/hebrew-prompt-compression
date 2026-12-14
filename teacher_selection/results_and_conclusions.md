# Teacher selection: results and conclusions

Setup, decision rule and dated notes: [README.md](README.md). Hebrew, 48 test cases, same chatbot and judge as Test 3. Sol and Opus are from Test 3 (20 Nov 2026) and serve only as the quality ceiling; `original` is today's control run.

![Tokens saved vs correct, and correct by question type](results/flash_equal_savings_charts.png)

## Status (14 Dec 2026)

The best candidate so far, DeepSeek V4.1-Flash with high thinking, is reliable (0 failed cases) and cheap, and answers about 10 points less correctly than Sol and Opus at the same savings. The accuracy bar set on 12 Dec is under review with Yair (quality vs cost), so this file reports results against it without ruling candidates in or out.

## Models tested

| Model | Runs on | Price per 1M tokens (in / out) | License |
|---|---|---|---|
| Gemma 4 31B (Google), FP8 on load | vLLM on the college VM | free | Apache 2.0 |
| DictaLM 3.0 24B Thinking (Dicta, Israel; built on Mistral-Small-3.1), FP8 on load | vLLM on the college VM | free | Apache 2.0 |
| DeepSeek V4.1-Flash (size not published [verify]) | DeepSeek API | $0.30 / $1.20 at peak, half off-peak (checked 13 Dec 2026) | API terms §4.2 allow distillation; weights licence [verify] |
| DeepSeek V4-Pro (1.6T total / 49B active, MoE) | DeepSeek API | $1.32 / $3.96 at peak, half off-peak (checked 13 Dec 2026) | MIT weights; API terms §4.2 allow distillation |

The local models have a 12,288-token limit per request (prompt + answer). DeepSeek runs used a 32K–64K output limit.

## All candidates

Keep = share of words the teacher is asked to keep. Bars set on 12 Dec (under review): ≥ 92% correct, ≥ ~40% tokens saved, ≤ 2 failed cases of 48.

| ID | Model | Thinking | Keep | How far it got | Outcome |
|---|---|---|---|---|---|
| `gemma_regular` | Gemma 4 31B | off | 0.5 | 48 cases, teacher stage | 14 of 48 failed; kept 0.60 of words instead of 0.5; 2.35 attempts per case |
| `gemma_thinking` | Gemma 4 31B | on | 0.5 | 3-case trial | All 3 hit the 12,288-token limit (10.5K–11.5K output tokens) |
| `gemma_think_4k` | Gemma 4 31B | on, capped at 4,096 thinking tokens | 0.5 | 48 cases, teacher stage | 19 of 48 failed; 15 cut-off calls (thinking spills into the answer); kept 0.60; 2.73 attempts. Run past the stop rule, for the record |
| `dictalm_thinking` | DictaLM 3.0 24B | always on, uncapped | 0.5 | 3-case trial | All 3 hit the 12,288-token limit |
| `dictalm_think_4k` | DictaLM 3.0 24B | always on, capped at 4,096 | 0.5 | 3-case trial | Kept 0.997 (outputs ≈ the full text); 1 of 3 failed, 2 length misses, 1 cut-off; ~5 min per case |
| `deepseek_flash_no_think` | V4.1-Flash | off | 0.5 | 3-case trial | Kept 0.90; 3 of 3 length misses after 3 attempts |
| `deepseek_v4_pro_no_think` | V4-Pro | off | 0.5 | 3-case trial | Kept 0.98; 3 of 3 length misses after 3 attempts |
| `deepseek_v4_pro_think_low` | V4-Pro | low | 0.5 | not run | Projected over budget: ~$450+ per 10K off-peak (Flash low used ~17.6K output tokens per call; V4-Pro costs ~3.3× more) |
| `deepseek_flash_think_low` | V4.1-Flash | low | 0.5 | 48 cases, evaluated | 77.0% correct; 3 failed. See below |
| `deepseek_flash_think_high` | V4.1-Flash | high | 0.5 | 48 cases, evaluated | 86.1% correct; 0 failed. See below |
| `deepseek_flash_think_high_k54` | V4.1-Flash | high | 0.54 | 48 cases, evaluated | 84.7% correct at Sol's savings; 0 failed. See below |

**Fallback candidates:** Qwen3.5-397B, GLM-5.3-Flash (not through Z.ai's own API), then DictaLM 3.0 24B Thinking.

## Results on 48 cases (evaluated)

Correct, facts kept and the question columns are on successful cases (Flash low: 45 of 48; the rest: 48 of 48). Saved is over all 48 cases. Drop = original minus teacher, on the same cases.

| Teacher | Keep | Saved | Correct | Drop | Facts kept | Failed | Attempts | Q1 (numbers / dates) | Q2 (negations / conditions) | Q3 (details only in the chat history) |
|---|---|---|---|---|---|---|---|---|---|---|
| original (today) | 1.0 | 0% | 95.8% | – | 100% | – | – | 100 | 87.5 | 100 |
| Sol (Test 3) | 0.5 | 43.3% | 94.4% | 0.7 | 93.5% | 0 | 1.02 | 100 | 87.5 | 95.8 |
| Opus (Test 3) | 0.5 | 44.6% | 95.1% | 0.0 | 84.5% | 0 | 1.04 | 95.8 | 89.6 | 100 |
| Flash low | 0.5 | 45.1% | 77.0% | 19.3 | 82.8% | 3 | 1.29 | 82.2 | 73.3 | 75.6 |
| Flash high | 0.5 | 47.7% | 86.1% | 9.7 | 86.0% | 0 | 1.19 | 95.8 | 85.4 | 77.1 |
| **Flash high, keep 0.54** | 0.54 | **43.6%** | **84.7%** | 11.1 | 88.2% | 0 | 1.08 | 95.8 | 77.1 | 81.2 |

Today's original scored 95.8%, inside 92–98%, so the chatbot and judge have not drifted since Test 3. Against the bars set on 12 Dec: all three Flash runs are below 92% correct and above 40% saved; Flash low had 3 failed cases (bar ≤ 2). Gemma and DictaLM were not evaluated: none finished the teacher stage reliably.

## Conclusions

1. **The local models could not complete the task in our setup.** Gemma 4 31B and DictaLM 3.0 24B either break the deletion-only rules, miss the length target, or run out of tokens while thinking. Thinking was needed, but it does not fit in a 12,288-token limit.
2. **Thinking is what makes the task work.** Without thinking, both DeepSeek models barely delete anything (kept 0.90 and 0.98). Flash low → high: correct 77.0% → 86.1%, failed 3 → 0, and Q1 and Q2 came back near the original.
3. **Keeping more words does not help.** Keep 0.5 → 0.54: correct 86.1% → 84.7%, within noise. Q2 and Q3 moved in opposite directions by about 2–4 questions each, also noise.
4. **The gap to Sol and Opus is real.** At equal savings (43.6% vs 43.3%) Flash is 9.7 points below Sol, well beyond the ±2–4 points of noise on 48 cases.
5. **The problem is which words Flash deletes, not how many.** Facts kept rose (86.0% → 88.2%) but answers did not. In the Q3 misses the number or date usually survives and the words saying what it refers to are deleted (`[השמאי] [היה] [אצלי] ב-2 בנובמבר`, brackets = deleted). In 8 of 11 Flash high Q3 misses, the answer text was still in the compressed context.
6. **Operationally Flash is solid:** 0 failed cases and 0 cut-offs at high thinking, about ₪600–670 per 10K cases.

## Diagnostics (offline, no API calls)

- **Flash low's 3 failed cases** (tel_08, health_08, shop_03): of their 9 attempts, 8 were rejected by the validator (changed word forms, an added ו, reordering, a hyphen left after a legal prefix deletion) and 1 was cut off at 32K tokens. A hyphen-aware validator would have passed 1 of the 3 (health_08). Not applied, so the validator stays the same for all teachers.
- **Protected-word list:** restoring negations, conditions and exceptions (282 entries from `feasibility_test/data/03/protected_he.txt`) would recover only 2 of 111 lost facts in Flash low. Flash keeps the negation word but deletes its object (`אינם מזכים בהחזר` → `אינם מזכים`). Rejected.
- **History vs document (Flash high):** about 37% of history words kept vs 65% of document words; history is 56% of all words.

## Cost

Real off-peak prices (half of peak), retries included, from the 48-case runs. $1 = ₪3.25.

| Cases | Flash low | Flash high | Flash high, keep 0.54 |
|---|---|---|---|
| 1 | ₪0.04 | ₪0.07 | ₪0.06 |
| 48 | ₪2.16 | ₪3.20 | ₪2.93 |
| 10,000 | ₪450 | ₪667 | ₪611 |

For reference, at 10K: Sol ~₪2,785 and Opus ~₪6,760 (Test 3 cost per call × mean attempts; estimate). Peak hours double the Flash prices.

## Next

1. Prompt v2 at keep 0.54: one added rule to keep the words that say what each number, date or name refers to. Targets conclusion 5.
2. `reasoning_effort="max"` at keep 0.54: thinking is the only lever that has moved accuracy.
3. With Yair: agree on the accuracy bar (quality vs cost) and a stop rule for how much more to spend tuning Flash, then record both in the README with the date, before the next runs. Options after that: a fallback teacher, or Flash with the gap documented.

## Files

- `results/<teacher_id>/compressions.json`, `compress_summary.json`: teacher outputs and run stats, per candidate.
- `results/summary.md`, `results/summary.csv`: written by `evaluate.py` (overwritten on every run).
- `results/eval/answers.json`, `judgements.json`: chatbot answers and judge verdicts (cached, reused across runs).
- `results/flash_equal_savings_charts.png`: the chart above (drawn separately, not by `evaluate.py`).
- `results/Teacher_Selection_Flash_Equal_Savings.pdf`: one-page Hebrew summary of this comparison.
- `results/flash_low_vs_high_vs_sol_opus.png`, `results/Teacher_Selection_Flash_Low_vs_High.pdf`: the 13 Dec version (keep 0.5 only).