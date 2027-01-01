# The two modes of `noospress press`, measured

Qwen3.5-2B pressed to 1024 MB with `--for cpu`, by the installed command, then measured with `noospress check` on all questions.

| mode | time to press, two T4 GPUs | distance, vi | distance, en | points lost, vi | points lost, en | verdict |
|---|---|---|---|---|---|---|
| measured | 33 min | 0.049 | 0.041 | +3.3 [0.6, 6.0] | +3.5 [1.0, 6.3] | careful |
| estimated, whole text | 12 min | 0.062 | 0.048 | +3.3 [0.3, 6.2] | +3.9 [1.4, 6.6] | careful |
| estimated, 40 blocks of text | 5 min | 0.062 | 0.048 | +3.5 [0.4, 6.4] | +3.8 [1.3, 6.4] | careful |

- **The measured file has the same weights, byte for byte, as the published `Qwen3.5-2B-Noospress-1024MB-Fast.gguf`** (`weights_sha256` `66d3e404…`).
- **The estimated mode moves 18 to 26% further from the original.** The points of the four tasks do not differ significantly between the modes;
  the uncertainty is about 2 points, so a small loss could be hidden.
- **40 blocks of text were as good as all 488** for the estimated mode. Without a GPU this is the default.

- **Without a GPU** (4 cores of a server CPU, 31 GB of memory) the estimated mode took 35 minutes and the quick check 145 minutes. The quick check said
  careful. The weights are not the same bytes as from a GPU (`3183f6d7…` and `1ceaa86b…`).

Cards, checks and raw answers are in this folder.
