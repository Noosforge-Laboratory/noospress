# measured.gguf

**Verdict: careful, because of points lost (en), points lost (vi)**

Compared with `Qwen3.5-2B-BF16.gguf`, 73% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.041 [0.040, 0.042] | good | 0.06 | 0.25 |
| points lost | English | +3.5 points [1.0, 6.3] | careful | 3.0 | 10.0 |
| broken answers | Vietnamese | +0.9 points [-0.2, 2.3] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.049 [0.048, 0.051] | good | 0.06 | 0.25 |
| points lost | Vietnamese | +3.3 points [0.6, 6.0] | careful | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 84.4 | 81.4 | 601 |
| translation | English | 57.8 | 58.1 | 325 |
| tools | English | 98.6 | 87.1 | 70 |
| longdoc | English | 95.0 | 95.0 | 40 |
| reading | Vietnamese | 72.7 | 68.6 | 601 |
| translation | Vietnamese | 54.6 | 54.4 | 325 |
| tools | Vietnamese | 85.7 | 74.3 | 70 |
| longdoc | Vietnamese | 87.5 | 90.0 | 40 |

Flaws found:

- language, Vietnamese: 15 (11 in the original)
- loop, Vietnamese: 1 (1 in the original)
