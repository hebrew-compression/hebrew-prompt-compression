# Teacher selection: results and conclusions

Setup, decision rule and dated notes: [README.md](README.md). Hebrew, 48 test cases, same chatbot and judge as Test 3. Sol and Opus are from Test 3 (20 Nov 2026) and serve only as the quality ceiling; `original` is today's control run.

![Tokens saved vs correct, and correct by question type](results/flash_v2_charts.png)

## Status (14 Dec 2026)

DeepSeek V4.1-Flash with high thinking and one extra prompt rule (`deepseek_flash_think_high_v2`) reaches 94.4% correct at 45.3% tokens saved, the same accuracy as Sol and within 2 questions (of 144) of the uncompressed original. The rule was designed after reading these 48 cases' failures, so the result still has to be confirmed on cases we have not seen. The accuracy bar set on 12 Dec is under review with Yair (quality vs cost); this file reports results against it without ruling candidates in or out.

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
| `deepseek_flash_think_high_v2` | V4.1-Flash + extra prompt rule | high | 0.5 | 48 cases, evaluated | 94.4% correct at 45.3% saved; 0 failed. See below |

**Fallback candidates:** Qwen3.5-397B, GLM-5.3-Flash (not through Z.ai's own API), then DictaLM 3.0 24B Thinking.

**The extra rule (v2)**, inserted after "Never delete numbers, dates, names, negations or conditions." in the Test 3 teacher prompt: *"The shortened text must still make clear what each kept number, date or name refers to. Keep the words that say who did what and when (for example, keep 'the refund was approved' together with 'on 3 March', not 'on 3 March' alone). To make room, delete greetings, thanks, politeness, filler and anything already said earlier first."* The example is invented and not taken from the 48 cases.

## Results on 48 cases (evaluated)

Correct, facts kept and the question columns are on successful cases (Flash low: 45 of 48; the rest: 48 of 48). Saved is over all 48 cases. Drop = original minus teacher, on the same cases.

| Teacher | Keep | Saved | Correct | Drop | Facts kept | Failed | Attempts | Q1 (numbers / dates) | Q2 (negations / conditions) | Q3 (details only in the chat history) |
|---|---|---|---|---|---|---|---|---|---|---|
| original (today) | 1.0 | 0% | 95.8% | – | 100% | – | – | 100 | 87.5 | 100 |
| Sol (Test 3) | 0.5 | 43.3% | 94.4% | 0.7 | 93.5% | 0 | 1.02 | 100 | 87.5 | 95.8 |
| Opus (Test 3) | 0.5 | 44.6% | 95.1% | 0.0 | 84.5% | 0 | 1.04 | 95.8 | 89.6 | 100 |
| Flash low | 0.5 | 45.1% | 77.0% | 19.3 | 82.8% | 3 | 1.29 | 82.2 | 73.3 | 75.6 |
| Flash high | 0.5 | 47.7% | 86.1% | 9.7 | 86.0% | 0 | 1.19 | 95.8 | 85.4 | 77.1 |
| Flash high, keep 0.54 | 0.54 | 43.6% | 84.7% | 11.1 | 88.2% | 0 | 1.08 | 95.8 | 77.1 | 81.2 |
| **Flash high + rule (v2)** | 0.5 | **45.3%** | **94.4%** | **1.4** | 84.8% | 0 | 1.19 | **100** | 85.4 | **97.9** |

Today's original scored 95.8%, inside 92–98%, so the chatbot and judge have not drifted since Test 3. Against the bars set on 12 Dec: v2 is above 92% correct and 40% saved with 0 failed cases; the other Flash runs are below 92% correct. Gemma and DictaLM were not evaluated: none finished the teacher stage reliably.

**v2 vs Flash high, question by question (144 questions):** 136 correct vs 124. 15 questions went from wrong to right (Q1: 2, Q2: 3, Q3: 10) and 3 from right to wrong (all Q2). Exact sign test p ≈ 0.008; slightly optimistic, because the 3 questions of one case are not independent. v2 vs the original text: 136 vs 138 correct.

## Conclusions

1. **The local models could not complete the task in our setup.** Gemma 4 31B and DictaLM 3.0 24B either break the deletion-only rules, miss the length target, or run out of tokens while thinking. Thinking was needed, but it does not fit in a 12,288-token limit.
2. **Thinking is what makes the task work.** Without thinking, both DeepSeek models barely delete anything (kept 0.90 and 0.98). Flash low → high: correct 77.0% → 86.1%, failed 3 → 0, and Q1 and Q2 came back near the original.
3. **Keeping more words does not help.** Keep 0.5 → 0.54: correct 86.1% → 84.7%, within noise.
4. **The problem was which words Flash deletes, not how many.** In the Q3 misses the number or date usually survived and the words saying what it refers to were deleted (`[השמאי] [היה] [אצלי] ב-2 בנובמבר`, brackets = deleted). In 8 of 11 Flash high Q3 misses, the answer text was still in the compressed context.
5. **One prompt rule that targets this closed the gap.** v2: 86.1% → 94.4% correct, equal to Sol and 2 questions below the original. Q3 rose 77.1% → 97.9%; Q2 did not move, and 5 of v2's 7 Q2 misses are also missed with the original text, which points to a chatbot or judge limit rather than the teacher.
6. **"Facts kept" does not predict answers.** It fell (86.0% → 84.8%) while accuracy rose. What matters is the context around each fact.
7. **The rule costs more thinking:** about 37% more output tokens and cost (~₪912 per 10K cases off-peak). The longest call reached 61.8K of the 64K output limit, so the limit must be raised before a large run.
8. **On these 48 cases the ceiling is reached.** Sol, Opus and v2 are all within noise of the original (95.8%), so further tuning on this set cannot show more gain.

**Caveats:** 48 cases and one run per setting. The v2 rule was designed after reading these cases' failures, so 94.4% is probably optimistic until it is confirmed on unseen cases. Savings fell 2.4 points vs Flash high (the 14 Dec note allowed 2); the keep 0.54 run shows that lower savings alone does not raise accuracy.

## Diagnostics (offline, no API calls)

- **Flash low's 3 failed cases** (tel_08, health_08, shop_03): of their 9 attempts, 8 were rejected by the validator (changed word forms, an added ו, reordering, a hyphen left after a legal prefix deletion) and 1 was cut off at 32K tokens. A hyphen-aware validator would have passed 1 of the 3 (health_08). Not applied, so the validator stays the same for all teachers.
- **Protected-word list:** restoring negations, conditions and exceptions (282 entries from `feasibility_test/data/03/protected_he.txt`) would recover only 2 of 111 lost facts in Flash low. Flash keeps the negation word but deletes its object (`אינם מזכים בהחזר` → `אינם מזכים`). Rejected.
- **History vs document (Flash high):** about 37% of history words kept vs 65% of document words; history is 56% of all words.

## Cost

Real prices, retries included, from the 48-case runs. $1 = ₪3.25. Flash prices are off-peak (half of peak; peak hours double them). Sol and Opus have no off-peak discount; their figures are Test 3 cost per call × mean attempts (estimate), and they are listed for reference only, since their terms do not allow training on their outputs.

| Teacher | 1 case | 48 cases | 5,000 cases | 10,000 cases |
|---|---|---|---|---|
| Flash low | ₪0.04 | ₪2.16 | ₪225 | ₪450 |
| Flash high | ₪0.07 | ₪3.20 | ₪334 | ₪667 |
| Flash high, keep 0.54 | ₪0.06 | ₪2.93 | ₪305 | ₪611 |
| Flash high + rule (v2) | ₪0.09 | ₪4.38 | ₪456 | ₪912 |
| Sol (Test 3) | ₪0.28 | ₪13.40 | ₪1,392 | ₪2,785 |
| Opus (Test 3) | ₪0.68 | ₪32.40 | ₪3,380 | ₪6,760 |

## Next

1. **Confirm v2 on unseen cases,** in the same format as the test cases (history, document, 3 questions with correct answers and critical facts), run with original, Flash high and v2. Keep these cases out of training.
2. **With Yair:** the accuracy bar and the budget (~₪912 per 10K is over the ₪400–500 plan).
3. **Before any large run:** raise the teacher's `max_output_tokens` above 64K, since the longest v2 call reached 61.8K.

## Files

- `results/<teacher_id>/compressions.json`, `compress_summary.json`: teacher outputs and run stats, per candidate.
- `results/summary.md`, `results/summary.csv`: written by `evaluate.py` (overwritten on every run).
- `results/eval/answers.json`, `judgements.json`: chatbot answers and judge verdicts (cached, reused across runs).
- `results/flash_v2_charts.png`: the chart above (drawn separately, not by `evaluate.py`).
- `results/Teacher_Selection_Eval.pdf`: one-page Hebrew summary of the latest results (v2). Earlier versions are in the git history.