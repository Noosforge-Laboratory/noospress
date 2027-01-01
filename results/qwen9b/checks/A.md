# Qwen3.5-9B-Noospress-4540MB-Fast.gguf

**Verdict: good**

Compared with `Qwen3.5-9B-BF16.gguf`, 75% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.034 [0.032, 0.036] | good | 0.06 | 0.25 |
| points lost | English | +0.7 points [-0.2, 2.1] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | -0.5 points [-1.4, 0.2] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.038 [0.037, 0.039] | good | 0.06 | 0.25 |
| points lost | Vietnamese | +1.5 points [-0.1, 3.7] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 94.7 | 94.7 | 601 |
| translation | English | 62.9 | 62.8 | 325 |
| tools | English | 100.0 | 100.0 | 70 |
| longdoc | English | 97.5 | 95.0 | 40 |
| reading | Vietnamese | 90.0 | 90.3 | 601 |
| translation | Vietnamese | 59.9 | 60.0 | 325 |
| tools | Vietnamese | 100.0 | 98.6 | 70 |
| longdoc | Vietnamese | 100.0 | 95.0 | 40 |

Flaws found:

- language, Vietnamese: 4 (6 in the original)
