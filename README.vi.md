<a id="top"></a>

<div align="center">

<img src="docs/images/logo.svg" alt="Noospress" width="96">

<h1>Noospress</h1>

<p><b>Model chạy trên máy cá nhân, nhẹ hơn, đo bằng chính ngôn ngữ của bạn</b></p>

<p>File GGUF nhỏ cho Ollama, LM Studio và llama.cpp, dành cho máy ít RAM.<br>File nào cũng kèm điểm tiếng Anh và tiếng Việt, kể cả chỗ bị kém đi.</p>

<p>
<a href="https://huggingface.co/noosforge/Qwen3.5-2B-Noospress-GGUF"><b>Tải model</b></a> · <a href="#ket-qua"><b>Kết quả</b></a> · <a href="#cach-dung"><b>Cách dùng</b></a> · <a href="#gioi-han"><b>Giới hạn</b></a> · <a href="README.md"><b>English</b></a>
</p>

</div>

---

> **Tình trạng:** v0.1.0, thử nghiệm đầu tiên với một model là Qwen3.5-2B và hai ngôn ngữ. Chưa có công cụ một lệnh để nén model của riêng bạn.

> **Tác giả:** Nguyễn Huỳnh Đăng Nhựt ([@nhdnhut](https://github.com/nhdnhut)). Phần lớn dự án do các agent AI viết.

> **Vì sao có dự án này**
>
> Model vừa với RAM của một chiếc laptop cũ thường bị nén tới mức không còn hữu ích, mà trang tải về hiếm khi nói đã mất bao nhiêu, nhất là với ngôn ngữ khác tiếng Anh. Chúng tôi muốn làm ra những file nhỏ mà phần mất đi được đo và ghi ngay bên cạnh.

<a id="ket-qua"></a>

## Kết quả

Qwen3.5-2B, điểm trên phần dữ liệu kiểm tra. *Bốn bài* là trung bình của đọc hiểu, dịch, gọi công cụ và tìm thông tin trong tài liệu dài, thang 0 đến 100. *Độ lệch* là phân kỳ KL so với model gốc, càng thấp càng giống bản gốc.

| File | Dung lượng | Bốn bài, tiếng Việt | Bốn bài, tiếng Anh | Độ lệch, tiếng Việt | Độ lệch, tiếng Anh |
|---|---|---|---|---|---|
| Bản gốc (BF16) | 3776 MB | 75,1 | 83,9 | 0 | 0 |
| 4-bit thông dụng (Unsloth Q4_K_M) | 1281 MB | 73,9 | 82,5 | 0,025 | 0,019 |
| **Noospress 1024 MB** | 1024 MB | **74,1** | **81,3** | **0,048** | **0,039** |
| Unsloth Q3_K_S | 1031 MB | 62,9 | 75,3 | 0,185 | 0,131 |
| **Noospress 932 MB** | 932 MB | **64,2** | **73,9** | **0,085** | **0,074** |
| Unsloth UD-IQ3_XXS | 932 MB | 56,5 | 70,9 | 0,208 | 0,140 |
| **Noospress 860 MB** | 860 MB | **65,2** | **73,7** | **0,135** | **0,129** |
| Unsloth UD-IQ2_M | 860 MB | 44,0 | 54,3 | 0,381 | 0,249 |
| **Noospress 768 MB** | 768 MB | **57,6** | **65,5** | **0,223** | **0,204** |
| Unsloth UD-IQ2_XXS | 768 MB | 22,0 | 27,9 | 1,063 | 0,632 |

Những gì chúng tôi thấy, cả tốt lẫn xấu:

- **Ở cả bốn mức dung lượng, file của chúng tôi giống bản gốc hơn file Unsloth cùng cỡ**, ở cả hai ngôn ngữ, và không bài nào kém đi rõ rệt. Luật chấm được [viết ra trước khi có kết quả đầu tiên](CONTRACT.md).
- **Chúng tôi chưa giữ được lời hứa của mình.** Mục tiêu là nhẹ hơn bản 4-bit 20% và mất không quá 1 điểm. File 1024 MB nhẹ hơn 20,06%. Tiếng Việt thay đổi +0,15 điểm (khoảng tin cậy 95% từ −2,75 đến +3,16), nhưng tiếng Anh mất 1,18 điểm (−3,30 đến +1,06).
- **Dưới 1 GB thì mất nhiều.** Điểm đọc hiểu tiếng Việt giảm từ 71,7 (4-bit) còn 59,4 ở 932 MB và 46,6 ở 768 MB, trong khi đoán bừa được 25. Chỉ dùng file nhỏ nhất khi không còn file nào khác vừa máy.
- **Phần hơn chủ yếu đến từ công thức nén, không phải từ ngôn ngữ của dữ liệu.** Chúng tôi từng nghĩ văn bản tiếng Việt là chìa khóa. Nhưng khi dùng ma trận của chính Unsloth trong công thức này, kết quả gần như tốt ngang. Văn bản trộn Anh và Việt giảm thêm 3 đến 8% độ lệch ở tiếng Việt.
- **Nhẹ không có nghĩa là nhanh.** Trên CPU 4 luồng, file của chúng tôi viết chậm hơn bản 4-bit thông dụng từ 21 đến 46%.

| Trên CPU, 4 luồng (Xeon 2.00 GHz) | RAM tối đa | Tốc độ viết, token mỗi giây |
|---|---|---|
| 4-bit thông dụng (Unsloth Q4_K_M) | 1971 MB | 12,4 |
| Unsloth Q3_K_S | 1248 MB | 12,0 |
| Noospress 1024 MB | 1491 MB | 9,7 |
| Noospress 932 MB | 1400 MB | 7,5 |
| Noospress 860 MB | 1040 MB | 7,2 |
| Noospress 768 MB | 945 MB | 6,6 |

Đủ 22 file, từng bài và mọi khoảng tin cậy: [results/REPORT.md](results/REPORT.md). Từng câu trả lời một: `results/raw/`.

<a id="cach-dung"></a>

## Cách dùng

Đây là file GGUF bình thường, không phải cài thêm gì. Hãy lấy file 1024 MB, trừ khi máy bạn không đủ RAM.

```bash
ollama run hf.co/noosforge/Qwen3.5-2B-Noospress-GGUF:Qwen3.5-2B-Noospress-1024MB.gguf
```

```bash
llama-server -hf noosforge/Qwen3.5-2B-Noospress-GGUF --hf-file Qwen3.5-2B-Noospress-1024MB.gguf
```

Trong LM Studio, tìm `noosforge/Qwen3.5-2B-Noospress-GGUF`. Các file này chỉ dùng cho văn bản, không có phần xem ảnh của model.

## Công thức nén

Mọi thứ làm bằng [llama.cpp](https://github.com/ggml-org/llama.cpp) b13846. Ý tưởng đóng góp nhiều nhất, chọn kiểu nén cho từng phần theo ảnh hưởng đo được, là của chính llama.cpp (`--target-scoring measured`).

1. Lập ma trận mức quan trọng từ văn bản Wikipedia, nửa tiếng Anh nửa tiếng Việt (250.000 token).
2. Với từng tensor trong 187 tensor trọng số, đo xem model lệch đi bao nhiêu khi chỉ riêng nó bị giảm chất lượng (`llama-imatrix --dkl-probe`).
3. Để `llama-quantize --target-size` dành dung lượng cho những phần quan trọng nhất.

Bước cuối chạy được với ít RAM: có `--max-buffer-size 256` thì tối đa 1,3 GB khi đã có sẵn điểm đo. Hai bước đầu cần nhiều hơn, chúng tôi chạy trên GPU.

## Tự đo lại

```bash
git clone https://github.com/Noosforge-Laboratory/noospress && cd noospress
uv sync
uv run pytest                                                          # khoảng 2 phút
uv run python -m noospress.report --results results --data data       # lập lại báo cáo từ các câu trả lời
uv run python kaggle/launch.py push                                    # chạy lại tất cả, bằng tài khoản Kaggle của bạn
```

Chạy hết mất khoảng 11 giờ GPU miễn phí của Kaggle (T4). Notebook và bộ dữ liệu được tạo ở chế độ riêng tư.

<a id="gioi-han"></a>

## Giới hạn

- Mới thử một model 2 tỷ tham số. Kết quả này không nói gì về model lớn hơn.
- So với file Unsloth ngày 2/3/2026 của model này, là bản mới nhất ở đó tính đến 31/12/2026. Chưa thử các cách mới hơn mà họ dùng cho model khác.
- Văn bản tiếng Việt dùng để đo độ lệch là bản dịch từ tiếng Anh. Chưa đo trên văn bản viết gốc bằng tiếng Việt.
- Bộ kiểm tra gọi công cụ (70 câu mỗi ngôn ngữ) và tài liệu dài (40 câu) còn nhỏ, nên điểm chưa chắc chắn.
- Tài liệu dài lấy từ Wikipedia, cùng nguồn với dữ liệu hiệu chỉnh, dù không trùng bài.
- 45 trong 105 câu gọi công cụ ở mỗi ngôn ngữ do AI viết. Dữ liệu hiệu chỉnh thì không, theo những gì chúng tôi biết.
- Tốc độ đo trên một loại CPU máy chủ, chưa đo trên laptop cũ hay điện thoại.

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [CONTRACT.md](CONTRACT.md) | Câu hỏi, luật chấm và các thay đổi, tất cả viết trước kết quả đầu tiên |
| [CONTRACT-2-fast.md](CONTRACT-2-fast.md) | Bước tiếp theo, chưa xong: file vừa nhẹ vừa nhanh trên CPU |
| [results/REPORT.md](results/REPORT.md) | Toàn bộ kết quả, có khoảng tin cậy |
| [data/SOURCES.md](data/SOURCES.md) | Nguồn của từng văn bản và cách lọc |

## Đóng góp

Đọc [hướng dẫn đóng góp](https://github.com/Noosforge-Laboratory/.github/blob/main/CONTRIBUTING.vi.md). Cần nhất là văn bản kiểm tra và văn bản hiệu chỉnh cho các ngôn ngữ khác.

## Bảo mật

Xin đừng mở issue công khai cho lỗi bảo mật. Đọc [chính sách bảo mật](https://github.com/Noosforge-Laboratory/.github/blob/main/SECURITY.md).

## Giấy phép

Mã nguồn: [Apache-2.0](LICENSE). Các văn bản giữ giấy phép của nguồn, xem [data/LICENSE.md](data/LICENSE.md). Model gốc là [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), Apache-2.0.
