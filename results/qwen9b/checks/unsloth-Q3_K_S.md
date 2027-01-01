# Qwen3.5-9B-Q3_K_S.gguf

**Verdict: careful, because of distance (en), broken answers (vi), distance (vi)**

Compared with `Qwen3.5-9B-BF16.gguf`, 76% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.087 [0.083, 0.091] | careful | 0.06 | 0.25 |
| points lost | English | +2.0 points [0.6, 4.0] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | +1.1 points [0.2, 2.3] | careful | 1.0 | 5.0 |
| distance | Vietnamese | 0.104 [0.101, 0.108] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +2.5 points [0.8, 4.7] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 94.7 | 92.3 | 601 |
| translation | English | 62.9 | 62.1 | 325 |
| tools | English | 100.0 | 100.0 | 70 |
| longdoc | English | 97.5 | 92.5 | 40 |
| reading | Vietnamese | 90.0 | 87.7 | 601 |
| translation | Vietnamese | 59.9 | 59.9 | 325 |
| tools | Vietnamese | 100.0 | 97.1 | 70 |
| longdoc | Vietnamese | 100.0 | 95.0 | 40 |

Flaws found:

- language, Vietnamese: 11 (6 in the original)
