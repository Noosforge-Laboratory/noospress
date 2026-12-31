# Step 2 contract: files that are small and fast on a CPU (fixed on 2027-01-01, before any result)

Step 1 gave files that are closer to the original than others of their size, but write 21 to 46% slower than the usual 4-bit
on a CPU. Unsloth's Q3_K_S is almost as fast as the usual 4-bit and has none of the `IQ` types. Question: with only types that
are fast on a CPU, can our recipe keep its quality and get the speed back?

## How the types are chosen
`kaggle/type_speed.py` measures each type alone (`--pure`) on a CPU with 4 threads. The types that are too slow are left out with
`--target-exclude`. **Speed alone decides this**, before any quality result; the list and the numbers are added below.

## Builds
`s1024-fast`, `s932-fast`, `s860-fast`: the recipe of step 1 with the matrix `mix`, the same targets and the same probe scores.
One build for each size, so nothing is picked afterwards. 768 MB is left out: its loss was already too large in step 1.

## Rule, for each size
1. **Speed:** writes at 90% or more of the speed of `unsloth-Q4_K_M`, both measured in the same session (4 threads, `llama-bench`).
2. **Quality:** mean Vietnamese KLD on `test` below that of Unsloth's file at the same point (Q3_K_S, UD-IQ3_XXS, UD-IQ2_M), the
   95% interval fully below; English KLD at most 2% above theirs (upper end); no task in either language significantly worse.
3. A size that meets both is published next to the files of step 1. The others are only reported.
4. Always reported: quality next to the step 1 file of the same size (the price of speed), peak memory, and the promise
   (at least 20% lighter than Q4_K_M, at most 1 point lost in each language).

Data, scoring, pins and working rules are those of [CONTRACT.md](CONTRACT.md). The test texts are the same as in step 1, and their
results are known for other files; no choice for the fast files uses them.

## Addition of 2027-01-01, 01:55: the types, before any score of a fast file

The whole model in one type, Kaggle CPU (Xeon 2.20 GHz), 4 threads, in the order of measuring
([type_speed.json](results/fast/type_speed.json)):

| type | MB | writing, tokens/s | ms for each token and GB | prompt, tokens/s | peak memory, MB |
|---|---|---|---|---|---|
| Q4_K_S | 1071 | 13.7 | 68 | 37 | 2304 |
| Q4_0 | 1071 | 13.8 | 68 | 36 | 2304 |
| Q4_1 | 1189 | 9.3 | 90 | 14 | 1363 |
| IQ4_XS | 1013 | 10.6 | 93 | 39 | 1189 |
| IQ4_NL | 1071 | 13.8 | 68 | 36 | 2304 |
| Q3_K_S | 822 | 11.7 | 104 | 44 | 998 |
| IQ3_S | 822 | 3.8 | 319 | 44 | 998 |
| IQ3_XXS | 733 | 5.2 | 264 | 45 | 909 |
| Q2_K | 630 | 17.4 | 91 | 39 | 807 |
| Q5_K_S | 1307 | 10.2 | 75 | 40 | 1483 |
| Q5_0 | 1307 | 8.4 | 91 | 21 | 1481 |
| Q6_K | 1556 | 11.2 | 57 | 44 | 1733 |
| Q8_0 | 2012 | 9.4 | 53 | 30 | 2186 |
| unsloth-Q4_K_M | 1281 | 9.6 | 81 | 39 | 1971 |
| unsloth-Q3_K_S | 1031 | 9.7 | 100 | 39 | 1250 |
| Q4_K_S | 1071 | 10.9 | 85 | 36 | 2304 |

- **Left out because they write slowly:** IQ3_S and IQ3_XXS need 264 ms or more for each token and GB, all other measured types 104 or
  less. IQ2_S could not be measured alone (`llama-quantize` stopped with an error). In step 1 the files of Unsloth made mostly of IQ2_S and IQ2_XXS wrote
  at 7.3 and 7.7 tokens/s, which leaves roughly 200 to 300 ms for these types, so they are left out too, and with them IQ2_XS,
  IQ1_S and IQ1_M, which work with the same kind of tables and were not measured.
- **Left out because they read the prompt slowly:** Q4_1 and Q5_0 (15 and 21 tokens/s, the others 29 or more), and Q5_1, which is
  built like Q5_0 and was not measured.
- **Stay:** Q2_K, Q3_K, Q4_0, Q4_K, IQ4_XS, IQ4_NL, Q5_K, Q6_K, Q8_0.
- Q4_K, Q4_0 and IQ4_NL are fast because llama.cpp keeps a second, rearranged copy: they need about twice their size in memory.
  Memory is therefore reported next to speed.
- **The machine changed during the session:** Q4_K wrote 13.7 tokens/s at the start and 11.0 at the end. The gap between slow and
  fast types is far larger than that, but the 90% rule is not. So for rule 1 all files are made first and then timed in 4 rounds,
  every second round in reverse order, and the mean of the rounds counts.
