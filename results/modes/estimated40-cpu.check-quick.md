# cpu.gguf

**Verdict: careful, because of distance (vi), points lost (vi) (quick check: uncertain)**

Compared with `Qwen3.5-2B-BF16.gguf`, 73% smaller. Rule: [CONTRACT-3-check.md](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md).

| | language | measured [95% interval] | level | good up to | do not use above |
|---|---|---|---|---|---|
| broken answers | English | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | English | 0.053 [0.051, 0.057] | good | 0.06 | 0.25 |
| points lost | English | -1.0 points [-3.2, 0.2] | good | 3.0 | 10.0 |
| broken answers | Vietnamese | +0.0 points [0.0, 0.0] | good | 1.0 | 5.0 |
| distance | Vietnamese | 0.067 [0.062, 0.071] | careful | 0.06 | 0.25 |
| points lost | Vietnamese | +3.8 points [-1.9, 9.6] | careful | 3.0 | 10.0 |

Broken answers: more loops, empty answers, wrong language or unreadable tool calls than the original. Distance: how far the next word moves away from the original (KLD). Points lost: mean of the tasks below.

| task | language | original | this file | questions |
|---|---|---|---|---|
| reading | English | 79.2 | 83.3 | 24 |
| translation | English | 60.1 | 60.0 | 12 |
| tools | English | 100.0 | 100.0 | 16 |
| longdoc | English | 100.0 | 100.0 | 4 |
| reading | Vietnamese | 66.7 | 58.3 | 24 |
| translation | Vietnamese | 53.7 | 53.2 | 12 |
| tools | Vietnamese | 81.2 | 75.0 | 16 |
| longdoc | Vietnamese | 100.0 | 100.0 | 4 |

Flaws found:

- language, Vietnamese: 1 (1 in the original)
