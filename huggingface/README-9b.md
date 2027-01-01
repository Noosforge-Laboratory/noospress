---
license: apache-2.0
base_model: Qwen/Qwen3.5-9B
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

# Qwen3.5-9B, Noospress GGUF

Smaller files of [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) for computers without a graphics card, with their measured loss in English and Vietnamese. Text only, without the vision part. Made with the open command [`noospress press`](https://github.com/Noosforge-Laboratory/noospress), nothing adjusted by hand.

## Which file

| File | Size | Peak memory on a CPU | Writing on a CPU, tokens/s | Four tasks, Vietnamese | Four tasks, English | Our check says |
|---|---|---|---|---|---|---|
| `Qwen3.5-9B-Noospress-4540MB-Fast.gguf` | 4540 MB | 5061 MB | 3.3 | 86.0 | 88.1 | **good** |
| `Qwen3.5-9B-Noospress-4316MB-Fast.gguf` | 4316 MB | 5028 MB | 3.4 | 86.3 | 88.1 | **careful** |
| `Qwen3.5-9B-Noospress-3649MB-Fast.gguf` | 3649 MB | 4388 MB | 3.6 | 85.5 | 86.8 | **careful** |
| *Unsloth `Q4_K_M`, for comparison* | 5681 MB | 8605 MB | 3.5 | 86.4 | 88.8 | good |
| *Unsloth `Q3_K_S`, for comparison* | 4317 MB | 4733 MB | 3.4 | 84.9 | 86.7 | careful |
| *Unsloth `UD-IQ2_M`, for comparison* | 3649 MB | 3844 MB | 1.9 | 82.3 | 87.7 | careful |
| *Original, BF16* | | | | 87.5 | 88.8 | |

*Four tasks* is the mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. *Our check* is the verdict of `noospress check`, by [limits fixed beforehand](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md). Speed and memory: Intel(R) Xeon(R) CPU @ 2.00GHz, 4 threads, a short text; a longer context needs more memory.

```bash
ollama run hf.co/noosforge/Qwen3.5-9B-Noospress-GGUF:Qwen3.5-9B-Noospress-4540MB-Fast.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-9B-Noospress-GGUF --hf-file Qwen3.5-9B-Noospress-4540MB-Fast.gguf
```

## What to know before you use it

- **4540 MB**, against the usual 4-bit (Q4_K_M): Vietnamese -0.39 points [-2.16, +1.10], English -0.69 points [-2.11, +0.16].
- **4316 MB**, against the usual 4-bit (Q4_K_M): Vietnamese -0.08 points [-1.68, +1.28], English -0.69 points [-2.13, +0.20].
- **3649 MB**, against the usual 4-bit (Q4_K_M): Vietnamese -0.81 points [-2.84, +1.28], English -1.96 points [-3.88, -0.52].
- The 4316 MB file scores as high as the 4540 MB one, but is further from the original.
- On a CPU, our files read a long prompt 25 to 28% slower than the usual 4-bit; they write at 95 to 104% of its speed.
- In brackets: 95% interval. Only English and Vietnamese were measured; other languages may have lost more.
- Compared with [Unsloth's files](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) of 2 March 2026.
- It is a small model: it can state wrong facts with confidence.

All results and the rule fixed before the first one: [the report](https://github.com/Noosforge-Laboratory/noospress/blob/main/results/qwen9b/REPORT.md).

## Tiếng Việt

Các file nhỏ hơn của Qwen3.5-9B cho máy không có card đồ họa, kèm điểm đo được bằng tiếng Việt và tiếng Anh. Chỉ dùng cho văn bản.

- **4540 MB:** 86,0 điểm tiếng Việt, 88,1 điểm tiếng Anh, viết 3,3 token mỗi giây, RAM tối đa 5061 MB. Kết luận của phép kiểm tra: dùng tốt.
- **4316 MB:** 86,3 điểm tiếng Việt, 88,1 điểm tiếng Anh, viết 3,4 token mỗi giây, RAM tối đa 5028 MB. Kết luận của phép kiểm tra: cần cẩn thận.
- **3649 MB:** 85,5 điểm tiếng Việt, 86,8 điểm tiếng Anh, viết 3,6 token mỗi giây, RAM tối đa 4388 MB. Kết luận của phép kiểm tra: cần cẩn thận.
- Bản 4-bit thông dụng để so sánh: 5681 MB, 86,4 và 88,8 điểm, 3,5 token mỗi giây, RAM tối đa 8605 MB.
- Đây là model nhỏ, có thể nói sai mà vẫn rất tự tin.

Kết quả đầy đủ và cách tự nén: [Noospress trên GitHub](https://github.com/Noosforge-Laboratory/noospress/blob/main/README.vi.md).
