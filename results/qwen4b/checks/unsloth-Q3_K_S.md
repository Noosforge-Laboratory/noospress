# Qwen3.5-4B-Q3_K_S.gguf

**Verdict: careful, because of distance (en), distance (vi)**

Compared with `Qwen3.5-4B-BF16.gguf`, 75% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.089 [0.085, 0.093] | careful | 0.06 | 0.25 |
| points lost | English | -1.0 points [-3.6, 1.2] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | -0.2 points [-1.1, 0.7] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.121 [0.117, 0.126] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +0.2 points [-0.6, 1.2] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 91.0 | 92.5 | 601 |
| translation | English | 61.2 | 61.3 | 325 |
| tools | English | 98.6 | 98.6 | 70 |
| longdoc | English | 95.0 | 97.5 | 40 |
| reading | Vietnamese | 84.9 | 85.9 | 601 |
| translation | Vietnamese | 58.2 | 57.9 | 325 |
| tools | Vietnamese | 98.6 | 97.1 | 70 |
| longdoc | Vietnamese | 95.0 | 95.0 | 40 |

Flaws found:

- language, Vietnamese: 2 (3 in the original)
