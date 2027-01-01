# Qwen3.5-4B-Noospress-2190MB-Fast.gguf

**Verdict: careful, because of broken answers (vi)**

Compared with `Qwen3.5-4B-BF16.gguf`, 74% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.039 [0.037, 0.040] | good | 0.06 | 0.25 |
| points lost | English | +0.1 points [-1.3, 1.7] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | +1.1 points [0.2, 2.3] | careful | 1.0 | 5.0 |
| distance | Vietnamese | 0.046 [0.045, 0.047] | good | 0.06 | 0.25 |
| points lost | Vietnamese | -0.1 points [-1.7, 1.2] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 91.0 | 91.5 | 601 |
| translation | English | 61.2 | 61.4 | 325 |
| tools | English | 98.6 | 100.0 | 70 |
| longdoc | English | 95.0 | 92.5 | 40 |
| reading | Vietnamese | 84.9 | 84.0 | 601 |
| translation | Vietnamese | 58.2 | 58.3 | 325 |
| tools | Vietnamese | 98.6 | 97.1 | 70 |
| longdoc | Vietnamese | 95.0 | 97.5 | 40 |

Flaws found:

- language, Vietnamese: 8 (3 in the original)
