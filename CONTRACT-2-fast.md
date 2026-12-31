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
