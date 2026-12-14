14 Dec 2026 | teachers: deepseek_flash_think_high, deepseek_flash_think_high_k54, deepseek_flash_think_high_v2 | 48 cases

## Results

| method | run | saved % | correct % | drop vs own original | original correct % (same cases) | facts kept % | failed | cut-off calls | min/case |
|---|---|---|---|---|---|---|---|---|---|
| original | today | 0.0 | 95.8 | 0.0 | 95.8 | 100.0 | 0 | - | - |
| deepseek_flash_think_high | today | 47.7 | 86.1 | 9.7 | 95.8 | 86.0 | 0 | 0 | 0.6 |
| deepseek_flash_think_high_k54 | today | 43.6 | 84.7 | 11.1 | 95.8 | 88.2 | 0 | 0 | 0.5 |
| deepseek_flash_think_high_v2 | today | 45.3 | 94.4 | 1.4 | 95.8 | 84.8 | 0 | 0 | 0.9 |
| original | Test 3 | 0.0 | 95.1 | 0.0 | - | 100.0 | 0 | - | - |
| Sol | Test 3 | 43.3 | 94.4 | 0.7 | - | 93.5 | 0 | - | - |
| Opus | Test 3 | 44.6 | 95.1 | 0.0 | - | 84.5 | 0 | - | - |

## Correct % per question type

| method | run | Q1 numbers/dates | Q2 negations/conditions | Q3 from history |
|---|---|---|---|---|
| original | today | 100.0 | 87.5 | 100.0 |
| deepseek_flash_think_high | today | 95.8 | 85.4 | 77.1 |
| deepseek_flash_think_high_k54 | today | 95.8 | 77.1 | 81.2 |
| deepseek_flash_think_high_v2 | today | 100.0 | 85.4 | 97.9 |
| original | Test 3 | 97.9 | 87.5 | 100.0 |
| Sol | Test 3 | 100.0 | 87.5 | 95.8 |
| Opus | Test 3 | 95.8 | 89.6 | 100.0 |

## Rule check

| teacher | correct ≥ bar | saved ≥ 40% | failed ≤ 2 |
|---|---|---|---|
| deepseek_flash_think_high | ✗ | ✓ | ✓ |
| deepseek_flash_think_high_k54 | ✗ | ✓ | ✓ |
| deepseek_flash_think_high_v2 | ✓ | ✓ | ✓ |

Accuracy bar: 92.0% (absolute), because today's original scored 95.8%, inside 92–98%.

## Charts

![Correct and facts kept per method](correct_facts.png)

![Tokens saved vs. correct](saved_vs_correct.png)

Spend on this eval: $0.605
