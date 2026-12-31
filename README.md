<a id="top"></a>

<div align="center">

<img src="docs/images/logo.svg" alt="Noospress" width="96">

<h1>Noospress</h1>

<p><b>Lighter local models, measured in your language</b></p>

<p>Small GGUF files for Ollama, LM Studio and llama.cpp, for computers with little memory.<br>Every file comes with its scores in English and Vietnamese, also where it loses.</p>

<p>
<img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12 or newer">
<img src="https://img.shields.io/badge/llama.cpp-b13846-555?style=flat-square" alt="llama.cpp b13846">
<a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-2EAD33?style=flat-square" alt="License: Apache-2.0"></a>
</p>

<p>
<a href="https://huggingface.co/noosforge/Qwen3.5-2B-Noospress-GGUF"><b>Download the models</b></a> · <a href="#results"><b>Results</b></a> · <a href="#usage"><b>Usage</b></a> · <a href="#limits"><b>Limits</b></a> · <a href="README.vi.md"><b>Tiếng Việt</b></a>
</p>

</div>

---

> **Status:** v0.1.0, a first experiment with one model, Qwen3.5-2B, in two languages. There is no one-command tool for your own model yet.

> **Author:** Nguyễn Huỳnh Đăng Nhựt ([@nhdnhut](https://github.com/nhdnhut)). AI agents write most of this project.

> **Why we built it**
>
> A model that fits in the memory of an old laptop is often made so small that it stops being useful, and the page you download it from rarely says how much was lost, least of all in a language other than English. We want small files whose loss is measured and written next to them.

## Results

Qwen3.5-2B, scores on the test half of the data. *Four tasks* is the plain mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. *Distance* is the KL divergence to the original model: lower is closer.

| File | Size | Four tasks, Vietnamese | Four tasks, English | Distance, Vietnamese | Distance, English |
|---|---|---|---|---|---|
| Original (BF16) | 3776 MB | 75.1 | 83.9 | 0 | 0 |
| Usual 4-bit (Unsloth Q4_K_M) | 1281 MB | 73.9 | 82.5 | 0.025 | 0.019 |
| **Noospress 1024 MB** | 1024 MB | **74.1** | **81.3** | **0.048** | **0.039** |
| Unsloth Q3_K_S | 1031 MB | 62.9 | 75.3 | 0.185 | 0.131 |
| **Noospress 932 MB** | 932 MB | **64.2** | **73.9** | **0.085** | **0.074** |
| Unsloth UD-IQ3_XXS | 932 MB | 56.5 | 70.9 | 0.208 | 0.140 |
| **Noospress 860 MB** | 860 MB | **65.2** | **73.7** | **0.135** | **0.129** |
| Unsloth UD-IQ2_M | 860 MB | 44.0 | 54.3 | 0.381 | 0.249 |
| **Noospress 768 MB** | 768 MB | **57.6** | **65.5** | **0.223** | **0.204** |
| Unsloth UD-IQ2_XXS | 768 MB | 22.0 | 27.9 | 1.063 | 0.632 |

What we found, good and bad:

- **At all four sizes our file is closer to the original than Unsloth's file of the same size**, in both languages, and no task is significantly worse. The rule for this was [written down before the first result](CONTRACT.md).
- **We missed our own promise.** We wanted 20% less than the usual 4-bit with at most 1 point lost. The 1024 MB file is 20.06% smaller. Vietnamese changed by +0.15 points (95% interval −2.75 to +3.16), but English lost 1.18 (−3.30 to +1.06).
- **Below 1 GB the loss is large.** Vietnamese reading falls from 71.7 (4-bit) to 59.4 at 932 MB and 46.6 at 768 MB, where guessing gives 25. Use the smallest files only when nothing else fits.
- **The gain comes mostly from the recipe, not from the language of the text.** We expected Vietnamese calibration text to be the key. With Unsloth's own importance matrix in our recipe the results are almost as good; mixed English and Vietnamese text brings the Vietnamese distance down by another 3 to 8%.
- **Small is not fast.** On a CPU with 4 threads our files write 21 to 46% slower than the usual 4-bit.

| On a CPU, 4 threads (Xeon 2.00 GHz) | Peak memory | Writing, tokens per second |
|---|---|---|
| Usual 4-bit (Unsloth Q4_K_M) | 1971 MB | 12.4 |
| Unsloth Q3_K_S | 1248 MB | 12.0 |
| Noospress 1024 MB | 1491 MB | 9.7 |
| Noospress 932 MB | 1400 MB | 7.5 |
| Noospress 860 MB | 1040 MB | 7.2 |
| Noospress 768 MB | 945 MB | 6.6 |

All 22 files, each task and all intervals: [results/REPORT.md](results/REPORT.md). Every single answer: `results/raw/`.

## Usage

The files are normal GGUF, nothing else has to be installed. Take the 1024 MB file unless your memory is too small for it.

```bash
ollama run hf.co/noosforge/Qwen3.5-2B-Noospress-GGUF:Qwen3.5-2B-Noospress-1024MB.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-2B-Noospress-GGUF --hf-file Qwen3.5-2B-Noospress-1024MB.gguf
```

In LM Studio, search for `noosforge/Qwen3.5-2B-Noospress-GGUF`. The files are for text only, without the vision part of the model.

## The recipe

Everything is done with [llama.cpp](https://github.com/ggml-org/llama.cpp) b13846. The idea that does most of the work, choosing the type of each tensor by its measured effect, is llama.cpp's own (`--target-scoring measured`).

1. Collect an importance matrix from Wikipedia text, half English and half Vietnamese (250,000 tokens).
2. Measure for each of the 187 weight tensors how far the model moves away when only that one gets worse (`llama-imatrix --dkl-probe`).
3. Let `llama-quantize --target-size` spend the bytes where they matter most.

The last step can run with little memory: with `--max-buffer-size 256` it peaked at 1.3 GB when the scores were already there. The first two need more; we ran them on a GPU.

## Measure it again

```bash
git clone https://github.com/Noosforge-Laboratory/noospress && cd noospress
uv sync
uv run pytest                                                          # about 2 minutes
uv run python -m noospress.report --results results --data data       # the report from the raw answers
uv run python kaggle/launch.py push                                    # all of it, on your own Kaggle account
```

The full run took about 11 hours of a free Kaggle GPU (T4). The notebook and the data set it makes are private.

## Limits

- One model of 2 billion parameters. Nothing here says how larger models behave.
- Compared with Unsloth's files of 2 March 2026 for this model, the newest there on 31 December 2026. Their newer methods for other models were not tested.
- The Vietnamese text for the distance is translated from English. Text first written in Vietnamese was not measured.
- The test sets for function calling (70 questions in each language) and long documents (40) are small, so their scores are uncertain.
- The long documents come from Wikipedia, like our calibration text, though not from the same articles.
- 45 of the 105 function-calling questions in each language were written by an AI. No calibration text was, as far as we know.
- Speed was measured on one type of server CPU, not on an old laptop or a phone.

## Documentation

| Document | Content |
|---|---|
| [CONTRACT.md](CONTRACT.md) | The question, the rule and the changes to it, all from before the first result |
| [CONTRACT-2-fast.md](CONTRACT-2-fast.md) | The next step, not done yet: files that are also fast on a CPU |
| [results/REPORT.md](results/REPORT.md) | All results, with intervals |
| [data/SOURCES.md](data/SOURCES.md) | Where each text comes from and how it was filtered |

## Contributing

Read the [contributing guide](https://github.com/Noosforge-Laboratory/.github/blob/main/CONTRIBUTING.md). Test texts and calibration texts in other languages help the most.

## Security

Please do not open a public issue for a security problem. Read the [security policy](https://github.com/Noosforge-Laboratory/.github/blob/main/SECURITY.md).

## License

Code: [Apache-2.0](LICENSE). The texts keep the licenses of their sources, see [data/LICENSE.md](data/LICENSE.md). The models come from [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), Apache-2.0.
