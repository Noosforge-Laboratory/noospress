# s768-unsloth

Our build at 768 MB with the importance matrix `unsloth` (Unsloth's published matrix, our recipe: a control).

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | s768-unsloth | unsloth-UD-IQ2_XXS | bf16 |
|---|---|---|---|
| Size, MB | 767.9 | 768.3 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.2413 | 1.0628 | 0.0000 |
| Vietnamese: reading | 39.3 | 40.3 | 72.7 |
| Vietnamese: translation | 52.0 | 25.2 | 54.6 |
| Vietnamese: tools | 60.0 | 0.0 | 85.7 |
| Vietnamese: longdoc | 65.0 | 22.5 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.2053 | 0.6323 | 0.0000 |
| English: reading | 54.9 | 42.8 | 84.4 |
| English: translation | 56.5 | 33.8 | 57.8 |
| English: tools | 82.9 | 0.0 | 98.6 |
| English: longdoc | 85.0 | 35.0 | 95.0 |

## Speed on CPU only

|  | s768-unsloth | unsloth-UD-IQ2_XXS | unsloth-Q4_K_M |
|---|---|---|---|
| Prompt, tokens/s | 47.0 ± 0.8 | 50.0 ± 0.5 | 57.6 ± 0.5 |
| Writing, tokens/s | 6.5 ± 0.0 | 7.7 ± 0.0 | 12.4 ± 0.2 |
| Peak memory, MB | 945 | 1000 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 18% slower, writing 48% slower.
