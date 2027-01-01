# Qwen3.5-4B-Noospress-1760MB-Fast.gguf

**Verdict: careful, because of distance (en), distance (vi)**

Compared with `Qwen3.5-4B-BF16.gguf`, 79% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.2 points [0.0, 0.7] | good | 1.0 | 5.0 |
| distance | English | 0.148 [0.144, 0.154] | careful | 0.06 | 0.25 |
| points lost | English | +2.4 points [0.3, 4.8] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | +0.0 points [-0.9, 0.9] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.166 [0.162, 0.170] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +2.7 points [0.8, 5.1] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 91.0 | 89.4 | 601 |
| translation | English | 61.2 | 60.8 | 325 |
| tools | English | 98.6 | 98.6 | 70 |
| longdoc | English | 95.0 | 87.5 | 40 |
| reading | Vietnamese | 84.9 | 82.4 | 601 |
| translation | Vietnamese | 58.2 | 57.7 | 325 |
| tools | Vietnamese | 98.6 | 95.7 | 70 |
| longdoc | Vietnamese | 95.0 | 90.0 | 40 |

Flaws found:

- language, English: 1 (0 in the original)
- language, Vietnamese: 3 (3 in the original)
