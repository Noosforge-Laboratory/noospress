---
license: apache-2.0
base_model: Qwen/Qwen3.5-2B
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

# Qwen3.5-2B, Noospress GGUF

Small files of [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) for computers with little memory, with their measured loss in English and Vietnamese. Text only, without the vision part. Made by [Noospress](https://github.com/Noosforge-Laboratory/noospress), an experiment at version 0.1.0.

## Which file

| File | Size | Peak memory on a CPU | Four tasks, Vietnamese | Four tasks, English | Take it when |
|---|---|---|---|---|---|
| `Qwen3.5-2B-Noospress-1024MB.gguf` | 1024 MB | 1491 MB | 74.1 | 81.3 | **you are not sure** |
| `Qwen3.5-2B-Noospress-932MB.gguf` | 932 MB | 1400 MB | 64.2 | 73.9 | rarely: closer to the original than 860 MB, but it scores about the same and needs more memory |
| `Qwen3.5-2B-Noospress-860MB.gguf` | 860 MB | 1040 MB | 65.2 | 73.7 | memory is short, and you accept a clear loss |
| `Qwen3.5-2B-Noospress-768MB.gguf` | 768 MB | 945 MB | 57.6 | 65.5 | nothing else fits: the loss is large |
| *Usual 4-bit, for comparison (Unsloth Q4_K_M)* | *1281 MB* | *1971 MB* | *73.9* | *82.5* | *you have the memory: it is also faster on a CPU* |
| *Original, BF16* | *3776 MB* | | *75.1* | *83.9* | |

*Four tasks* is the mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. Memory was measured with 4 threads and a short text; a longer context needs more.

```bash
ollama run hf.co/noosforge/Qwen3.5-2B-Noospress-GGUF:Qwen3.5-2B-Noospress-1024MB.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-2B-Noospress-GGUF --hf-file Qwen3.5-2B-Noospress-1024MB.gguf
```

## What to know before you use it

- At each of the four sizes, the file is closer to the original than the file of the same size in [unsloth/Qwen3.5-2B-GGUF](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF) (of 2 March 2026), in both languages.
- Our goal was to lose at most 1 point against the usual 4-bit at 20% less size. The 1024 MB file missed it: Vietnamese +0.15 points, English −1.18, both with an uncertainty of 2 to 3 points.
- On a CPU these files write 21 to 46% slower than the usual 4-bit.
- Vietnamese reading falls from 71.7 (usual 4-bit) to 69.2 at 1024 MB and 46.6 at 768 MB, where guessing gives 25.
- Only English and Vietnamese were measured. Other languages of the model may have lost more.
- It is a model with 2 billion parameters: it states wrong facts with confidence.

All results, the rule fixed before the first one, and each single answer: [the report on GitHub](https://github.com/Noosforge-Laboratory/noospress/blob/main/results/REPORT.md).

## How it was made

With llama.cpp b13846: an importance matrix from 250,000 tokens of English and Vietnamese Wikipedia, the measured effect of each tensor (`llama-imatrix --dkl-probe`), then `llama-quantize --target-size --target-scoring measured`. The label "IQ3_S" or "IQ4_XS" in a file is only its most frequent type, each file mixes several.

The weights are byte for byte the ones that were measured. Only information in the header changed afterwards: the type label and who made the file. SHA-256 of the file and of the measured one: `files.json`.

---

## Tiếng Việt

Các file nhỏ của Qwen3.5-2B cho máy ít RAM, kèm điểm đo được bằng tiếng Việt và tiếng Anh. Chỉ dùng cho văn bản.

- **Nên lấy file 1024 MB** nếu bạn không chắc. File này gần ngang bản 4-bit thông dụng ở tiếng Việt (74,1 so với 73,9) và kém 1,18 điểm ở tiếng Anh, với sai số khoảng 2 đến 3 điểm.
- **File 860 MB** hợp với máy thiếu RAM hơn, nhưng kém đi thấy rõ. **File 768 MB** mất nhiều, chỉ dùng khi không còn file nào khác vừa máy.
- Trên CPU, các file này viết **chậm hơn** bản 4-bit thông dụng từ 21 đến 46%. Nếu máy đủ RAM thì cứ dùng bản 4-bit.
- Đây là model nhỏ, có thể nói sai mà vẫn rất tự tin.

Kết quả đầy đủ và cách làm: [Noospress trên GitHub](https://github.com/Noosforge-Laboratory/noospress/blob/main/README.vi.md).
