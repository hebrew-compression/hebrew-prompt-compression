# English results

20 Dec 2026 | teachers: deepseek_flash_think_high_v2_k40 | 48 cases

| method | run | saved % | correct % | drop vs own original | original correct % (same cases) | facts kept % | failed | cut-off calls | min/case |
|---|---|---|---|---|---|---|---|---|---|
| original | today | 0.0 | 96.5 | 0.0 | 96.5 | 100.0 | 0 | - | - |
| deepseek_flash_think_high_v2_k40 | today | 55.6 | 95.1 | 1.4 | 96.5 | 73.5 | 0 | 2 | 0.8 |
| original | Test 3 | 0.0 | 97.2 | 0.0 | - | 100.0 | 0 | - | - |
| LLMLingua-2 | Test 3 | 52.4 | 94.4 | 2.8 | - | 70.7 | 0 | - | - |
| Sol | Test 3 | 44.3 | 89.6 | 7.6 | - | 88.6 | 0 | - | - |
| Opus | Test 3 | 43.1 | 93.8 | 3.5 | - | 83.2 | 0 | - | - |

## Correct % per question type

| method | run | Q1 numbers/dates | Q2 negations/conditions | Q3 from history |
|---|---|---|---|---|
| original | today | 100.0 | 89.6 | 100.0 |
| deepseek_flash_think_high_v2_k40 | today | 100.0 | 85.4 | 100.0 |
| original | Test 3 | 100.0 | 91.7 | 100.0 |
| LLMLingua-2 | Test 3 | 100.0 | 85.4 | 97.9 |
| Sol | Test 3 | 100.0 | 85.4 | 83.3 |
| Opus | Test 3 | 100.0 | 83.3 | 97.9 |

## Rule check

| teacher | correct ≥ bar | saved ≥ 40% | failed ≤ 2 |
|---|---|---|---|
| deepseek_flash_think_high_v2_k40 | ✓ | ✓ | ✓ |

Accuracy bar: 92.0% (absolute), because today's original scored 96.5%, inside 92–98%.

## Charts

![Correct and facts kept per method](correct_facts.png)

![Tokens saved vs. correct](saved_vs_correct.png)

Spend on this eval: $0.918

Note: the cut-off calls and the spend above also count the earlier Hebrew runs. English alone had 0 cut-off calls and cost about $0.21 to evaluate.
