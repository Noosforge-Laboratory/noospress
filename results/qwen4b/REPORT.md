# Qwen3.5-4B

Rule: [CONTRACT-4-qwen4b.md](../../CONTRACT-4-qwen4b.md), fixed before the first result. All files of ours were made with `noospress press`, nothing adjusted by hand.

## Which files are published

|  | file | published | verdict of the check | writing speed, of the usual 4-bit | why |
|---|---|---|---|---|---|
| A | `Qwen3.5-4B-Noospress-2190MB-Fast` | **yes** | careful | 98% | all conditions met |
| B | `Qwen3.5-4B-Noospress-2106MB-Fast` | **no** | good | 100% | against unsloth-Q3_K_S: reading in English is significantly worse (-2.2 points) |
| C | `Qwen3.5-4B-Noospress-1760MB-Fast` | **yes** | careful | 106% | all conditions met |

## Scores

Test half. Speed and memory: Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads, mean of 4 rounds.

| file | MB | four tasks, vi | four tasks, en | distance, vi | distance, en | writing, tokens/s | prompt, tokens/s | peak memory, MB |
|---|---|---|---|---|---|---|---|---|
| `Original, BF16` | 8424.4 | 84.1 | 86.4 | 0 | 0 |  |  |  |
| `Qwen3.5-4B-Noospress-2190MB-Fast` | 2189.9 | 84.2 | 86.4 | 0.046 | 0.039 | 5.6 | 16.3 | 2743 |
| `Qwen3.5-4B-Noospress-2106MB-Fast` | 2105.9 | 82.5 | 86.1 | 0.059 | 0.051 | 5.7 | 16.1 | 2653 |
| `Qwen3.5-4B-Noospress-1760MB-Fast` | 1759.9 | 81.4 | 84.1 | 0.166 | 0.148 | 6.0 | 16.8 | 2247 |
| `Qwen3.5-4B-Q4_K_M` | 2740.9 | 83.4 | 86.3 | 0.020 | 0.015 | 5.7 | 21.9 | 4291 |
| `Qwen3.5-4B-Q3_K_S` | 2105.8 | 84.0 | 87.5 | 0.121 | 0.089 | 5.7 | 16.2 | 2436 |
| `Qwen3.5-4B-UD-IQ2_M` | 1760.0 | 78.9 | 82.5 | 0.281 | 0.197 | 3.2 | 17.9 | 1949 |

| file | reading, vi | reading, en | translation, vi | translation, en | tools, vi | tools, en | longdoc, vi | longdoc, en |
|---|---|---|---|---|---|---|---|---|
| `Original, BF16` | 84.9 | 91.0 | 58.2 | 61.2 | 98.6 | 98.6 | 95.0 | 95.0 |
| `Qwen3.5-4B-Noospress-2190MB-Fast` | 84.0 | 91.5 | 58.3 | 61.4 | 97.1 | 100.0 | 97.5 | 92.5 |
| `Qwen3.5-4B-Noospress-2106MB-Fast` | 83.5 | 90.3 | 58.4 | 61.6 | 95.7 | 100.0 | 92.5 | 92.5 |
| `Qwen3.5-4B-Noospress-1760MB-Fast` | 82.4 | 89.4 | 57.7 | 60.8 | 95.7 | 98.6 | 90.0 | 87.5 |
| `Qwen3.5-4B-Q4_K_M` | 83.4 | 90.3 | 58.1 | 61.2 | 97.1 | 98.6 | 95.0 | 95.0 |
| `Qwen3.5-4B-Q3_K_S` | 85.9 | 92.5 | 57.9 | 61.3 | 97.1 | 98.6 | 95.0 | 97.5 |
| `Qwen3.5-4B-UD-IQ2_M` | 71.5 | 84.4 | 56.1 | 60.1 | 92.9 | 92.9 | 95.0 | 92.5 |

## Against Unsloth's file, with intervals

| ours | against | language | distance | reading | translation | tools | longdoc |
|---|---|---|---|---|---|---|---|
| A | unsloth-Q3_K_S | Vietnamese | -62% [-63, -61] | -1.8 [-4.2, +0.3] | +0.4 [+0.0, +0.8] | +0.0 [-4.3, +4.3] | +2.5 [+0.0, +7.5] |
| A | unsloth-Q3_K_S | English | -57% [-58, -55] | -1.0 [-2.8, +0.8] | +0.1 [-0.3, +0.4] | +1.4 [+0.0, +4.3] | -5.0 [-15.0, +5.0] |
| B | unsloth-Q3_K_S | Vietnamese | -51% [-52, -50] | -2.3 [-4.7, +0.0] | +0.5 [+0.1, +0.9] | -1.4 [-5.7, +2.9] | -2.5 [-12.5, +5.0] |
| B | unsloth-Q3_K_S | English | -43% [-44, -41] | -2.2 [-3.9, -0.5] | +0.3 [-0.1, +0.6] | +1.4 [+0.0, +4.3] | -5.0 [-15.0, +5.0] |
| C | unsloth-UD-IQ2_M | Vietnamese | -41% [-42, -39] | +10.8 [+7.1, +14.6] | +1.5 [+0.9, +2.1] | +2.9 [-2.9, +8.6] | -5.0 [-17.5, +7.5] |
| C | unsloth-UD-IQ2_M | English | -25% [-27, -22] | +5.0 [+2.3, +7.7] | +0.6 [+0.1, +1.2] | +5.7 [+1.4, +11.4] | -5.0 [-15.0, +5.0] |

## Points lost against the usual 4-bit

Mean of the four tasks. The promise was at most 1 point at 20% less size (file A).

| file | Vietnamese | English |
|---|---|---|
| A | +0.85 [-0.61, +2.62] | +0.07 [-1.52, +1.39] |
| B | -0.85 [-3.40, +1.55] | -0.17 [-1.79, +1.16] |
| C | -1.96 [-4.31, +0.04] | -2.23 [-4.76, -0.12] |

## Blind test of the limits of the check

Broken answers and distance alone give the same level as the points lost in 6 of 12 cases, are milder in 0 and stricter in 6.

| file | verdict | language | broken answers | distance | points lost |
|---|---|---|---|---|---|
| `Qwen3.5-4B-Noospress-2190MB-Fast` | careful | Vietnamese | +1.1 points [0.2, 2.3]: careful | 0.046 [0.045, 0.047]: good | -0.1 points [-1.7, 1.2]: good |
| `Qwen3.5-4B-Noospress-2190MB-Fast` | careful | English | +0.0 points [0.0, 0.0]: good | 0.039 [0.037, 0.040]: good | +0.1 points [-1.3, 1.7]: good |
| `Qwen3.5-4B-Noospress-2106MB-Fast` | good | Vietnamese | +0.5 points [0.0, 1.1]: good | 0.059 [0.058, 0.061]: good | +1.6 points [-0.7, 4.0]: good |
| `Qwen3.5-4B-Noospress-2106MB-Fast` | good | English | +0.0 points [0.0, 0.0]: good | 0.051 [0.049, 0.053]: good | +0.3 points [-1.1, 1.9]: good |
| `Qwen3.5-4B-Noospress-1760MB-Fast` | careful | Vietnamese | +0.0 points [-0.9, 0.9]: good | 0.166 [0.162, 0.170]: careful | +2.7 points [0.8, 5.1]: good |
| `Qwen3.5-4B-Noospress-1760MB-Fast` | careful | English | +0.2 points [0.0, 0.7]: good | 0.148 [0.144, 0.154]: careful | +2.4 points [0.3, 4.8]: good |
| `Qwen3.5-4B-Q4_K_M` | good | Vietnamese | +0.5 points [0.0, 1.1]: good | 0.020 [0.019, 0.020]: good | +0.8 points [0.2, 1.6]: good |
| `Qwen3.5-4B-Q4_K_M` | good | English | +0.0 points [0.0, 0.0]: good | 0.015 [0.014, 0.015]: good | +0.2 points [-0.1, 0.4]: good |
| `Qwen3.5-4B-Q3_K_S` | careful | Vietnamese | -0.2 points [-1.1, 0.7]: good | 0.121 [0.117, 0.126]: careful | +0.2 points [-0.6, 1.2]: good |
| `Qwen3.5-4B-Q3_K_S` | careful | English | +0.0 points [0.0, 0.0]: good | 0.089 [0.085, 0.093]: careful | -1.0 points [-3.6, 1.2]: good |
| `Qwen3.5-4B-UD-IQ2_M` | do not use | Vietnamese | +0.9 points [-0.5, 2.3]: good | 0.281 [0.273, 0.290]: do not use | +5.3 points [2.3, 8.2]: careful |
| `Qwen3.5-4B-UD-IQ2_M` | do not use | English | +0.9 points [0.2, 1.8]: good | 0.197 [0.188, 0.206]: careful | +4.0 points [2.2, 6.1]: careful |

## Missing or inconsistent

Nothing.
