# unsloth-UD-IQ2_XXS

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | unsloth-UD-IQ2_XXS | bf16 |
|---|---|---|
| Size, MB | 768.3 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 1.0628 | 0.0000 |
| Vietnamese: reading | 40.3 | 72.7 |
| Vietnamese: translation | 25.2 | 54.6 |
| Vietnamese: tools | 0.0 | 85.7 |
| Vietnamese: longdoc | 22.5 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.6323 | 0.0000 |
| English: reading | 42.8 | 84.4 |
| English: translation | 33.8 | 57.8 |
| English: tools | 0.0 | 98.6 |
| English: longdoc | 35.0 | 95.0 |

## Speed on CPU only

|  | unsloth-UD-IQ2_XXS | unsloth-Q4_K_M |
|---|---|---|
| Prompt, tokens/s | 50.0 ± 0.5 | 57.6 ± 0.5 |
| Writing, tokens/s | 7.7 ± 0.0 | 12.4 ± 0.2 |
| Peak memory, MB | 1000 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 13% slower, writing 38% slower.
