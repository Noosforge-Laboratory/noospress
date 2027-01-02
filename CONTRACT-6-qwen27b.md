# Step 6 contract: Qwen3.5-27B (fixed on 2027-01-02, before any result)

The first model whose original (53.8 GB) fits neither the free Kaggle GPUs (2 x 16 GB) nor their memory (31 GB) alone. So two things are
different from [the 9B rule](CONTRACT-5-qwen9b.md), and both make the result less certain.

1. **Pressed in the estimated mode**, with the original partly on the GPUs. On 2B that mode moved 18 to 26% further from the original
   than the measured one.
2. **The original does not answer the questions.** That would take more hours than there are. `Qwen3.5-27B-Q6_K.gguf` (22454 MB) answers
   in its place, with `noospress check --answers`. The distance (KLD) is still measured to the real BF16 original, also for Q6_K itself.
   If the distance of Q6_K is above 0.01 in either language, it is no fair stand-in: then nothing is published and only the numbers are.

## Files

Made by `noospress press unsloth/Qwen3.5-27B-GGUF --for cpu`, nothing adjusted by hand (revision `3221f178`).

| ours | size | compared with (Unsloth, 5 March 2026) | why this size |
|---|---|---|---|
| A | 13390 MB | `Q4_K_M`, 16741 MB | 20% lighter than the usual 4-bit |
| B | 12289 MB | `Q3_K_S`, 12289 MB | same size; the weights fit a graphics card with 16 GB |

There is no third size this time, to stay within the free hours of one week.

## Rule for publishing a file

1. Verdict of `noospress check` on all questions: **good** or **careful**, never "do not use".
2. B: mean KLD lower than that of `Q3_K_S` in both languages, 95% interval of the ratio fully below 1, and no task in either language
   significantly worse. A is compared with `Q3_K_S` too, which is smaller, and must not lose to it: no KLD clearly higher and no task
   significantly worse.
3. Writing speed on a CPU with 4 threads at least 90% of `Q4_K_M`, all files timed in turn in one session.

What fails is not uploaded, and its numbers are published all the same. The promise is reported for A: at most 1 point lost against
`Q4_K_M` in each language.

The work is split over several sessions. Each file is made once. Should one be made again, it is used only when its weights are the same
bytes (`weights_sha256`).

*Changed on 2027-01-02 at 08:15, before any result:* only how the work is split. The first session stopped before anything was pressed,
because a Kaggle session can write about 100 GB and the plan needed 122. Now one session makes and measures A and measures `Q4_K_M`,
another makes B and measures `Q3_K_S`, each with its own run of the original, and the speed is measured in a session without a GPU.
Files, sizes, comparisons and limits are the same as before.
