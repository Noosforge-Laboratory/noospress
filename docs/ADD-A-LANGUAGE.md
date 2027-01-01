# Add your language

*Tiếng Việt: [phần dưới](#tiếng-việt).*

## Use it for yourself, today

You need one UTF-8 text file in your language, or in all the languages you use.

```bash
noospress press unsloth/Qwen3.5-4B-GGUF --size 2.1GB --text my-press-text.txt
noospress check unsloth/Qwen3.5-4B-GGUF Qwen3.5-4B-2100MB-Fast.gguf --lang none --text my-test-text.txt
```

- **Use two different texts.** A file looks better than it is when it is tested on the text it was made with.
- **For pressing:** about 250,000 tokens, which is roughly 1 MB of English. Less works too, but we did not measure how much is lost.
- **For checking:** at least 5,000 tokens. From about 41,000 on, more text does not change the check.
- `check` can then only measure the distance to the original. It cannot see wrong answers in your language.

## Add it for everyone

Open an [issue](https://github.com/Noosforge-Laboratory/noospress/issues) before you start, so that two people do not do the same work. You can send one part alone; the first two help the most.

| Part | What we need | Where to look |
|---|---|---|
| Text for pressing | 250,000 tokens that people wrote, no lists, no machine translation | Wikipedia in your language |
| Reading questions | a passage, a question, four choices, the right one | [Belebele](https://huggingface.co/datasets/facebook/belebele) has it in more than 100 languages |
| Translation | passages in your language and in English | the passages of Belebele |
| Function calling | short requests, and the function call that is right | [MASSIVE](https://github.com/alexa/massive), about 50 languages |
| Long documents | a question and its answer, somewhere in a long text | [XQuAD](https://huggingface.co/datasets/google/xquad), 12 languages |
| Three prompts | the instructions for reading, translation and long documents, written by somebody who speaks the language well | `TEXT` in [evaluate.py](../noospress/evaluate.py) |

Rules for every text:

- **The license must allow sharing**, and you name the source, its version and its license, as in [data/SOURCES.md](../data/SOURCES.md).
- **No text for pressing was written by an AI.** In the questions it is allowed when you say which ones.
- **The text for pressing and the test texts share no passages.**
- **Nothing private:** no names, messages or documents of people who did not publish them.

The questions are JSON lines in `data/eval/`. Copy the fields of the lines that are there; `id`, `lang` and `split` (`dev` or `test`) are always needed. The code knows only `en` and `vi` at the moment, so the first new language needs changes in `evaluate.py` and `data.py`. We help with that.

A language counts as supported when an original model and two smaller files were measured in it, and the results are in the repository, whatever they say.

---

## Tiếng Việt

**Dùng ngay cho riêng bạn:** chuẩn bị hai file văn bản UTF-8 khác nhau bằng ngôn ngữ bạn cần, một để nén và một để chấm, rồi chạy hai lệnh ở đầu trang.

- Để nén: khoảng 250.000 token. Ít hơn vẫn chạy, nhưng chúng tôi chưa đo mất bao nhiêu.
- Để chấm: ít nhất 5.000 token. Quá khoảng 41.000 token thì kết quả không đổi nữa.
- Cách này chỉ đo được độ lệch so với bản gốc, không biết câu trả lời đúng hay sai.

**Góp cho mọi người:** mở một [issue](https://github.com/Noosforge-Laboratory/noospress/issues) trước khi làm. Bạn có thể góp riêng từng phần trong bảng ở trên; văn bản để nén và câu hỏi đọc hiểu giúp được nhiều nhất.

- Văn bản phải có giấy phép cho chia sẻ, kèm nguồn, phiên bản và giấy phép.
- Văn bản để nén không được do AI viết. Câu hỏi do AI viết thì phải ghi rõ câu nào.
- Văn bản để nén và văn bản để chấm không được trùng đoạn nào.
- Không dùng thông tin riêng tư của người khác.
