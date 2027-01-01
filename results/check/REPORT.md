# The stability rule, tried on 24 smaller files of Qwen3.5-2B

The rule and its limits are in [CONTRACT-3-check.md](../../CONTRACT-3-check.md), fixed before any flaw was counted. Every file is compared with the original (BF16) on the `test` half. In brackets: 95% interval. Broken answers are the share of flawed answers minus the share of the original.

| file | MB | verdict | broken answers, vi | broken answers, en | distance, vi | distance, en | points lost, vi | points lost, en |
|---|---|---|---|---|---|---|---|---|
| `unsloth-Q4_K_M` | 1281 | **good** | +0.9 points [-0.5, 2.5] | +0.0 points [0.0, 0.0] | 0.025 [0.024, 0.026] | 0.019 [0.018, 0.019] | +1.2 points [-1.5, 4.0] | +1.4 points [0.4, 2.9] |
| `unsloth-Q3_K_S` | 1031 | **do not use** | -0.5 points [-2.3, 1.4] | +1.1 points [0.2, 2.3] | 0.185 [0.180, 0.190] | 0.131 [0.127, 0.134] | +12.2 points [7.8, 16.0] | +8.7 points [5.9, 11.7] |
| `s1024-en` | 1024 | **careful** | +1.4 points [0.0, 3.0] | +0.0 points [0.0, 0.0] | 0.050 [0.049, 0.051] | 0.040 [0.039, 0.041] | +3.2 points [0.4, 6.1] | +3.3 points [1.6, 5.3] |
| `s1024-fast` | 1024 | **careful** | +0.9 points [-0.5, 2.3] | +0.0 points [0.0, 0.0] | 0.049 [0.048, 0.051] | 0.041 [0.040, 0.042] | +3.1 points [0.4, 5.7] | +3.5 points [1.0, 6.2] |
| `s1024-mix` | 1024 | **good** | +0.7 points [-0.7, 2.1] | +0.0 points [0.0, 0.0] | 0.048 [0.046, 0.049] | 0.039 [0.038, 0.041] | +1.1 points [-1.4, 3.4] | +2.6 points [0.5, 4.9] |
| `s1024-unsloth` | 1024 | **careful** | +1.4 points [0.2, 2.8] | +0.0 points [0.0, 0.0] | 0.050 [0.049, 0.051] | 0.041 [0.039, 0.042] | +2.6 points [0.2, 4.9] | +1.6 points [-0.4, 3.9] |
| `s1024-vi` | 1024 | **careful** | +1.6 points [0.5, 3.0] | +0.2 points [0.0, 0.7] | 0.048 [0.047, 0.050] | 0.040 [0.039, 0.041] | +3.3 points [0.5, 6.0] | +3.0 points [0.6, 5.7] |
| `s932-en` | 932 | **careful** | +0.9 points [-0.7, 2.8] | +1.4 points [0.5, 2.5] | 0.092 [0.090, 0.094] | 0.075 [0.073, 0.077] | +8.9 points [4.7, 13.3] | +6.2 points [3.5, 9.0] |
| `s932-fast` | 932 | **careful** | +1.4 points [-0.2, 3.0] | +0.0 points [0.0, 0.0] | 0.099 [0.097, 0.101] | 0.086 [0.083, 0.088] | +7.2 points [3.5, 10.8] | +4.5 points [2.6, 6.9] |
| `s932-mix` | 932 | **do not use** | +0.9 points [-0.7, 2.3] | +1.8 points [0.7, 3.2] | 0.085 [0.083, 0.087] | 0.074 [0.072, 0.076] | +10.9 points [7.2, 14.9] | +10.0 points [6.7, 13.5] |
| `s932-vi` | 932 | **do not use** | +0.0 points [-1.4, 1.4] | +2.1 points [0.9, 3.4] | 0.089 [0.087, 0.091] | 0.075 [0.074, 0.077] | +12.8 points [8.4, 17.2] | +8.8 points [5.9, 11.8] |
| `s932-unsloth` | 932 | **careful** | +0.5 points [-1.1, 2.3] | +0.7 points [0.0, 1.6] | 0.093 [0.091, 0.095] | 0.077 [0.075, 0.079] | +9.2 points [5.2, 13.5] | +5.8 points [3.5, 8.5] |
| `unsloth-UD-IQ3_XXS` | 932 | **do not use** | -0.7 points [-2.5, 1.1] | +1.6 points [0.5, 3.0] | 0.208 [0.203, 0.213] | 0.140 [0.135, 0.144] | +18.7 points [13.7, 23.8] | +13.0 points [9.2, 16.8] |
| `s860-unsloth` | 860 | **do not use** | +1.1 points [-0.9, 3.2] | +0.9 points [0.2, 1.8] | 0.140 [0.136, 0.144] | 0.132 [0.129, 0.135] | +12.6 points [8.7, 16.5] | +9.4 points [6.5, 12.8] |
| `s860-fast` | 860 | **careful** | +2.3 points [0.2, 4.4] | +0.2 points [0.0, 0.7] | 0.148 [0.144, 0.152] | 0.142 [0.139, 0.146] | +9.4 points [5.5, 13.4] | +5.0 points [2.8, 7.7] |
| `s860-mix` | 860 | **do not use** | +2.5 points [0.5, 4.6] | +4.1 points [2.3, 6.0] | 0.135 [0.132, 0.139] | 0.129 [0.126, 0.132] | +10.0 points [6.3, 13.7] | +10.2 points [6.7, 13.9] |
| `s860-en` | 860 | **do not use** | +3.2 points [1.1, 5.5] | +1.4 points [0.5, 2.8] | 0.140 [0.137, 0.144] | 0.129 [0.127, 0.132] | +12.3 points [8.0, 16.9] | +7.8 points [4.5, 11.1] |
| `s860-vi` | 860 | **do not use** | +3.9 points [1.6, 6.4] | +7.1 points [4.8, 9.7] | 0.138 [0.135, 0.141] | 0.128 [0.126, 0.131] | +18.5 points [14.1, 22.8] | +13.3 points [9.4, 16.9] |
| `unsloth-UD-IQ2_M` | 860 | **do not use** | +15.9 points [12.0, 20.0] | +10.3 points [7.6, 13.1] | 0.381 [0.371, 0.391] | 0.249 [0.242, 0.257] | +31.1 points [26.3, 36.0] | +29.7 points [25.6, 34.0] |
| `unsloth-UD-IQ2_XXS` | 768 | **do not use** | +55.2 points [50.3, 59.5] | +51.7 points [46.9, 56.6] | 1.063 [1.039, 1.085] | 0.632 [0.614, 0.651] | +53.2 points [48.5, 57.2] | +56.0 points [51.6, 60.4] |
| `s768-mix` | 768 | **do not use** | +4.6 points [2.1, 7.1] | +2.3 points [0.9, 3.7] | 0.223 [0.218, 0.229] | 0.204 [0.199, 0.209] | +17.6 points [13.7, 21.6] | +18.5 points [14.6, 22.9] |
| `s768-unsloth` | 768 | **do not use** | +3.4 points [0.9, 5.8] | +1.1 points [0.2, 2.3] | 0.241 [0.236, 0.247] | 0.205 [0.201, 0.210] | +21.1 points [16.7, 25.5] | +14.1 points [11.0, 17.7] |
| `s768-en` | 768 | **do not use** | +3.2 points [0.7, 5.7] | +5.7 points [3.7, 8.0] | 0.239 [0.234, 0.244] | 0.204 [0.200, 0.209] | +21.1 points [16.9, 25.6] | +24.8 points [20.2, 29.4] |
| `s768-vi` | 768 | **do not use** | +4.1 points [1.6, 6.9] | +4.4 points [2.5, 6.2] | 0.222 [0.217, 0.227] | 0.202 [0.197, 0.207] | +19.9 points [15.9, 24.6] | +18.9 points [15.1, 23.0] |

## Do the signals without an answer key say the same?

Broken answers and distance alone give the same level as the points lost in 27 of 48 cases (24 files, 2 languages). They are stricter in 1 and milder in 20.

| file | language | without answer key | points lost |
|---|---|---|---|
| `unsloth-Q3_K_S` | Vietnamese | careful | do not use |
| `s1024-en` | English | good | careful |
| `s1024-fast` | English | good | careful |
| `s1024-fast` | Vietnamese | good | careful |
| `s1024-unsloth` | Vietnamese | careful | good |
| `s932-mix` | English | careful | do not use |
| `s932-mix` | Vietnamese | careful | do not use |
| `s932-vi` | Vietnamese | careful | do not use |
| `unsloth-UD-IQ3_XXS` | English | careful | do not use |
| `unsloth-UD-IQ3_XXS` | Vietnamese | careful | do not use |
| `s860-unsloth` | Vietnamese | careful | do not use |
| `s860-mix` | English | careful | do not use |
| `s860-en` | Vietnamese | careful | do not use |
| `s860-vi` | Vietnamese | careful | do not use |
| `s768-mix` | English | careful | do not use |
| `s768-mix` | Vietnamese | careful | do not use |
| `s768-unsloth` | English | careful | do not use |
| `s768-unsloth` | Vietnamese | careful | do not use |
| `s768-en` | Vietnamese | careful | do not use |
| `s768-vi` | English | careful | do not use |
| `s768-vi` | Vietnamese | careful | do not use |

## Flaws by kind

Number of answers with the flaw, of 435 in Vietnamese and 435 in English. An answer can have more than one.

| file | empty, vi | empty, en | endless, vi | endless, en | format, vi | format, en | language, vi | language, en | loop, vi | loop, en |
|---|---|---|---|---|---|---|---|---|---|---|
| `bf16` | 0 | 0 | 0 | 0 | 0 | 0 | 11 | 0 | 1 | 0 |
| `unsloth-Q4_K_M` | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 0 | 1 | 0 |
| `unsloth-Q3_K_S` | 0 | 0 | 1 | 0 | 0 | 0 | 7 | 2 | 2 | 3 |
| `s1024-en` | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 0 | 1 | 0 |
| `s1024-fast` | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 0 | 1 | 0 |
| `s1024-mix` | 0 | 0 | 0 | 0 | 0 | 0 | 14 | 0 | 1 | 0 |
| `s1024-unsloth` | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 0 | 1 | 0 |
| `s1024-vi` | 0 | 0 | 0 | 0 | 0 | 0 | 18 | 0 | 1 | 1 |
| `s932-en` | 0 | 0 | 0 | 0 | 0 | 0 | 16 | 6 | 1 | 0 |
| `s932-fast` | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 0 | 3 | 0 |
| `s932-mix` | 0 | 0 | 0 | 0 | 0 | 0 | 13 | 8 | 3 | 0 |
| `s932-vi` | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 8 | 2 | 1 |
| `s932-unsloth` | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 3 | 2 | 0 |
| `unsloth-UD-IQ3_XXS` | 0 | 0 | 0 | 1 | 1 | 3 | 6 | 4 | 3 | 1 |
| `s860-unsloth` | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 4 | 2 | 0 |
| `s860-fast` | 0 | 0 | 2 | 0 | 0 | 0 | 16 | 1 | 4 | 0 |
| `s860-mix` | 0 | 0 | 0 | 1 | 0 | 1 | 18 | 13 | 5 | 3 |
| `s860-en` | 0 | 0 | 0 | 1 | 3 | 0 | 15 | 5 | 8 | 0 |
| `s860-vi` | 0 | 0 | 0 | 0 | 0 | 0 | 17 | 28 | 12 | 3 |
| `unsloth-UD-IQ2_M` | 0 | 0 | 10 | 1 | 7 | 14 | 11 | 0 | 59 | 44 |
| `unsloth-UD-IQ2_XXS` | 8 | 0 | 5 | 22 | 0 | 1 | 76 | 20 | 172 | 193 |
| `s768-mix` | 1 | 0 | 2 | 0 | 5 | 2 | 13 | 0 | 12 | 8 |
| `s768-unsloth` | 0 | 0 | 3 | 1 | 0 | 1 | 19 | 0 | 6 | 3 |
| `s768-en` | 0 | 0 | 5 | 1 | 4 | 18 | 10 | 2 | 9 | 8 |
| `s768-vi` | 0 | 0 | 5 | 2 | 2 | 0 | 14 | 4 | 9 | 13 |

An example of a language flaw: a Vietnamese translation with Chinese words in it. The original does this too, so only the difference counts.

## Missing

Nothing.
