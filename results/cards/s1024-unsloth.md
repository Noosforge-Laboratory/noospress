# s1024-unsloth

Our build at 1024 MB with the importance matrix `unsloth` (Unsloth's published matrix, our recipe: a control).

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | s1024-unsloth | unsloth-Q3_K_S | bf16 |
|---|---|---|---|
| Size, MB | 1023.9 | 1030.9 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.0501 | 0.1847 | 0.0000 |
| Vietnamese: reading | 66.2 | 63.9 | 72.7 |
| Vietnamese: translation | 54.0 | 52.4 | 54.6 |
| Vietnamese: tools | 80.0 | 42.9 | 85.7 |
| Vietnamese: longdoc | 90.0 | 92.5 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.0405 | 0.1306 | 0.0000 |
| English: reading | 82.5 | 76.2 | 84.4 |
| English: translation | 57.4 | 56.7 | 57.8 |
| English: tools | 94.3 | 75.7 | 98.6 |
| English: longdoc | 95.0 | 92.5 | 95.0 |

## Speed on CPU only

|  | s1024-unsloth | unsloth-Q3_K_S | unsloth-Q4_K_M |
|---|---|---|---|
| Prompt, tokens/s | 44.9 ± 0.2 | 42.8 ± 0.2 | 57.6 ± 0.5 |
| Writing, tokens/s | 9.5 ± 0.1 | 12.0 ± 0.2 | 12.4 ± 0.2 |
| Peak memory, MB | 1488 | 1248 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 22% slower, writing 23% slower.
