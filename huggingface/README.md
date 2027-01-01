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

Small files of [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) for computers with little memory, with their measured loss in English and Vietnamese. Text only, without the vision part. Made by [Noospress](https://github.com/Noosforge-Laboratory/noospress), an experiment at version 0.2.0.

**More memory?** [Qwen3.5-4B](https://huggingface.co/noosforge/Qwen3.5-4B-Noospress-GGUF) in 2190 MB and 1760 MB answers clearly better. **Another model?** [Press it yourself](https://github.com/Noosforge-Laboratory/noospress).

## Which file

| File | Size | Peak memory on a CPU | Writing on a CPU, tokens/s | Four tasks, Vietnamese | Four tasks, English | Our check says | Take it when |
|---|---|---|---|---|---|---|---|
| `Qwen3.5-2B-Noospress-1024MB.gguf` | 1024 MB | 1491 MB | 9.5 | 74.1 | 81.3 | good | **you want the best answers** |
| `Qwen3.5-2B-Noospress-1024MB-Fast.gguf` | 1024 MB | 1492 MB | 12.3 | 72.1 | 80.5 | careful | **you have no graphics card and the first one is too slow** |
| `Qwen3.5-2B-Noospress-932MB-Fast.gguf` | 932 MB | 1398 MB | 13.1 | 67.9 | 79.4 | careful | 1024 MB is just too much |
| `Qwen3.5-2B-Noospress-932MB.gguf` | 932 MB | 1400 MB | 6.7 | 64.2 | 73.9 | **do not use** | never: the fast file scores higher |
| `Qwen3.5-2B-Noospress-860MB-Fast.gguf` | 860 MB | 1037 MB | 12.7 | 65.7 | 78.9 | careful | **memory is short**, and you accept a clear loss |
| `Qwen3.5-2B-Noospress-860MB.gguf` | 860 MB | 1040 MB | 6.6 | 65.2 | 73.7 | **do not use** | never: the fast file scores as high or higher |
| `Qwen3.5-2B-Noospress-768MB.gguf` | 768 MB | 945 MB | 6.6* | 57.6 | 65.5 | **do not use** | nothing else fits: the loss is large |
| *Usual 4-bit, for comparison (Unsloth Q4_K_M)* | *1281 MB* | *1971 MB* | *12.1* | *73.9* | *82.5* | *good* | *you have the memory* |
| *Original, BF16* | *3776 MB* | | | *75.1* | *83.9* | | |

*Our check* is the verdict of `noospress check`, by [limits that were fixed](https://github.com/Noosforge-Laboratory/noospress/blob/main/CONTRACT-3-check.md) before broken answers were counted. Three files that we published ourselves do not pass it. They stay here so that links keep working.

*Four tasks* is the mean of reading, translation, function calling and finding a fact in a long document, from 0 to 100. Speed and memory were measured with 4 threads on a server CPU (Xeon 2.20 GHz) and a short text; a longer context needs more memory. *The 768 MB file was timed in an earlier session, where the usual 4-bit reached 12.4.

```bash
ollama run hf.co/noosforge/Qwen3.5-2B-Noospress-GGUF:Qwen3.5-2B-Noospress-1024MB.gguf
```

For another file, change its name at the end. With llama.cpp:

```bash
llama-server -hf noosforge/Qwen3.5-2B-Noospress-GGUF --hf-file Qwen3.5-2B-Noospress-1024MB.gguf
```

## What to know before you use it

- At each size, our files are closer to the original than the file of the same size in [unsloth/Qwen3.5-2B-GGUF](https://huggingface.co/unsloth/Qwen3.5-2B-GGUF) (of 2 March 2026), in both languages.
- Our goal was to lose at most 1 point against the usual 4-bit at 20% less size. No file reached it. 1024 MB: Vietnamese +0.15 points, English −1.18. 1024 MB Fast: −1.84 and −2.04. All with an uncertainty of about 2 to 3 points.
- On a CPU the files without "Fast" write 21 to 46% slower than the usual 4-bit. The fast ones write at least as fast as it, and are 4 to 16% further from the original than the other file of the same size. Speed was measured on one type of server CPU, with a short check on one laptop (Core i5-10210U: 12.8 against 7.9 tokens/s at 860 MB, fast against the other file).
- Vietnamese reading falls from 71.7 (usual 4-bit) to 69.2 at 1024 MB and 46.6 at 768 MB, where guessing gives 25.
- Only English and Vietnamese were measured. Other languages of the model may have lost more.
- It is a model with 2 billion parameters: it states wrong facts with confidence.

All results, the rules fixed before them, and each single answer are on GitHub: [the first files](https://github.com/Noosforge-Laboratory/noospress/blob/main/results/REPORT.md) and [the fast files](https://github.com/Noosforge-Laboratory/noospress/blob/main/results/fast/REPORT.md).

## How it was made

With llama.cpp b13846: an importance matrix from 250,000 tokens of English and Vietnamese Wikipedia, the measured effect of each tensor (`llama-imatrix --dkl-probe`), then `llama-quantize --target-size --target-scoring measured`. For the fast files, the types that a CPU computes slowly are left out (`--target-exclude`). The label "IQ3_S" or "IQ4_XS" in a file is only its most frequent type, each file mixes several.

The weights are byte for byte the ones that were measured. Only information in the header changed afterwards: the type label and who made the file. SHA-256 of the file and of the measured one: `files.json`.

---

## Tiếng Việt

Các file nhỏ của Qwen3.5-2B cho máy ít RAM, kèm điểm đo được bằng tiếng Việt và tiếng Anh. Chỉ dùng cho văn bản.

- **Muốn câu trả lời tốt nhất: lấy file 1024 MB.** File này gần ngang bản 4-bit thông dụng ở tiếng Việt (74,1 so với 73,9) và kém 1,18 điểm ở tiếng Anh, với sai số khoảng 2 đến 3 điểm.
- **Máy không có card đồ họa: thử file 1024 MB Fast.** File này viết nhanh ngang bản 4-bit thông dụng, điểm thấp hơn file trên một chút (72,1 tiếng Việt và 80,5 tiếng Anh).
- **Máy thiếu RAM hơn: lấy file 860 MB Fast.** File này cần tối đa khoảng 1037 MB RAM với đoạn văn ngắn, viết nhanh, nhưng kém đi thấy rõ (65,7 và 78,9). **Không nên dùng** các file 932 MB, 860 MB và 768 MB không có chữ "Fast": phép kiểm tra của chính chúng tôi đánh giá chúng mất quá nhiều.
- Các file không có chữ "Fast" viết **chậm hơn** bản 4-bit thông dụng từ 21 đến 46% trên CPU.
- Đây là model nhỏ, có thể nói sai mà vẫn rất tự tin.

Kết quả đầy đủ và cách làm: [Noospress trên GitHub](https://github.com/Noosforge-Laboratory/noospress/blob/main/README.vi.md).
