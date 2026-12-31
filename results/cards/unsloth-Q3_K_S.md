# unsloth-Q3_K_S

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | unsloth-Q3_K_S | bf16 |
|---|---|---|
| Size, MB | 1030.9 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.1847 | 0.0000 |
| Vietnamese: reading | 63.9 | 72.7 |
| Vietnamese: translation | 52.4 | 54.6 |
| Vietnamese: tools | 42.9 | 85.7 |
| Vietnamese: longdoc | 92.5 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.1306 | 0.0000 |
| English: reading | 76.2 | 84.4 |
| English: translation | 56.7 | 57.8 |
| English: tools | 75.7 | 98.6 |
| English: longdoc | 92.5 | 95.0 |

## Speed on CPU only

|  | unsloth-Q3_K_S | unsloth-Q4_K_M |
|---|---|---|
| Prompt, tokens/s | 42.8 ± 0.2 | 57.6 ± 0.5 |
| Writing, tokens/s | 12.0 ± 0.2 | 12.4 ± 0.2 |
| Peak memory, MB | 1248 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 26% slower.
