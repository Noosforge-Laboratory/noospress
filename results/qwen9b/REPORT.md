# Qwen3.5-9B

Rule: [CONTRACT-5-qwen9b.md](../../CONTRACT-5-qwen9b.md), fixed before the first result. All files of ours were made with `noospress press`, nothing adjusted by hand.

## Which files are published

|  | file | published | verdict of the check | writing speed, of the usual 4-bit | why |
|---|---|---|---|---|---|
| A | `Qwen3.5-9B-Noospress-4540MB-Fast` | **yes** | good | 95% | all conditions met |
| B | `Qwen3.5-9B-Noospress-4316MB-Fast` | **yes** | careful | 97% | all conditions met |
| C | `Qwen3.5-9B-Noospress-3649MB-Fast` | **yes** | careful | 104% | all conditions met |

## Scores

Test half. Speed and memory: Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads, mean of 4 rounds.

| file | MB | four tasks, vi | four tasks, en | distance, vi | distance, en | writing, tokens/s | prompt, tokens/s | peak memory, MB |
|---|---|---|---|---|---|---|---|---|
| `Original, BF16` | 17920.7 | 87.5 | 88.8 | 0 | 0 |  |  |  |
| `Qwen3.5-9B-Noospress-4540MB-Fast` | 4539.9 | 86.0 | 88.1 | 0.038 | 0.034 | 3.3 | 9.2 | 5061 |
| `Qwen3.5-9B-Noospress-4316MB-Fast` | 4315.9 | 86.3 | 88.1 | 0.063 | 0.055 | 3.4 | 9.0 | 5028 |
| `Qwen3.5-9B-Noospress-3649MB-Fast` | 3648.9 | 85.5 | 86.8 | 0.127 | 0.115 | 3.6 | 9.4 | 4388 |
| `Qwen3.5-9B-Q4_K_M` | 5680.5 | 86.4 | 88.8 | 0.013 | 0.011 | 3.5 | 12.5 | 8605 |
| `Qwen3.5-9B-Q3_K_S` | 4316.9 | 84.9 | 86.7 | 0.104 | 0.087 | 3.4 | 8.9 | 4733 |
| `Qwen3.5-9B-UD-IQ2_M` | 3649.4 | 82.3 | 87.7 | 0.178 | 0.140 | 1.9 | 10.2 | 3844 |

| file | reading, vi | reading, en | translation, vi | translation, en | tools, vi | tools, en | longdoc, vi | longdoc, en |
|---|---|---|---|---|---|---|---|---|
| `Original, BF16` | 90.0 | 94.7 | 59.9 | 62.9 | 100.0 | 100.0 | 100.0 | 97.5 |
| `Qwen3.5-9B-Noospress-4540MB-Fast` | 90.3 | 94.7 | 60.0 | 62.8 | 98.6 | 100.0 | 95.0 | 95.0 |
| `Qwen3.5-9B-Noospress-4316MB-Fast` | 90.0 | 94.8 | 60.1 | 62.6 | 100.0 | 100.0 | 95.0 | 95.0 |
| `Qwen3.5-9B-Noospress-3649MB-Fast` | 88.0 | 92.5 | 59.9 | 62.4 | 94.3 | 100.0 | 100.0 | 92.5 |
| `Qwen3.5-9B-Q4_K_M` | 89.4 | 94.8 | 60.0 | 62.9 | 98.6 | 100.0 | 97.5 | 97.5 |
| `Qwen3.5-9B-Q3_K_S` | 87.7 | 92.3 | 59.9 | 62.1 | 97.1 | 100.0 | 95.0 | 92.5 |
| `Qwen3.5-9B-UD-IQ2_M` | 78.0 | 90.7 | 59.3 | 62.7 | 94.3 | 100.0 | 97.5 | 97.5 |

## Against Unsloth's file, with intervals

| ours | against | language | distance | reading | translation | tools | longdoc |
|---|---|---|---|---|---|---|---|
| A | unsloth-Q3_K_S | Vietnamese | -64% [-65, -63] | +2.7 [+1.0, +4.4] | +0.0 [-0.3, +0.4] | +1.4 [-2.9, +5.7] | +0.0 [-7.5, +7.5] |
| A | unsloth-Q3_K_S | English | -61% [-62, -59] | +2.3 [+1.1, +3.7] | +0.6 [+0.3, +1.0] | +0.0 [+0.0, +0.0] | +2.5 [+0.0, +7.5] |
| B | unsloth-Q3_K_S | Vietnamese | -39% [-41, -38] | +2.3 [+0.7, +4.1] | +0.2 [-0.2, +0.5] | +2.9 [+0.0, +7.1] | +0.0 [-7.5, +7.5] |
| B | unsloth-Q3_K_S | English | -37% [-39, -35] | +2.5 [+1.2, +3.8] | +0.5 [+0.2, +0.8] | +0.0 [+0.0, +0.0] | +2.5 [+0.0, +7.5] |
| C | unsloth-UD-IQ2_M | Vietnamese | -28% [-30, -26] | +10.0 [+7.0, +12.9] | +0.5 [+0.1, +1.0] | +0.0 [-7.1, +7.1] | +2.5 [+0.0, +7.5] |
| C | unsloth-UD-IQ2_M | English | -18% [-20, -15] | +1.8 [-0.2, +3.8] | -0.3 [-0.7, +0.1] | +0.0 [+0.0, +0.0] | -5.0 [-12.5, +0.0] |

## Points lost against the usual 4-bit

Mean of the four tasks. The promise was at most 1 point at 20% less size (file A).

| file | Vietnamese | English |
|---|---|---|
| A | -0.39 [-2.16, +1.10] | -0.69 [-2.11, +0.16] |
| B | -0.08 [-1.68, +1.28] | -0.69 [-2.13, +0.20] |
| C | -0.81 [-2.84, +1.28] | -1.96 [-3.88, -0.52] |

## Blind test of the limits of the check

Broken answers and distance alone give the same level as the points lost in 6 of 12 cases, are milder in 0 and stricter in 6.

| file | verdict | language | broken answers | distance | points lost |
|---|---|---|---|---|---|
| `Qwen3.5-9B-Noospress-4540MB-Fast` | good | Vietnamese | -0.5 points [-1.4, 0.2]: good | 0.038 [0.037, 0.039]: good | +1.5 points [-0.1, 3.7]: good |
| `Qwen3.5-9B-Noospress-4540MB-Fast` | good | English | +0.0 points [0.0, 0.0]: good | 0.034 [0.032, 0.036]: good | +0.7 points [-0.2, 2.1]: good |
| `Qwen3.5-9B-Noospress-4316MB-Fast` | careful | Vietnamese | +0.0 points [-0.9, 0.9]: good | 0.063 [0.061, 0.066]: careful | +1.2 points [-0.3, 3.3]: good |
| `Qwen3.5-9B-Noospress-4316MB-Fast` | careful | English | +0.0 points [0.0, 0.0]: good | 0.055 [0.052, 0.058]: good | +0.7 points [-0.2, 2.1]: good |
| `Qwen3.5-9B-Noospress-3649MB-Fast` | careful | Vietnamese | -0.5 points [-1.6, 0.7]: good | 0.127 [0.123, 0.132]: careful | +1.9 points [0.6, 3.5]: good |
| `Qwen3.5-9B-Noospress-3649MB-Fast` | careful | English | +0.0 points [0.0, 0.0]: good | 0.115 [0.111, 0.120]: careful | +1.9 points [0.5, 3.9]: good |
| `Qwen3.5-9B-Q4_K_M` | good | Vietnamese | +0.2 points [-0.7, 1.1]: good | 0.013 [0.012, 0.013]: good | +1.1 points [0.1, 2.9]: good |
| `Qwen3.5-9B-Q4_K_M` | good | English | +0.0 points [0.0, 0.0]: good | 0.011 [0.010, 0.012]: good | -0.0 points [-0.3, 0.2]: good |
| `Qwen3.5-9B-Q3_K_S` | careful | Vietnamese | +1.1 points [0.2, 2.3]: careful | 0.104 [0.101, 0.108]: careful | +2.5 points [0.8, 4.7]: good |
| `Qwen3.5-9B-Q3_K_S` | careful | English | +0.0 points [0.0, 0.0]: good | 0.087 [0.083, 0.091]: careful | +2.0 points [0.6, 4.0]: good |
| `Qwen3.5-9B-UD-IQ2_M` | careful | Vietnamese | -0.9 points [-2.1, 0.0]: good | 0.178 [0.172, 0.185]: careful | +5.2 points [3.4, 7.4]: careful |
| `Qwen3.5-9B-UD-IQ2_M` | careful | English | +0.0 points [0.0, 0.0]: good | 0.140 [0.133, 0.148]: careful | +1.1 points [-0.7, 3.0]: good |

## Missing or inconsistent

Nothing.
