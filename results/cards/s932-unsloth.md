# s932-unsloth

Our build at 932 MB with the importance matrix `unsloth` (Unsloth's published matrix, our recipe: a control).

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | s932-unsloth | unsloth-UD-IQ3_XXS | bf16 |
|---|---|---|---|
| Size, MB | 931.9 | 931.8 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.0931 | 0.2080 | 0.0000 |
| Vietnamese: reading | 63.7 | 61.1 | 72.7 |
| Vietnamese: translation | 53.3 | 51.9 | 54.6 |
| Vietnamese: tools | 64.3 | 32.9 | 85.7 |
| Vietnamese: longdoc | 82.5 | 80.0 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.0768 | 0.1396 | 0.0000 |
| English: reading | 76.5 | 76.9 | 84.4 |
| English: translation | 57.4 | 55.4 | 57.8 |
| English: tools | 88.6 | 61.4 | 98.6 |
| English: longdoc | 90.0 | 90.0 | 95.0 |

## Speed on CPU only

|  | s932-unsloth | unsloth-UD-IQ3_XXS | unsloth-Q4_K_M |
|---|---|---|---|
| Prompt, tokens/s | 46.8 ± 0.1 | 49.0 ± 0.3 | 57.6 ± 0.5 |
| Writing, tokens/s | 7.2 ± 0.0 | 6.7 ± 0.0 | 12.4 ± 0.2 |
| Peak memory, MB | 1395 | 1107 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 19% slower, writing 42% slower.
