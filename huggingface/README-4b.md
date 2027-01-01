---
license: apache-2.0
base_model: Qwen/Qwen3.5-4B
base_model_relation: quantized
library_name: gguf
pipeline_tag: text-generation
language:
- en
- vi
tags:
- gguf
- llama.cpp
- ollama
- noospress
- quantized
---

# Qwen3.5-4B, Noospress GGUF

Smaller files of [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) for computers without a graphics card, with their measured loss in English and Vietnamese. Text only, without the vision part. Made with the open command [`noospress press`](https://github.com/Noosforge-Laboratory/noospress), nothing adjusted by hand.

## Which file

| File | Size | Peak memory on a CPU | Writing on a CPU, tokens/s | Four tasks, Vietnamese | Four tasks, English | Our check says |
|---|---|---|---|---|---|---|
| `Qwen3.5-4B-Noospress-2190MB-Fast.gguf` | 2190 MB | 2743 MB | 5.6 | 84.2 | 86.4 | **careful** |
| `Qwen3.5-4B-Noospress-1760MB-Fast.gguf` | 1760 MB | 2247 MB | 6.0 | 81.4 | 84.1 | **careful** |
| *Unsloth `Q4_K_M`, for comparison* | 2741 MB | 4291 MB | 5.7 | 83.4 | 86.3 | good |
| *Unsloth `Q3_K_S`, for comparison* | 2106 MB | 2436 MB | 5.7 | 84.0 | 87.5 | careful |
| *Unsloth `UD-IQ2_M`, for comparison* | 1760 MB | 1949 MB | 3.2 | 78.9 | 82.5 | do not use |
| *Original, BF16* | | | | 84.1 | 86.4 | |

*Four tasks* is the mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. *Our check* is the verdict of `noospress check`, by [limits fixed beforehand](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md). Speed and memory: Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads, a short text; a longer context needs more memory.

```bash
ollama run hf.co/noosforge/Qwen3.5-4B-Noospress-GGUF:Qwen3.5-4B-Noospress-2190MB-Fast.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-4B-Noospress-GGUF --hf-file Qwen3.5-4B-Noospress-2190MB-Fast.gguf
```

## What to know before you use it

- **2190 MB**, against the usual 4-bit (Q4_K_M): Vietnamese +0.85 points [-0.61, +2.62], English +0.07 points [-1.52, +1.39].
- **1760 MB**, against the usual 4-bit (Q4_K_M): Vietnamese -1.96 points [-4.31, +0.04], English -2.23 points [-4.76, -0.12].
- **Not published, because it did not meet our rule:** 2106 MB (against unsloth-Q3_K_S: reading in English is significantly worse (-2.2 points)).
- The 2190 MB file is marked *careful* because a few Chinese characters slipped into 8 of 325 Vietnamese translations; the original does it in 3.
- **Unsloth's Q3_K_S (2106 MB) is a good alternative for this model:** it scores as high as our 2190 MB file and is a little smaller, although it is further from the original.
- Our 2190 MB file reads a long prompt about 26% slower than the usual 4-bit on a CPU; it writes as fast.
- In brackets: 95% interval. Only English and Vietnamese were measured; other languages may have lost more.
- Compared with [Unsloth's files](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) of 2 March 2026.
- It is a small model: it can state wrong facts with confidence.

All results and the rule fixed before the first one: [the report](https://github.com/Noosforge-Laboratory/noospress/blob/main/results/qwen4b/REPORT.md).

## Tiếng Việt

Các file nhỏ hơn của Qwen3.5-4B cho máy không có card đồ họa, kèm điểm đo được bằng tiếng Việt và tiếng Anh. Chỉ dùng cho văn bản.

- **2190 MB:** 84,2 điểm tiếng Việt, 86,4 điểm tiếng Anh, viết 5,6 token mỗi giây, RAM tối đa 2743 MB. Kết luận của phép kiểm tra: cần cẩn thận.
- **1760 MB:** 81,4 điểm tiếng Việt, 84,1 điểm tiếng Anh, viết 6,0 token mỗi giây, RAM tối đa 2247 MB. Kết luận của phép kiểm tra: cần cẩn thận.
- Bản 4-bit thông dụng để so sánh: 2741 MB, 83,4 và 86,3 điểm, 5,7 token mỗi giây, RAM tối đa 4291 MB.
- Đây là model nhỏ, có thể nói sai mà vẫn rất tự tin.

Kết quả đầy đủ và cách tự nén: [Noospress trên GitHub](https://github.com/Noosforge-Laboratory/noospress/blob/main/README.vi.md).
