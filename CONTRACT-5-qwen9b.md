# Step 5 contract: Qwen3.5-9B (fixed on 2027-01-01, before any result)

The same rule as for [Qwen3.5-4B](CONTRACT-4-qwen4b.md), on a model twice as large. For computers with about 8 GB of memory.

## Files

All made by `noospress press unsloth/Qwen3.5-9B-GGUF --for cpu`, nothing adjusted by hand. Original: `Qwen3.5-9B-BF16.gguf`, 17921 MB
(revision `3885219b`). Measured mode if it fits the two free Kaggle GPUs, otherwise that is written down.

| ours | size | compared with (Unsloth, 2 March 2026) | why this size |
|---|---|---|---|
| A | 4540 MB | `Q4_K_M`, 5681 MB | 20% lighter than the usual 4-bit |
| B | 4316 MB | `Q3_K_S`, 4317 MB | same size |
| C | 3649 MB | `UD-IQ2_M`, 3649 MB | same size, for the least memory |

## Rule for publishing a file

1. Verdict of `noospress check` on all questions: **good** or **careful**, never "do not use".
2. B and C: mean KLD lower than that of Unsloth's file in both languages, 95% interval of the ratio fully below 1, and no task in either
   language significantly worse. A is compared with `Q3_K_S`, which is smaller, and must not lose to it: no KLD clearly higher and no task
   significantly worse.
3. Writing speed on a CPU with 4 threads at least 90% of `Q4_K_M`, all files timed in turn in one session.

What fails is not uploaded, and its numbers are published all the same. The promise is reported for A: at most 1 point lost against
`Q4_K_M` in each language.

On the 4B model, B failed this rule and Unsloth's `Q3_K_S` scored as high as A. We expect that this can happen again. The rule stays.

## Blind test of the limits

As before, for all six small files: the verdict, and whether broken answers and distance alone give the same level as the points lost.
On 2B they were milder in 20 of 48 cases, on 4B in none of 12 and stricter in 6. The limits stay as they are, whatever comes out.
