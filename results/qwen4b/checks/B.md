# Qwen3.5-4B-Noospress-2106MB-Fast.gguf

**Verdict: good**

Compared with `Qwen3.5-4B-BF16.gguf`, 75% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.051 [0.049, 0.053] | good | 0.06 | 0.25 |
| points lost | English | +0.3 points [-1.1, 1.9] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | +0.5 points [0.0, 1.1] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.059 [0.058, 0.061] | good | 0.06 | 0.25 |
| points lost | Vietnamese | +1.6 points [-0.7, 4.0] | good | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 91.0 | 90.3 | 601 |
| translation | English | 61.2 | 61.6 | 325 |
| tools | English | 98.6 | 100.0 | 70 |
| longdoc | English | 95.0 | 92.5 | 40 |
| reading | Vietnamese | 84.9 | 83.5 | 601 |
| translation | Vietnamese | 58.2 | 58.4 | 325 |
| tools | Vietnamese | 98.6 | 95.7 | 70 |
| longdoc | Vietnamese | 95.0 | 92.5 | 40 |

Flaws found:

- language, Vietnamese: 5 (3 in the original)
