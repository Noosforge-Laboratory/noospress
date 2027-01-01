<a id="top"></a>

<div align="center">

<img src="docs/images/logo.svg" alt="Noospress" width="96">

<h1>Noospress</h1>

<p><b>Nén model AI cho máy cá nhân, và biết rõ đã mất gì</b></p>

<p>Công cụ mã nguồn mở, nén model xuống dung lượng bạn chọn để dùng với Ollama, LM Studio và llama.cpp,<br>rồi đo xem nó còn ổn định không. Có cả file nén sẵn cho máy ít RAM.</p>

<p>
<a href="https://huggingface.co/noosforge/Qwen3.5-9B-Noospress-GGUF"><b>Tải bản 9B</b></a> · <a href="https://huggingface.co/noosforge/Qwen3.5-4B-Noospress-GGUF"><b>4B</b></a> · <a href="https://huggingface.co/noosforge/Qwen3.5-2B-Noospress-GGUF"><b>Tải model</b></a> · <a href="#tu-nen"><b>Tự nén model</b></a> · <a href="#ket-qua"><b>Kết quả</b></a> · <a href="#cach-dung"><b>Cách dùng</b></a> · <a href="#gioi-han"><b>Giới hạn</b></a> · <a href="README.md"><b>English</b></a>
</p>

</div>

---

> **Tình trạng:** giai đoạn đầu. Lệnh chạy trên Linux, với file GGUF loại BF16 hoặc F16. Bài kiểm tra có đáp án mới chỉ có tiếng Anh và tiếng Việt.

> **Tác giả:** Nguyễn Huỳnh Đăng Nhựt ([@nhdnhut](https://github.com/nhdnhut)). Phần lớn dự án do các agent AI viết.

> **Vì sao có dự án này**
>
> Model vừa với RAM của một chiếc laptop cũ thường bị nén tới mức không còn hữu ích, mà trang tải về hiếm khi nói đã mất bao nhiêu, nhất là với ngôn ngữ khác tiếng Anh. Chúng tôi muốn làm ra những file nhỏ mà phần mất đi được đo và ghi ngay bên cạnh.

<a id="tu-nen"></a>

## Tự nén model của bạn

```bash
uv tool install git+https://github.com/Noosforge-Laboratory/noospress      # hoặc: pip install git+https://...

noospress press unsloth/Qwen3.5-4B-GGUF --size 2.1GB                        # tạo file nhỏ hơn, kèm phiếu ghi cách làm
noospress check unsloth/Qwen3.5-4B-GGUF Qwen3.5-4B-2100MB-Fast.gguf --quick # file đó còn ổn định không?
noospress speed first.gguf second.gguf                                      # file nào viết nhanh hơn trên CPU này?
```

`press` nhận tên một kho trên Hugging Face hoặc một file trên máy bạn. llama.cpp được tải tự động. Thêm `--dry-run` để xem trước máy có đủ RAM và ổ đĩa không.

| Tùy chọn | Tác dụng |
|---|---|
| `--for cpu` (mặc định) | chỉ dùng những kiểu nén mà CPU tính nhanh |
| `--for quality` | dùng mọi kiểu nén: giống bản gốc hơn, nhưng thường chậm hơn nhiều trên CPU |
| `--mode measured` | thử từng phần của model; tự bật khi GPU chứa vừa bản gốc |
| `--mode estimated` | nhanh hơn nhiều, cho máy không có GPU như vậy; file [lệch khỏi bản gốc nhiều hơn 18 đến 26%](results/modes/README.md) |
| `--text my.txt` | dùng văn bản của bạn, bằng ngôn ngữ bạn cần |

**`check` chấm được mọi bản nén, kể cả bản của người khác.** Lệnh này đếm câu trả lời hỏng (lặp vô tận, rỗng, sai ngôn ngữ, gọi công cụ không đọc được), đo độ lệch so với bản gốc và số điểm mất ở bốn bài, rồi kết luận **good** (dùng tốt), **careful** (cẩn thận) hoặc **do not use** (không nên dùng). [Ngưỡng được chốt](CONTRACT-3-check.md) trước khi đếm lỗi.

- Với [24 file của Qwen3.5-2B](results/check/REPORT.md), kết quả là 2 file dùng tốt, 8 file cần cẩn thận và 14 file không nên dùng, trong đó có ba file do chính chúng tôi đăng.
- Với ngôn ngữ khác tiếng Anh và tiếng Việt, lệnh chỉ đo được độ lệch, bằng `--lang none --text my.txt`. Riêng cách đo này đã quá dễ dãi ở 20 trong 48 trường hợp, nên chỉ xem là gợi ý.
- Ngoài bản gốc, chấm đầy đủ cần khoảng 20 GB ổ đĩa trống, và nên có GPU vì nếu không sẽ mất nhiều giờ. `--quick` cần khoảng 3 GB, tìm được file hỏng nhưng không chứng minh được file tốt.

**Không có GPU?** [Mở notebook mẫu trong Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/Noosforge-Laboratory/noospress/blob/main/examples/kaggle.ipynb) bằng tài khoản miễn phí của bạn, hoặc xem [file](examples/kaggle.ipynb) trước. Notebook nén và chấm model ngay trên trình duyệt; Kaggle yêu cầu tài khoản đã xác minh số điện thoại.

**Mất bao lâu:** với GPU miễn phí của Kaggle (hai T4), nén model 2B mất 33 phút, 4B mất 64 phút, 9B mất 120 phút. Thêm một dung lượng khác của cùng model mất 6 đến 12 phút. Không có GPU thì nén model 2B mất 35 phút và chấm nhanh mất 2 giờ 25 phút, đo trên CPU máy chủ 4 nhân có 31 GB RAM. Máy có RAM trống nhỏ hơn bản gốc sẽ lâu hơn nhiều.

Bạn được dùng, chia sẻ và bán file tạo ra trong phạm vi giấy phép của model gốc. File mang tên bạn nếu bạn thêm `--by`.

<a id="ket-qua"></a>

## Kết quả

Điểm trên phần dữ liệu kiểm tra. *Bốn bài* là trung bình của đọc hiểu, dịch, gọi công cụ và tìm thông tin trong tài liệu dài, thang 0 đến 100. *Độ lệch* là phân kỳ KL so với model gốc, càng thấp càng giống bản gốc.

### Qwen3.5-9B

| File | Dung lượng | RAM tối đa trên CPU | Tốc độ viết, token mỗi giây | Bốn bài, tiếng Việt | Bốn bài, tiếng Anh | Độ lệch, tiếng Việt | Độ lệch, tiếng Anh | Kiểm tra |
|---|---|---|---|---|---|---|---|---|
| Bản gốc (BF16) | 17921 MB | | | 87,5 | 88,8 | 0 | 0 | |
| 4-bit thông dụng (Unsloth Q4_K_M) | 5681 MB | 8605 MB | 3,5 | 86,4 | 88,8 | 0,013 | 0,011 | dùng tốt |
| **Noospress 4540 MB Fast** | 4540 MB | 5061 MB | 3,3 | **86,0** | **88,1** | **0,038** | **0,034** | dùng tốt |
| **Noospress 4316 MB Fast** | 4316 MB | 5028 MB | 3,4 | **86,3** | **88,1** | **0,063** | **0,055** | cẩn thận |
| Unsloth Q3_K_S | 4317 MB | 4733 MB | 3,4 | 84,9 | 86,7 | 0,104 | 0,087 | cẩn thận |
| **Noospress 3649 MB Fast** | 3649 MB | 4388 MB | 3,6 | **85,5** | **86,8** | **0,127** | **0,115** | cẩn thận |
| Unsloth UD-IQ2_M | 3649 MB | 3844 MB | 1,9 | 82,3 | 87,7 | 0,178 | 0,140 | cẩn thận |

- **Cả ba file đều đạt [luật đã đặt](CONTRACT-5-qwen9b.md) trước khi có kết quả.** Không bài nào kém rõ rệt so với file Unsloth cùng cỡ.
- **Nhẹ hơn bản 4-bit thông dụng 20% và cần ít RAM hơn 41%.** Điểm của file 4540 MB thay đổi −0,39 ở tiếng Việt (khoảng tin cậy 95% từ −2,16 đến +1,10) và −0,69 ở tiếng Anh (−2,11 đến +0,16). Tính trung bình thì giữ được lời hứa mất không quá 1 điểm, nhưng chưa loại trừ khả năng mất 2 điểm. File này viết bằng 95% tốc độ và đọc câu hỏi chậm hơn 26%.
- **Ở 4316 MB, file của chúng tôi hơn Q3_K_S của Unsloth về đọc hiểu ở cả hai ngôn ngữ,** lần lượt 2,3 và 2,5 điểm. Với model 4B, kết quả tiếng Anh lại ngược lại.
- **Ở 3649 MB, đọc hiểu tiếng Việt hơn file Unsloth 10 điểm,** và viết nhanh gần gấp đôi. Ở tiếng Anh, không bài nào khác nhau rõ rệt nhưng trung bình của chúng tôi thấp hơn 0,9 điểm, và file cần nhiều RAM hơn 14%.

Từng bài và khoảng tin cậy: [báo cáo](results/qwen9b/REPORT.md).

### Qwen3.5-4B, model đầu tiên nén bằng lệnh này

| File | Dung lượng | RAM tối đa trên CPU | Tốc độ viết, token mỗi giây | Bốn bài, tiếng Việt | Bốn bài, tiếng Anh | Độ lệch, tiếng Việt | Độ lệch, tiếng Anh | Kiểm tra |
|---|---|---|---|---|---|---|---|---|
| Bản gốc (BF16) | 8424 MB | | | 84,1 | 86,4 | 0 | 0 | |
| 4-bit thông dụng (Unsloth Q4_K_M) | 2741 MB | 4291 MB | 5,7 | 83,4 | 86,3 | 0,020 | 0,015 | dùng tốt |
| **Noospress 2190 MB Fast** | 2190 MB | 2743 MB | 5,6 | **84,2** | **86,4** | **0,046** | **0,039** | cẩn thận |
| Noospress 2106 MB Fast, *không đăng* | 2106 MB | 2653 MB | 5,7 | 82,5 | 86,1 | 0,059 | 0,051 | dùng tốt |
| Unsloth Q3_K_S | 2106 MB | 2436 MB | 5,7 | 84,0 | 87,5 | 0,121 | 0,089 | cẩn thận |
| **Noospress 1760 MB Fast** | 1760 MB | 2247 MB | 6,0 | **81,4** | **84,1** | **0,166** | **0,148** | cẩn thận |
| Unsloth UD-IQ2_M | 1760 MB | 1949 MB | 3,2 | 78,9 | 82,5 | 0,281 | 0,197 | không nên dùng |

- **Lần này lời hứa được giữ, trong phạm vi đo được.** File 2190 MB nhẹ hơn bản 4-bit thông dụng 20,1%, cần ít RAM hơn 36% và viết nhanh ngang. Điểm bốn bài thay đổi +0,85 ở tiếng Việt (khoảng tin cậy 95% từ −0,61 đến +2,62) và +0,07 ở tiếng Anh (−1,52 đến +1,39), nên chưa loại trừ được khả năng mất hơn 1 điểm một chút ở tiếng Anh. File này đọc câu hỏi chậm hơn 26%. Phép kiểm tra ghi "cẩn thận" vì 8 trong 325 bản dịch tiếng Việt bị chen vài chữ Hán (bản gốc có 3).
- **Ở 1760 MB, file của chúng tôi hơn rõ file Unsloth cùng cỡ** về đọc hiểu và dịch ở cả hai ngôn ngữ, và viết nhanh gần gấp đôi. Đổi lại, file cần nhiều RAM hơn 15%.
- **Một trong ba file không đạt [luật đã đặt](CONTRACT-4-qwen4b.md) nên chúng tôi không đăng.** File 2106 MB giống bản gốc hơn Q3_K_S của Unsloth, nhưng điểm đọc hiểu tiếng Anh kém hơn 2,2.
- **Q3_K_S của Unsloth là file tốt với model này.** Điểm ngang file 2190 MB của chúng tôi mà nhẹ hơn một chút. Vậy lệch ít hơn không phải lúc nào cũng trả lời đúng nhiều hơn.
- **Ngưỡng của `check` được thử trên một model chưa từng dùng để đặt ngưỡng.** Khi không có đáp án, kết luận trùng với số điểm mất thật ở 6 trong 12 trường hợp, nghiêm hơn ở 6 trường hợp và không lần nào dễ dãi hơn.

Tốc độ: 4 luồng của Xeon 2.00 GHz, trung bình 4 vòng. Từng bài và khoảng tin cậy: [báo cáo](results/qwen4b/REPORT.md).

### Qwen3.5-2B, các file đầu tiên

| File | Dung lượng | Bốn bài, tiếng Việt | Bốn bài, tiếng Anh | Độ lệch, tiếng Việt | Độ lệch, tiếng Anh |
|---|---|---|---|---|---|
| Bản gốc (BF16) | 3776 MB | 75,1 | 83,9 | 0 | 0 |
| 4-bit thông dụng (Unsloth Q4_K_M) | 1281 MB | 73,9 | 82,5 | 0,025 | 0,019 |
| **Noospress 1024 MB** | 1024 MB | **74,1** | **81,3** | **0,048** | **0,039** |
| **Noospress 1024 MB Fast** | 1024 MB | **72,1** | **80,5** | **0,049** | **0,041** |
| Unsloth Q3_K_S | 1031 MB | 62,9 | 75,3 | 0,185 | 0,131 |
| **Noospress 932 MB** | 932 MB | **64,2** | **73,9** | **0,085** | **0,074** |
| **Noospress 932 MB Fast** | 932 MB | **67,9** | **79,4** | **0,099** | **0,086** |
| Unsloth UD-IQ3_XXS | 932 MB | 56,5 | 70,9 | 0,208 | 0,140 |
| **Noospress 860 MB** | 860 MB | **65,2** | **73,7** | **0,135** | **0,129** |
| **Noospress 860 MB Fast** | 860 MB | **65,7** | **78,9** | **0,148** | **0,142** |
| Unsloth UD-IQ2_M | 860 MB | 44,0 | 54,3 | 0,381 | 0,249 |
| **Noospress 768 MB** | 768 MB | **57,6** | **65,5** | **0,223** | **0,204** |
| Unsloth UD-IQ2_XXS | 768 MB | 22,0 | 27,9 | 1,063 | 0,632 |

Những gì chúng tôi thấy, cả tốt lẫn xấu:

- **Với model này, ở mọi mức dung lượng, file của chúng tôi giống bản gốc hơn file Unsloth cùng cỡ**, ở cả hai ngôn ngữ, và không bài nào kém đi rõ rệt. Luật chấm được viết ra trước khi có kết quả, cho cả [các file đầu](CONTRACT.md) lẫn [các file nhanh](CONTRACT-2-fast.md).
- **Chúng tôi chưa giữ được lời hứa của mình.** Mục tiêu là nhẹ hơn bản 4-bit 20% và mất không quá 1 điểm. File 1024 MB nhẹ hơn 20,06%. Tiếng Việt thay đổi +0,15 điểm (khoảng tin cậy 95% từ −2,75 đến +3,16), nhưng tiếng Anh mất 1,18 điểm (−3,30 đến +1,06). File nhanh cùng cỡ mất 1,84 và 2,04 điểm.
- **Dưới 1 GB thì mất nhiều.** Điểm đọc hiểu tiếng Việt giảm từ 71,7 (4-bit) còn 65,1 hoặc 59,4 ở 932 MB (file nhanh hoặc file đầu) và 46,6 ở 768 MB, trong khi đoán bừa được 25. Chỉ dùng file nhỏ nhất khi không còn file nào khác vừa máy.
- **Phần hơn chủ yếu đến từ công thức nén, không phải từ ngôn ngữ của dữ liệu.** Chúng tôi từng nghĩ văn bản tiếng Việt là chìa khóa. Nhưng khi dùng ma trận của chính Unsloth trong công thức này, kết quả gần như tốt ngang. Văn bản trộn Anh và Việt giảm thêm 3 đến 8% độ lệch ở tiếng Việt.
- **Nhẹ vẫn có thể nhanh, với một cái giá nhỏ.** Trên CPU, các file đầu của chúng tôi viết chậm hơn bản 4-bit thông dụng từ 21 đến 46%. Các file nhanh viết ít nhất là ngang bản đó. Chúng lệch khỏi bản gốc nhiều hơn 4 đến 16% so với file đầu cùng cỡ. Ở 1024 MB, điểm cũng thấp hơn một chút, trong mức sai số. Ở 932 và 860 MB, điểm lại cao hơn, chủ yếu ở gọi công cụ tiếng Anh và đọc hiểu tiếng Việt.

| Trên CPU, 4 luồng (Xeon 2.20 GHz) | RAM tối đa | Tốc độ viết, token mỗi giây |
|---|---|---|
| 4-bit thông dụng (Unsloth Q4_K_M) | 1971 MB | 12,1 |
| Unsloth Q3_K_S | 1250 MB | 12,4 |
| Noospress 1024 MB | 1491 MB | 9,5 |
| **Noospress 1024 MB Fast** | 1492 MB | **12,3** |
| Noospress 932 MB | 1400 MB | 6,7 |
| **Noospress 932 MB Fast** | 1398 MB | **13,1** |
| Noospress 860 MB | 1040 MB | 6,6 |
| **Noospress 860 MB Fast** | 1037 MB | **12,7** |

Trung bình 4 vòng đo trong cùng một phiên. File 768 MB đo ở phiên trước đó: 945 MB RAM và 6,6 token mỗi giây, khi bản 4-bit thông dụng đạt 12,4.

Thử nhanh trên một laptop (Core i5-10210U, đang mở nhiều chương trình khác) cũng cho kết quả cùng chiều: ở 1024 MB, file nhanh đạt 12,2 còn file đầu đạt 9,9 token mỗi giây; ở 860 MB là 12,8 và 7,9. Chưa đo bản 4-bit thông dụng trên máy này.

Từng bài và mọi khoảng tin cậy: [22 file đầu](results/REPORT.md) và [các file nhanh](results/fast/REPORT.md). Từng câu trả lời một: `results/raw/`.

<a id="cach-dung"></a>

## Cách dùng

Đây là file GGUF bình thường, không phải cài thêm gì. Lấy file lớn nhất mà RAM trống của bạn chứa được:

| RAM trống | File |
|---|---|
| từ 6 GB | Qwen3.5-9B, 4540 MB Fast |
| khoảng 5 GB | Qwen3.5-9B, 3649 MB Fast |
| khoảng 3,5 GB | Qwen3.5-4B, 2190 MB Fast |
| khoảng 3 GB | Qwen3.5-4B, 1760 MB Fast |
| khoảng 2 GB | Qwen3.5-2B, 1024 MB, hoặc 1024 MB Fast nếu bản đầu viết quá chậm |
| khoảng 1,5 GB | Qwen3.5-2B, 860 MB Fast |

```bash
ollama run hf.co/noosforge/Qwen3.5-4B-Noospress-GGUF:Qwen3.5-4B-Noospress-2190MB-Fast.gguf
```

```bash
ollama run hf.co/noosforge/Qwen3.5-2B-Noospress-GGUF:Qwen3.5-2B-Noospress-1024MB.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-2B-Noospress-GGUF --hf-file Qwen3.5-2B-Noospress-1024MB.gguf
```

Muốn dùng file khác thì đổi dung lượng trong tên, ví dụ `Qwen3.5-2B-Noospress-860MB-Fast.gguf`.

Trong LM Studio, tìm `noosforge/Qwen3.5`. Các file này chỉ dùng cho văn bản, không có phần xem ảnh của model.

## Công thức nén

Mọi thứ làm bằng [llama.cpp](https://github.com/ggml-org/llama.cpp) b13846. Ý tưởng đóng góp nhiều nhất, chọn kiểu nén cho từng phần theo ảnh hưởng đo được, là của chính llama.cpp (`--target-scoring measured`).

1. Lập ma trận mức quan trọng từ văn bản Wikipedia, nửa tiếng Anh nửa tiếng Việt (250.000 token).
2. Với từng tensor trong 187 tensor trọng số, đo xem model lệch đi bao nhiêu khi chỉ riêng nó bị giảm chất lượng (`llama-imatrix --dkl-probe`).
3. Để `llama-quantize --target-size` dành dung lượng cho những phần quan trọng nhất.

Với các file nhanh, bước 3 không được dùng những kiểu nén mà CPU tính chậm. Chúng tôi [đo tốc độ từng kiểu](CONTRACT-2-fast.md) và loại kiểu chậm trước khi biết bất kỳ điểm nào. Kiểu chậm nhất, IQ3_S, viết chậm gấp 3 lần Q3_K dù nặng bằng nhau.

Bước cuối chạy được với ít RAM: có `--max-buffer-size 256` thì tối đa 1,3 GB khi đã có sẵn điểm đo. Hai bước đầu cần nhiều hơn, chúng tôi chạy trên GPU.

## Tự đo lại

```bash
git clone https://github.com/Noosforge-Laboratory/noospress && cd noospress
uv sync
uv run pytest                                                          # khoảng 2 phút
uv run python -m noospress.report --results results --data data       # lập lại báo cáo từ các câu trả lời
uv run python -m noospress.report_fast --results results --data data  # tương tự, cho các file nhanh
uv run python -m noospress.report_model qwen4b                         # tương tự, cho các file 4B, hoặc qwen9b
uv run python kaggle/launch.py push                                    # chạy lại tất cả, bằng tài khoản Kaggle của bạn
```

Lệnh trên tạo các file đầu; thêm `--recipe step2 --builds s1024-fast,s932-fast,s860-fast` để tạo các file nhanh. Chạy hết mất khoảng 11 giờ GPU miễn phí của Kaggle (T4), các file nhanh thêm 1,2 giờ. Notebook và bộ dữ liệu được tạo ở chế độ riêng tư.

<a id="gioi-han"></a>

## Giới hạn

- Mới thử ba model cùng họ: 2, 4 và 9 tỷ tham số. Kết quả này không nói gì về model lớn hơn hay họ khác.
- So với file Unsloth ngày 2/3/2026 của các model này, là bản mới nhất ở đó tính đến 31/12/2026. Chưa thử các cách mới hơn mà họ dùng cho model khác.
- Văn bản tiếng Việt dùng để đo độ lệch là bản dịch từ tiếng Anh. Chưa đo trên văn bản viết gốc bằng tiếng Việt.
- Bộ kiểm tra gọi công cụ (70 câu mỗi ngôn ngữ) và tài liệu dài (40 câu) còn nhỏ, nên điểm chưa chắc chắn.
- Tài liệu dài lấy từ Wikipedia, cùng nguồn với dữ liệu hiệu chỉnh, dù không trùng bài.
- 45 trong 105 câu gọi công cụ ở mỗi ngôn ngữ do AI viết. Dữ liệu hiệu chỉnh thì không, theo những gì chúng tôi biết.
- Tốc độ đo trên một loại CPU máy chủ, và chỉ thử nhanh trên một laptop. CPU loại khác, như trên điện thoại, có thể hợp với những kiểu nén khác.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [CONTRACT.md](CONTRACT.md) | Câu hỏi, luật chấm và các thay đổi, tất cả viết trước kết quả đầu tiên |
| [CONTRACT-3-check.md](CONTRACT-3-check.md) | Khi nào một bản nén là dùng tốt, cẩn thận hay không nên dùng |
| [results/check/REPORT.md](results/check/REPORT.md) | Áp luật đó lên 24 file |
| [results/modes/README.md](results/modes/README.md) | So sánh hai chế độ measured và estimated |
| [CONTRACT-4-qwen4b.md](CONTRACT-4-qwen4b.md) | Luật chấm các file 4B |
| [results/qwen4b/REPORT.md](results/qwen4b/REPORT.md) | Toàn bộ kết quả của các file 4B, có khoảng tin cậy |
| [CONTRACT-5-qwen9b.md](CONTRACT-5-qwen9b.md) | Luật chấm các file 9B |
| [results/qwen9b/REPORT.md](results/qwen9b/REPORT.md) | Toàn bộ kết quả của các file 9B, có khoảng tin cậy |
| [CONTRACT-2-fast.md](CONTRACT-2-fast.md) | Luật chấm các file nhanh và tốc độ của từng kiểu nén |
| [results/REPORT.md](results/REPORT.md) | Toàn bộ kết quả của các file đầu, có khoảng tin cậy |
| [results/fast/REPORT.md](results/fast/REPORT.md) | Toàn bộ kết quả của các file nhanh |
| [data/SOURCES.md](data/SOURCES.md) | Nguồn của từng văn bản và cách lọc |

## Đóng góp

Đọc [hướng dẫn đóng góp](https://github.com/Noosforge-Laboratory/.github/blob/main/CONTRIBUTING.vi.md). Cần nhất là văn bản và câu hỏi cho các ngôn ngữ khác: [cách thêm ngôn ngữ của bạn](docs/ADD-A-LANGUAGE.md#tiếng-việt).

## Bảo mật

Xin đừng mở issue công khai cho lỗi bảo mật. Đọc [chính sách bảo mật](https://github.com/Noosforge-Laboratory/.github/blob/main/SECURITY.md).

## Giấy phép

Mã nguồn: [Apache-2.0](LICENSE). Các văn bản giữ giấy phép của nguồn, xem [data/LICENSE.md](data/LICENSE.md). Model gốc là [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) và [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B), Apache-2.0.
