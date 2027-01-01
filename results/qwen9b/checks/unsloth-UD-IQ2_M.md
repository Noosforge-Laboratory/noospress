# Qwen3.5-9B-UD-IQ2_M.gguf

**Verdict: careful, because of distance (en), distance (vi), points lost (vi)**

Compared with `Qwen3.5-9B-BF16.gguf`, 80% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.140 [0.133, 0.148] | careful | 0.06 | 0.25 |
| points lost | English | +1.1 points [-0.7, 3.0] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | -0.9 points [-2.1, 0.0] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.178 [0.172, 0.185] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +5.2 points [3.4, 7.4] | careful | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 94.7 | 90.7 | 601 |
| translation | English | 62.9 | 62.7 | 325 |
| tools | English | 100.0 | 100.0 | 70 |
| longdoc | English | 97.5 | 97.5 | 40 |
| reading | Vietnamese | 90.0 | 78.0 | 601 |
| translation | Vietnamese | 59.9 | 59.3 | 325 |
| tools | Vietnamese | 100.0 | 94.3 | 70 |
| longdoc | Vietnamese | 100.0 | 97.5 | 40 |

Flaws found:

- language, Vietnamese: 2 (6 in the original)
