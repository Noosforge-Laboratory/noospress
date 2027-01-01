# Qwen3.5-4B-UD-IQ2_M.gguf

**Verdict: do not use, because of distance (vi)**

Compared with `Qwen3.5-4B-BF16.gguf`, 79% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.9 points [0.2, 1.8] | good | 1.0 | 5.0 |
| distance | English | 0.197 [0.188, 0.206] | careful | 0.06 | 0.25 |
| points lost | English | +4.0 points [2.2, 6.1] | careful | 3.0 | 10.0 |
| broken answers | Vietnamese | +0.9 points [-0.5, 2.3] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.281 [0.273, 0.290] | do not use | 0.06 | 0.25 |
| points lost | Vietnamese | +5.3 points [2.3, 8.2] | careful | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 91.0 | 84.4 | 601 |
| translation | English | 61.2 | 60.1 | 325 |
| tools | English | 98.6 | 92.9 | 70 |
| longdoc | English | 95.0 | 92.5 | 40 |
| reading | Vietnamese | 84.9 | 71.5 | 601 |
| translation | Vietnamese | 58.2 | 56.1 | 325 |
| tools | Vietnamese | 98.6 | 92.9 | 70 |
| longdoc | Vietnamese | 95.0 | 95.0 | 40 |

Flaws found:

- language, English: 2 (0 in the original)
- format, English: 2 (0 in the original)
- language, Vietnamese: 5 (3 in the original)
- loop, Vietnamese: 1 (0 in the original)
- format, Vietnamese: 1 (0 in the original)
- endless, Vietnamese: 1 (0 in the original)
