# Noospress step 1: results

**Go on.** 4 of 4 points are a win with the guard; the rule asks for 2.

**The promise is broken** (at least 20% lighter than Q4_K_M and at most 1 point lost per language, at s1024, build `s1024-mix`).

Size: 20.06% lighter than Q4_K_M. Change in points, the mean of the four tasks, with its 95% interval:

|  | next to Q4_K_M (decides) | next to BF16 |
|---|---|---|
| Vietnamese | +0.15 [-2.75, +3.16] | -1.07 [-3.43, +1.35] |
| English | -1.18 [-3.30, +1.06] | -2.62 [-4.84, -0.36] |

## The four points

The matrix is picked on dev: the lowest Vietnamese KLD among those with English KLD at most 2% above Unsloth's, or the lowest Vietnamese KLD if none has that. Everything else in this table is measured on test, next to Unsloth's file. Negative KLD is better.

| point | pick | Unsloth's file | Vietnamese KLD, difference | English KLD, relative | result | why |
|---|---|---|---|---|---|---|
| s768 | `s768-mix` | `unsloth-UD-IQ2_XXS` | -0.8397 [-0.8601, -0.8187] | -67.8% [-68.5, -67.0] | **win** | all conditions met |
| s860 | `s860-mix` | `unsloth-UD-IQ2_M` | -0.2451 [-0.2537, -0.2369] | -48.2% [-49.5, -46.9] | **win** | all conditions met |
| s932 | `s932-mix` | `unsloth-UD-IQ3_XXS` | -0.1226 [-0.1270, -0.1184] | -47.2% [-48.3, -45.9] | **win** | all conditions met |
| s1024 | `s1024-mix` | `unsloth-Q3_K_S` | -0.1372 [-0.1414, -0.1331] | -69.8% [-70.5, -69.1] | **win** | all conditions met |

Dev KLD, used for the pick only:

| point | language | en | vi | mix | Unsloth's file |
|---|---|---|---|---|---|
| s768 | Vietnamese | 0.2376 | 0.2239 | 0.2226 |  |
| s768 | English | 0.2119 | 0.2063 | 0.2078 | 0.6503 |
| s860 | Vietnamese | 0.1404 | 0.1377 | 0.1357 |  |
| s860 | English | 0.1334 | 0.1322 | 0.1328 | 0.2605 |
| s932 | Vietnamese | 0.0928 | 0.0887 | 0.0864 |  |
| s932 | English | 0.0793 | 0.0799 | 0.0774 | 0.1492 |
| s1024 | Vietnamese | 0.0507 | 0.0479 | 0.0479 |  |
| s1024 | English | 0.0410 | 0.0412 | 0.0405 | 0.1350 |

Points gained or lost next to Unsloth's file, on test:

| point | language | reading | translation | tools | longdoc |
|---|---|---|---|---|---|
| s768 | Vietnamese | +6.3 [+0.8, +11.7] | +26.4 [+24.5, +28.3] | +57.1 [+45.7, +68.6] | +52.5 [+37.5, +67.5] |
| s768 | English | +12.6 [+6.8, +18.4] | +22.3 [+20.3, +24.2] | +72.9 [+61.4, +82.9] | +42.5 [+25.0, +60.0] |
| s860 | Vietnamese | +2.8 [-1.7, +7.3] | +4.6 [+3.4, +5.8] | +57.1 [+45.7, +68.6] | +20.0 [+5.0, +35.0] |
| s860 | English | +13.8 [+9.3, +18.3] | +1.2 [+0.0, +2.3] | +52.9 [+40.0, +65.7] | +10.0 [-2.5, +25.0] |
| s932 | Vietnamese | -1.7 [-5.7, +2.5] | +1.9 [+1.2, +2.6] | +25.7 [+11.4, +40.0] | +5.0 [-10.0, +20.0] |
| s932 | English | +0.7 [-2.3, +3.6] | +1.7 [+0.7, +2.6] | +7.1 [-7.1, +22.9] | +2.5 [-5.0, +10.0] |
| s1024 | Vietnamese | +5.3 [+2.2, +8.4] | +1.8 [+1.2, +2.4] | +40.0 [+28.6, +51.4] | -2.5 [-12.5, +5.0] |
| s1024 | English | +5.7 [+2.7, +8.6] | +0.7 [+0.1, +1.3] | +12.9 [+1.4, +24.3] | +5.0 [+0.0, +12.5] |

## All builds, on test

KLD is the distance to BF16 in nats, lower is better. Tasks are points from 0 to 100, translation is chrF++. `-unsloth` builds use Unsloth's matrix with our recipe.

### Vietnamese

| build | MB | KLD | reading | translation | tools | longdoc |
|---|---|---|---|---|---|---|
| `bf16` | 3775.7 | 0.0000 | 72.7 | 54.6 | 85.7 | 87.5 |
| `unsloth-Q4_K_M` | 1280.8 | 0.0249 | 71.7 | 54.7 | 84.3 | 85.0 |
| `unsloth-UD-IQ2_XXS` | 768.3 | 1.0628 | 40.3 | 25.2 | 0.0 | 22.5 |
| `unsloth-UD-IQ2_M` | 859.9 | 0.3805 | 56.7 | 48.7 | 5.7 | 65.0 |
| `unsloth-UD-IQ3_XXS` | 931.8 | 0.2080 | 61.1 | 51.9 | 32.9 | 80.0 |
| `unsloth-Q3_K_S` | 1030.9 | 0.1847 | 63.9 | 52.4 | 42.9 | 92.5 |
| `s768-en` | 767.9 | 0.2386 | 53.2 | 51.6 | 51.4 | 60.0 |
| `s768-vi` | 767.9 | 0.2219 | 46.8 | 51.2 | 52.9 | 70.0 |
| `s768-mix` | 767.9 | 0.2232 | 46.6 | 51.6 | 57.1 | 75.0 |
| `s768-unsloth` | 767.9 | 0.2413 | 39.3 | 52.0 | 60.0 | 65.0 |
| `s860-en` | 859.9 | 0.1401 | 56.6 | 53.8 | 58.6 | 82.5 |
| `s860-vi` | 859.9 | 0.1380 | 55.1 | 53.7 | 32.9 | 85.0 |
| `s860-mix` | 859.9 | 0.1354 | 59.6 | 53.2 | 62.9 | 85.0 |
| `s860-unsloth` | 859.9 | 0.1397 | 54.7 | 53.5 | 57.1 | 85.0 |
| `s932-en` | 931.9 | 0.0917 | 59.6 | 54.2 | 68.6 | 82.5 |
| `s932-vi` | 931.9 | 0.0890 | 61.6 | 54.2 | 48.6 | 85.0 |
| `s932-mix` | 931.9 | 0.0854 | 59.4 | 53.8 | 58.6 | 85.0 |
| `s932-unsloth` | 931.9 | 0.0931 | 63.7 | 53.3 | 64.3 | 82.5 |
| `s1024-en` | 1023.9 | 0.0501 | 67.1 | 54.4 | 81.4 | 85.0 |
| `s1024-vi` | 1023.9 | 0.0484 | 66.6 | 53.8 | 77.1 | 90.0 |
| `s1024-mix` | 1023.9 | 0.0475 | 69.2 | 54.2 | 82.9 | 90.0 |
| `s1024-unsloth` | 1023.9 | 0.0501 | 66.2 | 54.0 | 80.0 | 90.0 |

### English

| build | MB | KLD | reading | translation | tools | longdoc |
|---|---|---|---|---|---|---|
| `bf16` | 3775.7 | 0.0000 | 84.4 | 57.8 | 98.6 | 95.0 |
| `unsloth-Q4_K_M` | 1280.8 | 0.0187 | 83.2 | 57.5 | 94.3 | 95.0 |
| `unsloth-UD-IQ2_XXS` | 768.3 | 0.6323 | 42.8 | 33.8 | 0.0 | 35.0 |
| `unsloth-UD-IQ2_M` | 859.9 | 0.2494 | 62.1 | 55.0 | 20.0 | 80.0 |
| `unsloth-UD-IQ3_XXS` | 931.8 | 0.1396 | 76.9 | 55.4 | 61.4 | 90.0 |
| `unsloth-Q3_K_S` | 1030.9 | 0.1306 | 76.2 | 56.7 | 75.7 | 92.5 |
| `s768-en` | 767.9 | 0.2045 | 54.6 | 55.8 | 48.6 | 77.5 |
| `s768-vi` | 767.9 | 0.2019 | 50.2 | 55.7 | 74.3 | 80.0 |
| `s768-mix` | 767.9 | 0.2038 | 55.4 | 56.1 | 72.9 | 77.5 |
| `s768-unsloth` | 767.9 | 0.2053 | 54.9 | 56.5 | 82.9 | 85.0 |
| `s860-en` | 859.9 | 0.1293 | 80.7 | 57.2 | 74.3 | 92.5 |
| `s860-vi` | 859.9 | 0.1284 | 74.2 | 54.5 | 61.4 | 92.5 |
| `s860-mix` | 859.9 | 0.1291 | 75.9 | 56.2 | 72.9 | 90.0 |
| `s860-unsloth` | 859.9 | 0.1320 | 78.2 | 56.7 | 75.7 | 87.5 |
| `s932-en` | 931.9 | 0.0750 | 75.7 | 57.4 | 82.9 | 95.0 |
| `s932-vi` | 931.9 | 0.0755 | 76.2 | 57.5 | 74.3 | 92.5 |
| `s932-mix` | 931.9 | 0.0738 | 77.5 | 57.1 | 68.6 | 92.5 |
| `s932-unsloth` | 931.9 | 0.0768 | 76.5 | 57.4 | 88.6 | 90.0 |
| `s1024-en` | 1023.9 | 0.0400 | 81.4 | 57.6 | 88.6 | 95.0 |
| `s1024-vi` | 1023.9 | 0.0398 | 82.9 | 57.3 | 88.6 | 95.0 |
| `s1024-mix` | 1023.9 | 0.0394 | 81.9 | 57.4 | 88.6 | 97.5 |
| `s1024-unsloth` | 1023.9 | 0.0405 | 82.5 | 57.4 | 94.3 | 95.0 |

## Speed on machines without a GPU

This does not change the verdict. Speeds are compared only between runs with the same CPU model and the same number of threads.

| build | MB | prompt, tokens/s | writing, tokens/s | peak memory, MB | CPU | next to Unsloth's file | next to Q4_K_M |
|---|---|---|---|---|---|---|---|
| `bf16` | 3775.7 | missing | missing | missing | missing |  |  |
| `unsloth-Q4_K_M` | 1280.8 | 57.6 ± 0.5 | 12.4 ± 0.2 | 1971 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |  |  |
| `unsloth-UD-IQ2_XXS` | 768.3 | 50.0 ± 0.5 | 7.7 ± 0.0 | 1000 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |  | **Smaller but slower than Q4_K_M**: reading the prompt 13% slower, writing 38% slower. |
| `unsloth-UD-IQ2_M` | 859.9 | 47.1 ± 0.3 | 7.3 ± 0.0 | 1035 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |  | **Smaller but slower than Q4_K_M**: reading the prompt 18% slower, writing 41% slower. |
| `unsloth-UD-IQ3_XXS` | 931.8 | 49.0 ± 0.3 | 6.7 ± 0.0 | 1107 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |  | **Smaller but slower than Q4_K_M**: reading the prompt 15% slower, writing 46% slower. |
| `unsloth-Q3_K_S` | 1030.9 | 42.8 ± 0.2 | 12.0 ± 0.2 | 1248 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |  | **Smaller but slower than Q4_K_M**: reading the prompt 26% slower. |
| `s768-en` | 767.9 | 47.6 ± 0.3 | 6.4 ± 0.0 | 945 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.95x, writing 0.84x | **Smaller but slower than Q4_K_M**: reading the prompt 17% slower, writing 48% slower. |
| `s768-vi` | 767.9 | 48.3 ± 0.3 | 6.5 ± 0.0 | 945 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.97x, writing 0.84x | **Smaller but slower than Q4_K_M**: reading the prompt 16% slower, writing 48% slower. |
| `s768-mix` | 767.9 | 49.4 ± 0.2 | 6.6 ± 0.1 | 945 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.99x, writing 0.86x | **Smaller but slower than Q4_K_M**: reading the prompt 14% slower, writing 46% slower. |
| `s768-unsloth` | 767.9 | 47.0 ± 0.8 | 6.5 ± 0.0 | 945 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.94x, writing 0.84x | **Smaller but slower than Q4_K_M**: reading the prompt 18% slower, writing 48% slower. |
| `s860-en` | 859.9 | 47.1 ± 0.4 | 7.1 ± 0.0 | 1039 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.00x, writing 0.96x | **Smaller but slower than Q4_K_M**: reading the prompt 18% slower, writing 43% slower. |
| `s860-vi` | 859.9 | 46.3 ± 0.5 | 7.1 ± 0.1 | 1048 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.98x, writing 0.97x | **Smaller but slower than Q4_K_M**: reading the prompt 20% slower, writing 42% slower. |
| `s860-mix` | 859.9 | 47.8 ± 0.2 | 7.2 ± 0.1 | 1040 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.01x, writing 0.98x | **Smaller but slower than Q4_K_M**: reading the prompt 17% slower, writing 42% slower. |
| `s860-unsloth` | 859.9 | 46.9 ± 0.5 | 7.2 ± 0.0 | 1039 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.00x, writing 0.98x | **Smaller but slower than Q4_K_M**: reading the prompt 19% slower, writing 42% slower. |
| `s932-en` | 931.9 | 46.0 ± 0.4 | 7.2 ± 0.1 | 1396 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.94x, writing 1.07x | **Smaller but slower than Q4_K_M**: reading the prompt 20% slower, writing 42% slower. |
| `s932-vi` | 931.9 | 48.5 ± 0.6 | 7.4 ± 0.1 | 1406 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.99x, writing 1.10x | **Smaller but slower than Q4_K_M**: reading the prompt 16% slower, writing 40% slower. |
| `s932-mix` | 931.9 | 48.5 ± 0.3 | 7.5 ± 0.0 | 1400 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.99x, writing 1.11x | **Smaller but slower than Q4_K_M**: reading the prompt 16% slower, writing 40% slower. |
| `s932-unsloth` | 931.9 | 46.8 ± 0.1 | 7.2 ± 0.0 | 1395 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 0.96x, writing 1.07x | **Smaller but slower than Q4_K_M**: reading the prompt 19% slower, writing 42% slower. |
| `s1024-en` | 1023.9 | 44.9 ± 0.3 | 9.7 ± 0.1 | 1496 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.05x, writing 0.81x | **Smaller but slower than Q4_K_M**: reading the prompt 22% slower, writing 22% slower. |
| `s1024-vi` | 1023.9 | 44.5 ± 0.3 | 9.8 ± 0.1 | 1501 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.04x, writing 0.82x | **Smaller but slower than Q4_K_M**: reading the prompt 23% slower, writing 20% slower. |
| `s1024-mix` | 1023.9 | 44.2 ± 0.2 | 9.7 ± 0.1 | 1491 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.03x, writing 0.81x | **Smaller but slower than Q4_K_M**: reading the prompt 23% slower, writing 21% slower. |
| `s1024-unsloth` | 1023.9 | 44.9 ± 0.2 | 9.5 ± 0.1 | 1488 | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | prompt 1.05x, writing 0.80x | **Smaller but slower than Q4_K_M**: reading the prompt 22% slower, writing 23% slower. |

## Missing, failed or inconsistent

Nothing.

## Method

- Intervals: paired bootstrap, 10000 draws, seed 20261231, 95% percentile interval. KLD is resampled by block of 512 tokens, tasks by item, items about the same passage or document together.
- Win: the interval of the Vietnamese KLD difference is fully below 0. Guard: the upper end of the English KLD ratio is at most 1.02, and no task in a language has an interval fully below 0.
- The guard makes 8 task comparisons at each point without a correction, as the rule is written.
- KLD blocks in each language: 40 dev and 80 test.
