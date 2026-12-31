# unsloth-UD-IQ2_M

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | unsloth-UD-IQ2_M | bf16 |
|---|---|---|
| Size, MB | 859.9 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.3805 | 0.0000 |
| Vietnamese: reading | 56.7 | 72.7 |
| Vietnamese: translation | 48.7 | 54.6 |
| Vietnamese: tools | 5.7 | 85.7 |
| Vietnamese: longdoc | 65.0 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.2494 | 0.0000 |
| English: reading | 62.1 | 84.4 |
| English: translation | 55.0 | 57.8 |
| English: tools | 20.0 | 98.6 |
| English: longdoc | 80.0 | 95.0 |

## Speed on CPU only

|  | unsloth-UD-IQ2_M | unsloth-Q4_K_M |
|---|---|---|
| Prompt, tokens/s | 47.1 ± 0.3 | 57.6 ± 0.5 |
| Writing, tokens/s | 7.3 ± 0.0 | 12.4 ± 0.2 |
| Peak memory, MB | 1035 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 18% slower, writing 41% slower.
