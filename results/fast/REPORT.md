# Noospress step 2: small and fast on a CPU

The rule is in [CONTRACT-2-fast.md](../../CONTRACT-2-fast.md): write at 90% or more of the speed of Q4_K_M, and be better than Unsloth's file of the same size.

| build | verdict | writing speed, of Q4_K_M | compared with | Vietnamese KLD | English KLD | why |
|---|---|---|---|---|---|---|
| `s1024-fast` | **publish** | 102% | `unsloth-Q3_K_S` | -73.3% | -68.6% | both conditions met |
| `s932-fast` | **publish** | 109% | `unsloth-UD-IQ3_XXS` | -52.5% | -38.5% | both conditions met |
| `s860-fast` | **publish** | 105% | `unsloth-UD-IQ2_M` | -61.1% | -42.9% | both conditions met |

## The price of speed

Fast file minus the step 1 file of the same size, on test. KLD in percent, tasks in points.

| size | language | KLD | reading | translation | tools | longdoc |
|---|---|---|---|---|---|---|
| s1024 | Vietnamese | +4% | -0.8 [-3.0, +1.3] | +0.0 [-0.3, +0.3] | -7.1 [-15.7, +1.4] | +0.0 [+0.0, +0.0] |
| s1024 | English | +4% | -0.2 [-1.8, +1.5] | +0.6 [+0.3, +1.0] | -1.4 [-10.0, +7.1] | -2.5 [-7.5, +0.0] |
| s932 | Vietnamese | +16% | +5.7 [+2.3, +9.0] | -0.4 [-1.1, +0.4] | +7.1 [-5.7, +20.0] | +2.5 [-5.0, +10.0] |
| s932 | English | +16% | +0.3 [-2.6, +3.3] | +0.2 [-0.6, +1.1] | +21.4 [+10.0, +32.9] | +0.0 [-10.0, +10.0] |
| s860 | Vietnamese | +9% | +5.2 [+1.8, +8.4] | +0.3 [-0.5, +0.9] | -5.7 [-21.4, +10.0] | +2.5 [-5.0, +10.1] |
| s860 | English | +10% | +2.7 [+0.0, +5.3] | +0.9 [-0.1, +1.9] | +17.1 [+7.1, +27.1] | +0.0 [-10.0, +10.0] |

## The promise

At least 20% lighter than Q4_K_M and at most 1 point lost in each language (mean of the four tasks).

| build | size | Vietnamese | English | promise |
|---|---|---|---|---|
| `s1024-fast` | 20.1% lighter | -1.84 [-5.12, +1.44] | -2.04 [-4.86, +0.70] | broken |
| `s932-fast` | 27.2% lighter | -5.99 [-9.70, -2.18] | -3.09 [-5.45, -0.93] | broken |
| `s860-fast` | 32.9% lighter | -8.20 [-12.59, -3.72] | -3.60 [-6.15, -1.38] | broken |

## Scores and speed

Test half. Speed and memory: `llama-bench`, 4 threads, all in one session.

| build | MB | KLD vi | four tasks vi | KLD en | four tasks en | writing, tokens/s | prompt, tokens/s | peak memory, MB |
|---|---|---|---|---|---|---|---|---|
| `bf16` | 3775.7 | 0.0000 | 75.1 | 0.0000 | 83.9 |  |  |  |
| `unsloth-Q4_K_M` | 1280.8 | 0.0249 | 73.9 | 0.0187 | 82.5 | 12.1 | 43.8 | 1971 |
| `s1024-fast` | 1023.9 | 0.0494 | 72.1 | 0.0410 | 80.5 | 12.3 | 46.8 | 1492 |
| `s1024-mix` | 1023.9 | 0.0475 | 74.1 | 0.0394 | 81.3 | 9.5 | 46.5 | 1491 |
| `unsloth-Q3_K_S` | 1030.9 | 0.1847 | 62.9 | 0.1306 | 75.3 | 12.4 | 48.1 | 1250 |
| `s932-fast` | 931.9 | 0.0989 | 67.9 | 0.0859 | 79.4 | 13.1 | 48.0 | 1398 |
| `s932-mix` | 931.9 | 0.0854 | 64.2 | 0.0738 | 73.9 | 6.7 | 48.6 | 1400 |
| `unsloth-UD-IQ3_XXS` | 931.8 | 0.2080 | 56.5 | 0.1396 | 70.9 | 6.4 | 50.3 | 1108 |
| `s860-fast` | 859.9 | 0.1481 | 65.7 | 0.1425 | 78.9 | 12.7 | 48.2 | 1037 |
| `s860-mix` | 859.9 | 0.1354 | 65.2 | 0.1291 | 73.7 | 6.6 | 48.4 | 1040 |
| `unsloth-UD-IQ2_M` | 859.9 | 0.3805 | 44.0 | 0.2494 | 54.3 | 7.2 | 47.0 | 1036 |

Processor: Intel(R) Xeon(R) CPU @ 2.20GHz.

## Missing or inconsistent

Nothing.
