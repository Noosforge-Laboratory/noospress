# Step 4 contract: Qwen3.5-4B, made with the public command (fixed on 2027-01-01, before any result)

The first model that is not the one the tool was made with. Two questions: is the file good, and do the limits of
[CONTRACT-3-check.md](CONTRACT-3-check.md) hold on a model they were not chosen on?

## Files

All made by `noospress press unsloth/Qwen3.5-4B-GGUF --for cpu`, nothing adjusted by hand. Original: `Qwen3.5-4B-BF16.gguf`, 8424 MB
(revision `e87f1764`). Measured mode if it fits the free Kaggle GPUs, otherwise that is written down.

| ours | size | compared with (Unsloth, 2 March 2026) | why this size |
|---|---|---|---|
| A | 2190 MB | `Q4_K_M`, 2741 MB | 20% lighter than the usual 4-bit |
| B | 2106 MB | `Q3_K_S`, 2106 MB | same size |
| C | 1760 MB | `UD-IQ2_M`, 1760 MB | same size, for the least memory |

## Rule for publishing a file

1. Verdict of `noospress check` on all questions: **good** or **careful**, never "do not use".
2. Better than Unsloth's file of the same size (B and C): mean KLD lower in both languages, 95% interval of the ratio fully below 1, and no
   task in either language significantly worse. A has no file of the same size; it is compared with `Q3_K_S` too, which is smaller, and must
   not lose to it.
3. Writing speed on a CPU with 4 threads at least 90% of `Q4_K_M`, all files timed in turn in one session.

What fails is not uploaded, and its numbers are published all the same. The promise is reported for A: at most 1 point lost against
`Q4_K_M` in each language.

## Blind test of the limits

For all six small files (ours and Unsloth's): the verdict, and whether the two signals without an answer key (broken answers, distance) give the
same level as the points lost. On Qwen3.5-2B they were milder in 20 of 48 cases. The limits stay as they are, whatever comes out.
