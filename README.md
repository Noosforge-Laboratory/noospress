<a id="top"></a>

<div align="center">

<img src="docs/images/logo.svg" alt="Noospress" width="96">

<h1>Noospress</h1>

<p><b>Make a local AI model smaller, and know what it lost</b></p>

<p>An open tool that presses a model to the size you choose, for Ollama, LM Studio and llama.cpp,<br>then measures whether it is still stable. Ready files for computers with little memory, too.</p>

<p>
<img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12 or newer">
<img src="https://img.shields.io/badge/llama.cpp-b13846-555?style=flat-square" alt="llama.cpp b13846">
<a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-2EAD33?style=flat-square" alt="License: Apache-2.0"></a>
</p>

<p>
<a href="https://huggingface.co/noosforge/Qwen3.5-9B-Noospress-GGUF"><b>Download 9B</b></a> · <a href="https://huggingface.co/noosforge/Qwen3.5-4B-Noospress-GGUF"><b>4B</b></a> · <a href="https://huggingface.co/noosforge/Qwen3.5-2B-Noospress-GGUF"><b>2B</b></a> · <a href="#press-your-own-model"><b>Press your own model</b></a> · <a href="#results"><b>Results</b></a> · <a href="#usage"><b>Usage</b></a> · <a href="#limits"><b>Limits</b></a> · <a href="README.vi.md"><b>Tiếng Việt</b></a>
</p>

</div>

---

> **Status:** early. The command works on Linux with GGUF files that are BF16 or F16. Questions with an answer key exist only in English and Vietnamese.

> **Author:** Nguyễn Huỳnh Đăng Nhựt ([@nhdnhut](https://github.com/nhdnhut)). AI agents write most of this project.

> **Why we built it**
>
> A model that fits in the memory of an old laptop is often made so small that it stops being useful, and the page you download it from rarely says how much was lost, least of all in a language other than English. We want small files whose loss is measured and written next to them.

## Press your own model

```bash
uv tool install git+https://github.com/Noosforge-Laboratory/noospress      # or: pip install git+https://...

noospress press unsloth/Qwen3.5-4B-GGUF --size 2.1GB                        # a smaller file, and a card that says how it was made
noospress check unsloth/Qwen3.5-4B-GGUF Qwen3.5-4B-2100MB-Fast.gguf --quick # is it still stable?
noospress speed first.gguf second.gguf                                      # which one writes faster on this CPU?
```

`press` takes a repository on Hugging Face or a file on your computer. llama.cpp is downloaded by itself. Add `--dry-run` to see first whether your memory and disk are enough.

| Option | What it does |
|---|---|
| `--for cpu` (default) | uses only types that a CPU computes fast |
| `--for quality` | uses all types: closer to the original, often much slower on a CPU |
| `--mode measured` | tries every part of the model; chosen by itself when a GPU can hold the original |
| `--mode estimated` | much faster, for a computer without such a GPU; the file [moves 18 to 26% further](results/modes/README.md) from the original |
| `--text my.txt` | uses your own text, in the languages you need |

**`check` measures any smaller file, also one made by somebody else.** It counts broken answers (loops, empty answers, the wrong language, unreadable tool calls), measures the distance to the original and the points lost in four tasks, and says **good**, **careful** or **do not use**. [The limits were fixed](CONTRACT-3-check.md) before the flaws were counted.

- On [24 files of Qwen3.5-2B](results/check/REPORT.md) it says good for 2, careful for 8 and do not use for 14, among them three files that we published ourselves.
- For a language other than English and Vietnamese it can only measure the distance, with `--lang none --text my.txt`. That alone was too mild in 20 of 48 cases, so take it as a hint.
- Besides the original, a full check needs about 20 GB of free disk space, and a GPU unless you have many hours. `--quick` needs about 3 GB and can find a broken file, but cannot prove a good one.

**No GPU of your own?** [Open the sample notebook in Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/Noosforge-Laboratory/noospress/blob/main/examples/kaggle.ipynb) with your own free account, or look at [the file](examples/kaggle.ipynb) first. It presses and checks a model in the browser; Kaggle wants a verified phone number for that.

**How long it takes:** pressing took 33 minutes for a 2B model 64 minutes for a 4B model and 120 minutes for a 9B model on a free Kaggle GPU session (two T4). Each further size of the same model took 6 to 12 minutes more. Without a GPU, a 2B model took 35 minutes on 4 cores of a server CPU with 31 GB of memory, and the quick check 2 hours and 25 minutes. A computer whose free memory is smaller than the original needs much longer.

The result can be used, shared and sold as far as the license of the original allows. It carries your name if you give one with `--by`.

## Results

Scores on the test half of the data. *Four tasks* is the plain mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. *Distance* is the KL divergence to the original model: lower is closer.

### Qwen3.5-9B

| File | Size | Peak memory on a CPU | Writing, tokens per second | Four tasks, Vietnamese | Four tasks, English | Distance, Vietnamese | Distance, English | Check |
|---|---|---|---|---|---|---|---|---|
| Original (BF16) | 17921 MB | | | 87.5 | 88.8 | 0 | 0 | |
| Usual 4-bit (Unsloth Q4_K_M) | 5681 MB | 8605 MB | 3.5 | 86.4 | 88.8 | 0.013 | 0.011 | good |
| **Noospress 4540 MB Fast** | 4540 MB | 5061 MB | 3.3 | **86.0** | **88.1** | **0.038** | **0.034** | good |
| **Noospress 4316 MB Fast** | 4316 MB | 5028 MB | 3.4 | **86.3** | **88.1** | **0.063** | **0.055** | careful |
| Unsloth Q3_K_S | 4317 MB | 4733 MB | 3.4 | 84.9 | 86.7 | 0.104 | 0.087 | careful |
| **Noospress 3649 MB Fast** | 3649 MB | 4388 MB | 3.6 | **85.5** | **86.8** | **0.127** | **0.115** | careful |
| Unsloth UD-IQ2_M | 3649 MB | 3844 MB | 1.9 | 82.3 | 87.7 | 0.178 | 0.140 | careful |

- **All three files met [the rule](CONTRACT-5-qwen9b.md), which was fixed before the first result.** No task is significantly worse than in Unsloth's file of the same size.
- **20% smaller than the usual 4-bit, with 41% less memory.** The 4540 MB file changed by −0.39 points in Vietnamese (95% interval −2.16 to +1.10) and −0.69 in English (−2.11 to +0.16). That keeps our promise of at most 1 point on average, but a loss of 2 points is not ruled out. It writes at 95% of the speed and reads the prompt 26% slower.
- **At 4316 MB we beat Unsloth's Q3_K_S in reading in both languages,** by 2.3 and 2.5 points. On the 4B model it was the other way round in English.
- **At 3649 MB Vietnamese reading is 10 points better than in Unsloth's file,** and it writes almost twice as fast. In English the two do not differ clearly in any task but the mean of ours is 0.9 lower, and ours needs 14% more memory.

All tasks and intervals: [the report](results/qwen9b/REPORT.md).

### Qwen3.5-4B, the first model made with the command

| File | Size | Peak memory on a CPU | Writing, tokens per second | Four tasks, Vietnamese | Four tasks, English | Distance, Vietnamese | Distance, English | Check |
|---|---|---|---|---|---|---|---|---|
| Original (BF16) | 8424 MB | | | 84.1 | 86.4 | 0 | 0 | |
| Usual 4-bit (Unsloth Q4_K_M) | 2741 MB | 4291 MB | 5.7 | 83.4 | 86.3 | 0.020 | 0.015 | good |
| **Noospress 2190 MB Fast** | 2190 MB | 2743 MB | 5.6 | **84.2** | **86.4** | **0.046** | **0.039** | careful |
| Noospress 2106 MB Fast, *not published* | 2106 MB | 2653 MB | 5.7 | 82.5 | 86.1 | 0.059 | 0.051 | good |
| Unsloth Q3_K_S | 2106 MB | 2436 MB | 5.7 | 84.0 | 87.5 | 0.121 | 0.089 | careful |
| **Noospress 1760 MB Fast** | 1760 MB | 2247 MB | 6.0 | **81.4** | **84.1** | **0.166** | **0.148** | careful |
| Unsloth UD-IQ2_M | 1760 MB | 1949 MB | 3.2 | 78.9 | 82.5 | 0.281 | 0.197 | do not use |

- **Here the promise holds, as far as we can measure.** The 2190 MB file is 20.1% smaller than the usual 4-bit, needs 36% less memory and writes as fast. The four tasks changed by +0.85 points in Vietnamese (95% interval −0.61 to +2.62) and +0.07 in English (−1.52 to +1.39), so a loss of a little more than 1 point in English is not ruled out. It reads the prompt 26% slower. The check says careful because a few Chinese characters slipped into 8 of 325 Vietnamese translations (3 in the original).
- **At 1760 MB our file is clearly better than Unsloth's of the same size** in reading and translation in both languages, and writes almost twice as fast. It needs 15% more memory.
- **One of our three files failed [the rule](CONTRACT-4-qwen4b.md), so we did not publish it.** The 2106 MB file is closer to the original than Unsloth's Q3_K_S, but answers 2.2 points fewer English reading questions.
- **Unsloth's Q3_K_S is a good file for this model.** Its scores are as high as ours at 2190 MB, and it is a little smaller. So a smaller distance does not always mean more right answers.
- **The limits of `check` were tried on a model they were not made on.** Without an answer key they gave the same level as the lost points in 6 of 12 cases and a stricter one in 6, never a milder one.

Speed: 4 threads of a Xeon 2.00 GHz, mean of 4 rounds. All tasks and intervals: [the report](results/qwen4b/REPORT.md).

### Qwen3.5-2B, the first files

| File | Size | Four tasks, Vietnamese | Four tasks, English | Distance, Vietnamese | Distance, English |
|---|---|---|---|---|---|
| Original (BF16) | 3776 MB | 75.1 | 83.9 | 0 | 0 |
| Usual 4-bit (Unsloth Q4_K_M) | 1281 MB | 73.9 | 82.5 | 0.025 | 0.019 |
| **Noospress 1024 MB** | 1024 MB | **74.1** | **81.3** | **0.048** | **0.039** |
| **Noospress 1024 MB Fast** | 1024 MB | **72.1** | **80.5** | **0.049** | **0.041** |
| Unsloth Q3_K_S | 1031 MB | 62.9 | 75.3 | 0.185 | 0.131 |
| **Noospress 932 MB** | 932 MB | **64.2** | **73.9** | **0.085** | **0.074** |
| **Noospress 932 MB Fast** | 932 MB | **67.9** | **79.4** | **0.099** | **0.086** |
| Unsloth UD-IQ3_XXS | 932 MB | 56.5 | 70.9 | 0.208 | 0.140 |
| **Noospress 860 MB** | 860 MB | **65.2** | **73.7** | **0.135** | **0.129** |
| **Noospress 860 MB Fast** | 860 MB | **65.7** | **78.9** | **0.148** | **0.142** |
| Unsloth UD-IQ2_M | 860 MB | 44.0 | 54.3 | 0.381 | 0.249 |
| **Noospress 768 MB** | 768 MB | **57.6** | **65.5** | **0.223** | **0.204** |
| Unsloth UD-IQ2_XXS | 768 MB | 22.0 | 27.9 | 1.063 | 0.632 |

What we found, good and bad:

- **At every size of this model our files are closer to the original than Unsloth's file of the same size**, in both languages, and no task is significantly worse. The rules were written down before the results, for the [first files](CONTRACT.md) and for the [fast ones](CONTRACT-2-fast.md).
- **We missed our own promise.** We wanted 20% less than the usual 4-bit with at most 1 point lost. The 1024 MB file is 20.06% smaller. Vietnamese changed by +0.15 points (95% interval −2.75 to +3.16), but English lost 1.18 (−3.30 to +1.06). The fast file of that size lost 1.84 and 2.04.
- **Below 1 GB the loss is large.** Vietnamese reading falls from 71.7 (4-bit) to 65.1 or 59.4 at 932 MB (fast or first file) and 46.6 at 768 MB, where guessing gives 25. Use the smallest files only when nothing else fits.
- **The gain comes mostly from the recipe, not from the language of the text.** We expected Vietnamese calibration text to be the key. With Unsloth's own importance matrix in our recipe the results are almost as good; mixed English and Vietnamese text brings the Vietnamese distance down by another 3 to 8%.
- **Small can be fast, for a small price.** On a CPU our first files write 21 to 46% slower than the usual 4-bit. The fast files write at least as fast as it. They are 4 to 16% further from the original than the first files of the same size. At 1024 MB they also score a little lower, within the uncertainty. At 932 and 860 MB they score higher, mostly in English function calling and Vietnamese reading.

| On a CPU, 4 threads (Xeon 2.20 GHz) | Peak memory | Writing, tokens per second |
|---|---|---|
| Usual 4-bit (Unsloth Q4_K_M) | 1971 MB | 12.1 |
| Unsloth Q3_K_S | 1250 MB | 12.4 |
| Noospress 1024 MB | 1491 MB | 9.5 |
| **Noospress 1024 MB Fast** | 1492 MB | **12.3** |
| Noospress 932 MB | 1400 MB | 6.7 |
| **Noospress 932 MB Fast** | 1398 MB | **13.1** |
| Noospress 860 MB | 1040 MB | 6.6 |
| **Noospress 860 MB Fast** | 1037 MB | **12.7** |

Mean of 4 rounds in one session. The 768 MB file was timed in an earlier session: 945 MB of memory and 6.6 tokens per second, where the usual 4-bit reached 12.4.

A short check on one laptop (Core i5-10210U, other programs running) shows the same direction: 12.2 against 9.9 tokens per second at 1024 MB, fast against first file, and 12.8 against 7.9 at 860 MB. The usual 4-bit was not timed there.

Each task and all intervals: [the first 22 files](results/REPORT.md) and [the fast files](results/fast/REPORT.md). Every single answer: `results/raw/`.

## Usage

The files are normal GGUF, nothing else has to be installed. Take the largest one that fits your free memory:

| Free memory | File |
|---|---|
| 6 GB or more | Qwen3.5-9B, 4540 MB Fast |
| about 5 GB | Qwen3.5-9B, 3649 MB Fast |
| about 3.5 GB | Qwen3.5-4B, 2190 MB Fast |
| about 3 GB | Qwen3.5-4B, 1760 MB Fast |
| about 2 GB | Qwen3.5-2B, 1024 MB, or 1024 MB Fast if the first one writes too slowly |
| about 1.5 GB | Qwen3.5-2B, 860 MB Fast |

```bash
ollama run hf.co/noosforge/Qwen3.5-4B-Noospress-GGUF:Qwen3.5-4B-Noospress-2190MB-Fast.gguf
```

```bash
ollama run hf.co/noosforge/Qwen3.5-2B-Noospress-GGUF:Qwen3.5-2B-Noospress-1024MB.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-2B-Noospress-GGUF --hf-file Qwen3.5-2B-Noospress-1024MB.gguf
```

For another file, change the size in the name, for example `Qwen3.5-2B-Noospress-860MB-Fast.gguf`.

In LM Studio, search for `noosforge/Qwen3.5`. The files are for text only, without the vision part of the model.

## The recipe

Everything is done with [llama.cpp](https://github.com/ggml-org/llama.cpp) b13846. The idea that does most of the work, choosing the type of each tensor by its measured effect, is llama.cpp's own (`--target-scoring measured`).

1. Collect an importance matrix from Wikipedia text, half English and half Vietnamese (250,000 tokens).
2. Measure for each of the 187 weight tensors how far the model moves away when only that one gets worse (`llama-imatrix --dkl-probe`).
3. Let `llama-quantize --target-size` spend the bytes where they matter most.

For the fast files, step 3 may not use the types that a CPU computes slowly. We [timed each type alone](CONTRACT-2-fast.md) and left the slow ones out before any score was known. The slowest, IQ3_S, writes 3 times slower than Q3_K at the same size.

The last step can run with little memory: with `--max-buffer-size 256` it peaked at 1.3 GB when the scores were already there. The first two need more; we ran them on a GPU.

## Measure it again

```bash
git clone https://github.com/Noosforge-Laboratory/noospress && cd noospress
uv sync
uv run pytest                                                          # about 2 minutes
uv run python -m noospress.report --results results --data data       # the report from the raw answers
uv run python -m noospress.report_fast --results results --data data  # the same for the fast files
uv run python -m noospress.report_model qwen4b                         # the same for the 4B files, or qwen9b
uv run python kaggle/launch.py push                                    # all of it, on your own Kaggle account
```

That command makes the first files; add `--recipe step2 --builds s1024-fast,s932-fast,s860-fast` for the fast ones. The full run took about 11 hours of a free Kaggle GPU (T4), the fast files another 1.2. The notebook and the data set it makes are private.

## Limits

- Three models of one family, with 2, 4 and 9 billion parameters. Nothing here says how larger models or other families behave.
- Compared with Unsloth's files of 2 March 2026 for these models, the newest there on 31 December 2026. Their newer methods for other models were not tested.
- The Vietnamese text for the distance is translated from English. Text first written in Vietnamese was not measured.
- The test sets for function calling (70 questions in each language) and long documents (40) are small, so their scores are uncertain.
- The long documents come from Wikipedia, like our calibration text, though not from the same articles.
- 45 of the 105 function-calling questions in each language were written by an AI. No calibration text was, as far as we know.
- Speed was measured on one type of server CPU, with only a short check on one laptop. Processors of another kind, such as those in phones, may favour other types.

## Documentation

| Document | Content |
|---|---|
| [CONTRACT.md](CONTRACT.md) | The question, the rule and the changes to it, all from before the first result |
| [CONTRACT-3-check.md](CONTRACT-3-check.md) | When a smaller file is good, careful or do not use |
| [results/check/REPORT.md](results/check/REPORT.md) | That rule on 24 files |
| [results/modes/README.md](results/modes/README.md) | The measured and the estimated mode compared |
| [CONTRACT-4-qwen4b.md](CONTRACT-4-qwen4b.md) | The rule for the 4B files |
| [results/qwen4b/REPORT.md](results/qwen4b/REPORT.md) | All results of the 4B files, with intervals |
| [CONTRACT-5-qwen9b.md](CONTRACT-5-qwen9b.md) | The rule for the 9B files |
| [results/qwen9b/REPORT.md](results/qwen9b/REPORT.md) | All results of the 9B files, with intervals |
| [CONTRACT-2-fast.md](CONTRACT-2-fast.md) | The rule for the fast files, and the speed of each type |
| [results/REPORT.md](results/REPORT.md) | All results of the first files, with intervals |
| [results/fast/REPORT.md](results/fast/REPORT.md) | All results of the fast files |
| [data/SOURCES.md](data/SOURCES.md) | Where each text comes from and how it was filtered |

## Contributing

Read the [contributing guide](https://github.com/Noosforge-Laboratory/.github/blob/main/CONTRIBUTING.md). Texts and questions in other languages help the most: [how to add your language](docs/ADD-A-LANGUAGE.md).

## Security

Please do not open a public issue for a security problem. Read the [security policy](https://github.com/Noosforge-Laboratory/.github/blob/main/SECURITY.md).

## License

Code: [Apache-2.0](LICENSE). The texts keep the licenses of their sources, see [data/LICENSE.md](data/LICENSE.md). The models come from [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) and [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), Apache-2.0.
