# Qwen3.5-9B-Noospress-3649MB-Fast.gguf

**Verdict: careful, because of distance (en), distance (vi)**

Compared with `Qwen3.5-9B-BF16.gguf`, 80% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.115 [0.111, 0.120] | careful | 0.06 | 0.25 |
| points lost | English | +1.9 points [0.5, 3.9] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | -0.5 points [-1.6, 0.7] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.127 [0.123, 0.132] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +1.9 points [0.6, 3.5] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 94.7 | 92.5 | 601 |
| translation | English | 62.9 | 62.4 | 325 |
| tools | English | 100.0 | 100.0 | 70 |
| longdoc | English | 97.5 | 92.5 | 40 |
| reading | Vietnamese | 90.0 | 88.0 | 601 |
| translation | Vietnamese | 59.9 | 59.9 | 325 |
| tools | Vietnamese | 100.0 | 94.3 | 70 |
| longdoc | Vietnamese | 100.0 | 100.0 | 40 |

Flaws found:

- language, Vietnamese: 4 (6 in the original)
