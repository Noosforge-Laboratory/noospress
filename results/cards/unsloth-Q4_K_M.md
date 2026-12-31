# unsloth-Q4_K_M

## Quality

Test items only. Task scores are points from 0 to 100; translation is chrF++.

|  | unsloth-Q4_K_M | bf16 |
|---|---|---|
| Size, MB | 1280.8 | 3775.7 |
| Vietnamese: KLD to BF16 (lower is better) | 0.0249 | 0.0000 |
| Vietnamese: reading | 71.7 | 72.7 |
| Vietnamese: translation | 54.7 | 54.6 |
| Vietnamese: tools | 84.3 | 85.7 |
| Vietnamese: longdoc | 85.0 | 87.5 |
| English: KLD to BF16 (lower is better) | 0.0187 | 0.0000 |
| English: reading | 83.2 | 84.4 |
| English: translation | 57.5 | 57.8 |
| English: tools | 94.3 | 98.6 |
| English: longdoc | 95.0 | 95.0 |

## Speed on CPU only

|  | unsloth-Q4_K_M |
|---|---|
| Prompt, tokens/s | 57.6 ± 0.5 |
| Writing, tokens/s | 12.4 ± 0.2 |
| Peak memory, MB | 1971 |
| CPU | Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads |
