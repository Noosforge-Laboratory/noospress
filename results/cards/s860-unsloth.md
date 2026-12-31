# s860-unsloth

Our build at 860 MB with the importance matrix `unsloth` (Unsloth's published matrix, our recipe: a control).

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | s860-unsloth | unsloth-UD-IQ2_M | bf16 |
|---|---|---|---|
| Size, MB | 859.9 | 859.9 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.1397 | 0.3805 | 0.0000 |
| Vietnamese: reading | 54.7 | 56.7 | 72.7 |
| Vietnamese: translation | 53.5 | 48.7 | 54.6 |
| Vietnamese: tools | 57.1 | 5.7 | 85.7 |
| Vietnamese: longdoc | 85.0 | 65.0 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.1320 | 0.2494 | 0.0000 |
| English: reading | 78.2 | 62.1 | 84.4 |
| English: translation | 56.7 | 55.0 | 57.8 |
| English: tools | 75.7 | 20.0 | 98.6 |
| English: longdoc | 87.5 | 80.0 | 95.0 |

## Speed on CPU only

|  | s860-unsloth | unsloth-UD-IQ2_M | unsloth-Q4_K_M |
|---|---|---|---|
| Prompt, tokens/s | 46.9 ± 0.5 | 47.1 ± 0.3 | 57.6 ± 0.5 |
| Writing, tokens/s | 7.2 ± 0.0 | 7.3 ± 0.0 | 12.4 ± 0.2 |
| Peak memory, MB | 1039 | 1035 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 19% slower, writing 42% slower.
