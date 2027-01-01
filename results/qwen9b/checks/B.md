# Qwen3.5-9B-Noospress-4316MB-Fast.gguf

**Verdict: careful, because of distance (vi)**

Compared with `Qwen3.5-9B-BF16.gguf`, 76% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.055 [0.052, 0.058] | good | 0.06 | 0.25 |
| points lost | English | +0.7 points [-0.2, 2.1] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | +0.0 points [-0.9, 0.9] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.063 [0.061, 0.066] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +1.2 points [-0.3, 3.3] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 94.7 | 94.8 | 601 |
| translation | English | 62.9 | 62.6 | 325 |
| tools | English | 100.0 | 100.0 | 70 |
| longdoc | English | 97.5 | 95.0 | 40 |
| reading | Vietnamese | 90.0 | 90.0 | 601 |
| translation | Vietnamese | 59.9 | 60.1 | 325 |
| tools | Vietnamese | 100.0 | 100.0 | 70 |
| longdoc | Vietnamese | 100.0 | 95.0 | 40 |

Flaws found:

- language, Vietnamese: 6 (6 in the original)
