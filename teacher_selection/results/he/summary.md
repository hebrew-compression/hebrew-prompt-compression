# Hebrew results

20 Dec 2026 | teachers: deepseek_flash_think_high_v2, deepseek_flash_think_high_v2_k40 | 48 cases

| method | run | saved % | correct % | drop vs own original | original correct % (same cases) | facts kept % | failed | cut-off calls | min/case |
|---|---|---|---|---|---|---|---|---|---|
| original | today | 0.0 | 95.8 | 0.0 | 95.8 | 100.0 | 0 | - | - |
| deepseek_flash_think_high_v2 | today | 45.3 | 94.4 | 1.4 | 95.8 | 84.8 | 0 | 0 | 0.9 |
| deepseek_flash_think_high_v2_k40 | today | 54.6 | 93.6 | 2.1 | 95.7 | 80.7 | 1 | 2 | 0.3 |
| original | Test 3 | 0.0 | 95.1 | 0.0 | - | 100.0 | 0 | - | - |
| LLMLingua-2 | Test 3 | 50.8 | 86.1 | 9.0 | - | 74.1 | 0 | - | - |
| Translate+LLMLingua-2 | Test 3 | 62.9 | 69.4 | 25.7 | - | 91.7 | 0 | - | - |
| Sol | Test 3 | 43.3 | 94.4 | 0.7 | - | 93.5 | 0 | - | - |
| Opus | Test 3 | 44.6 | 95.1 | 0.0 | - | 84.5 | 0 | - | - |

## Correct % per question type

| method | run | Q1 numbers/dates | Q2 negations/conditions | Q3 from history |
|---|---|---|---|---|
| original | today | 100.0 | 87.5 | 100.0 |
| deepseek_flash_think_high_v2 | today | 100.0 | 85.4 | 97.9 |
| deepseek_flash_think_high_v2_k40 | today | 97.9 | 87.2 | 95.7 |
| original | Test 3 | 97.9 | 87.5 | 100.0 |
| LLMLingua-2 | Test 3 | 97.9 | 68.8 | 91.7 |
| Translate+LLMLingua-2 | Test 3 | 70.8 | 66.7 | 70.8 |
| Sol | Test 3 | 100.0 | 87.5 | 95.8 |
| Opus | Test 3 | 95.8 | 89.6 | 100.0 |

## Rule check

| teacher | correct ≥ bar | saved ≥ 40% | failed ≤ 2 |
|---|---|---|---|
| deepseek_flash_think_high_v2 | ✓ | ✓ | ✓ |
| deepseek_flash_think_high_v2_k40 | ✓ | ✓ | ✓ |

Accuracy bar: 92.0% (absolute), because today's original scored 95.8%, inside 92–98%.

## Charts

![Correct and facts kept per method](correct_facts.png)

![Tokens saved vs. correct](saved_vs_correct.png)

Spend on this eval: $0.706
