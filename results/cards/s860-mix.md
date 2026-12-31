# s860-mix

Our build at 860 MB with the importance matrix `mix`.

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | s860-mix | unsloth-UD-IQ2_M | bf16 |
|---|---|---|---|
| Size, MB | 859.9 | 859.9 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.1354 | 0.3805 | 0.0000 |
| Vietnamese: reading | 59.6 | 56.7 | 72.7 |
| Vietnamese: translation | 53.2 | 48.7 | 54.6 |
| Vietnamese: tools | 62.9 | 5.7 | 85.7 |
| Vietnamese: longdoc | 85.0 | 65.0 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.1291 | 0.2494 | 0.0000 |
| English: reading | 75.9 | 62.1 | 84.4 |
| English: translation | 56.2 | 55.0 | 57.8 |
| English: tools | 72.9 | 20.0 | 98.6 |
| English: longdoc | 90.0 | 80.0 | 95.0 |

## Speed on CPU only

|  | s860-mix | unsloth-UD-IQ2_M | unsloth-Q4_K_M |
|---|---|---|---|
| Prompt, tokens/s | 47.8 ± 0.2 | 47.1 ± 0.3 | 57.6 ± 0.5 |
| Writing, tokens/s | 7.2 ± 0.1 | 7.3 ± 0.0 | 12.4 ± 0.2 |
| Peak memory, MB | 1040 | 1035 | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |

**Smaller but slower than Q4_K_M**: reading the prompt 17% slower, writing 42% slower.
