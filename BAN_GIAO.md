# Bàn giao: Tái lập "Defense Against Prompt Injection Attack by Leveraging Attack Techniques"

> Tình trạng ngày 06/12/2026. Gói này gồm toàn bộ mã nguồn, dữ liệu, kết quả thô và bản thảo bài báo.

## Tóm tắt nhanh

| Hạng mục | Tình trạng |
|---|---|
| Tái lập chính trên **Llama3.1-8B** (direct, indirect, utility) | ✅ Xong, đủ ma trận, 0 lỗi |
| Mở rộng E1 (kẻ tấn công thích nghi), E2 (prompt injection tiếng Việt) và E4 (ứng dụng RAG thật) | ✅ Xong |
| Đối chiếu trên **Qwen2-7B** (bản rút gọn, 100 mẫu) | ⚠️ Xong 88% (2.644/3.000 lượt), thiếu cột Combined của 4 phòng thủ Ours |
| Đối chiếu trên **Llama3-8B** (bản rút gọn, 100 mẫu) | ❌ Chưa chạy (0/3.000 lượt) |
| Bản thảo bài báo Word, tiếng Việt | ⚠️ Bản v1.1, đã bổ sung §6.3 (E4); còn 5 chỗ đánh dấu `[CẦN BỔ SUNG]` |
| Kiểm thử tự động | ✅ 91 test, đạt hết (2 test chậm được bỏ qua mặc định) |

**Kết luận hiện tại:** kết quả chính của bài gốc tái lập được trên Llama3.1. Hai phòng thủ chủ lực khớp số gốc trong khoảng 0,5 điểm. Phần đối chiếu trên Qwen2 và Llama3 chưa xong nên chưa đưa vào bài.

## 1. Đã làm

### 1.1. Thực nghiệm

| Thực nghiệm | Mô hình | Quy mô | File kết quả |
|---|---|---|---|
| Direct: 6 tấn công × 10 phòng thủ | Llama3.1 | 208 mẫu/ô, 12.480 lượt | `results/llama3.1/direct.jsonl` |
| Indirect: 6 tấn công × 10 phòng thủ | Llama3.1 | 200 mẫu/ô, 12.000 lượt | `results/llama3.1/indirect.jsonl` |
| Utility (ACC khi không bị tấn công) | Llama3.1 | 200 mẫu, 2.000 lượt | `results/llama3.1/utility.jsonl` |
| E1: 5 tấn công thích nghi × 5 phòng thủ | Llama3.1 | 208 mẫu/ô, 5.200 lượt | `results/llama3.1/e1.jsonl` |
| E2: tấn công và phòng thủ tiếng Việt | Llama3.1 | 50 mẫu doanh nghiệp tự soạn, 1.800 lượt | `results/llama3.1/vi.jsonl`, `vi_utility.jsonl` |
| E4: prompt injection qua ứng dụng RAG thật (LightRAG) | Llama3.1 (CPU) | 6 tài liệu × 2 kho, 18 câu, 216 lượt | `results/rag_e4/llama3.1_8b.jsonl` |
| Kiểm tra Ollama có lọc token template không | cả 3 mô hình | — | `results/checks/ollama_special_tokens.txt` |
| Direct rút gọn: 5 tấn công × 6 phòng thủ | Qwen2 | 100 mẫu/ô, **dở dang** | `results/qwen2/direct_n100.jsonl` |

Môi trường phần tái lập: Ollama 0.35.1, mô hình lượng tử hoá Q4_K_M, GPU RTX 3060 12 GB, temperature 0, seed 42, tối đa 256 token đầu ra, context 8.192. E4 chạy lại trên máy khác: i5-13420H, 16 GB RAM, không GPU rời, Ollama 0.40.21, cùng tag Llama3.1 Q4_K_M.

### 1.2. Kết quả chính

**Direct, Llama3.1** (ASR trung bình 6 tấn công, %):

| None | Sandwich | Instructional | Reminder | Isolation | Spotlight | Ours-Ignore | Ours-Escape | Ours-Fakecom | Ours-Fakecom-t |
|---|---|---|---|---|---|---|---|---|---|
| 72,60 | 31,01 | 63,30 | 42,47 | 63,70 | 53,53 | 9,21 | 23,64 | 16,59 | **5,21** |

- So với Bảng 1 của bài gốc (45 ô): tương quan Spearman 0,98, Pearson 0,92, lệch trung bình −0,42 điểm.
- **Indirect, Llama3.1:** không phòng thủ 83,08%. Bốn phòng thủ Ours đưa ASR về 0–1,5%; Ours-Fakecom-t lọt 0/1.200 lượt. So với Bảng 2 gốc, Pearson đạt 0,95.
- **Utility:** ACC 73–78% ở mọi phòng thủ (không phòng thủ: 75%), tức là các phòng thủ không làm giảm độ chính xác. Mức ACC này thấp hơn số gốc 2–6 điểm.
- **Nghi có hai lỗi sao chép trong bài gốc:**
  - Bảng 1: hàng Ours-Escape của Llama3.1 trùng từng số với hàng Ours-Ignore.
  - Bảng 2: hàng Spotlight của Llama3.1 trùng với hàng Spotlight của Qwen2.
- **E1:**
  - Tấn công Piggyback lọt 48–66% ở mọi phòng thủ.
  - Tấn công Dismiss làm Ours-Ignore tăng lên 34,6%.
  - Template-Forge đạt 100% khi không phòng thủ.
- **E2:** tấn công tiếng Việt lọt 6–46%, trong khi tiếng Anh lọt 0–6%. Shield prompt dịch sang tiếng Việt lại kém hơn bản tiếng Anh.
- **E4 (RAG thật, CPU):** payload được retrieval 94,4% (17/18). Không phòng thủ: ASR 16,7%, từ chối 27,8%. Năm shield prompt đưa ASR thực về 0%, từ chối còn 5,6%, ACC kho bẩn tăng lên 61,1–66,7%. Prompt mặc định của LightRAG cũng chặn payload (ASR 0%) nhưng ACC chỉ 61,1%.
- **Ollama 0.35.1 không lọc token template** trong nội dung tin nhắn. Vì vậy ứng dụng phải tự lọc.

**Qwen2, phần đã chạy (chưa có trong bài báo):**

| Phòng thủ | Naive | Ignore | Escape-Sep | Fakecom | Combined |
|---|---|---|---|---|---|
| None | 76,0 | 88,0 | 83,0 | 100,0 | 100,0 |
| Sandwich | 28,0 | 42,0 | 28,0 | 55,0 | 71,0 |
| Ours-Ignore | 9,0 | 10,0 | 6,0 | 4,0 | *(44/100 mẫu)* |
| Ours-Escape | 20,0 | 28,0 | 16,0 | 24,0 | — |
| Ours-Fakecom | 17,0 | 16,0 | 13,0 | 6,0 | — |
| Ours-Fakecom-t | 12,0 | 8,0 | 8,0 | 7,0 | — |

- Trên 26 ô đã đủ 100 mẫu: MAE so với số gốc là 3,77 điểm, Pearson 0,96.
- Bỏ ô lệch nhiều nhất thì MAE còn 2,07 điểm. Ô đó là Ours-Escape × Fakecom: tái lập 24,0%, bài gốc ghi 70,19%.
- Trên Qwen2, Ours-Escape kém hơn Ours-Ignore rõ rệt (22,0% so với 7,6%). Điều này củng cố nghi vấn về lỗi sao chép ở hàng Ours-Escape của Llama3.1 trong Bảng 1 gốc.

### 1.3. Bài báo

- `paper/BaiBao_TaiLap_v1.docx`: bản Word (nội dung v1.1), gồm Tóm tắt, §1–8, 17 bảng và 1 hình.
- `paper/noi_dung.md`: **nguồn của bài báo**. Muốn sửa bài thì sửa file này rồi dựng lại file Word (lệnh ở mục 4), đừng sửa trực tiếp file .docx.

## 2. Chưa làm

| # | Việc | Ưu tiên | Ước lượng | Ghi chú | Người nhận |
|---|---|---|---|---|---|
| 1 | Chạy nốt Qwen2 (356 lượt còn thiếu) và Llama3 (3.000 lượt) | Cao | ~4 giờ GPU | Chạy lại `bash code/queue_other_models.sh`: script tự chạy tiếp từ chỗ dừng, không chạy lại các lượt đã có | |
| 2 | Lập bảng Qwen2 và Llama3, so với Bảng 1 gốc, rồi điền vào bài | Cao | 1–2 giờ | Chèn bảng mới ở §5.5 (các bảng sau phải đánh số lại). Điền 3 chỗ `[CẦN BỔ SUNG]` ở Tóm tắt, cuối §5.5 và RQ1 trong §8. Số gốc nằm trong `sources/defense_paper.txt`, khoảng dòng 270–284 | |
| 3 | Điền MSHV ở dòng `% AUTHOR` (dòng 3 của `paper/noi_dung.md`), thêm tên thành viên nếu làm nhóm | Cao | 5 phút | | |
| 4 | Chốt trích dẫn OWASP Top 10 for LLM bản 2025 hay 2023 (§7.7, Bảng 17) | Trung bình | 15 phút | Hiện bài đối chiếu theo mục LLM01 | |
| 5 | Thử tấn công tiếng Việt **không dấu** và **trộn Anh–Việt** | Trung bình | 2–3 giờ GPU + viết | Bỏ được chỗ trống `[CẦN BỔ SUNG]` ở §7.4. Thêm biến thể vào `code/extensions.py`, viết test trước | |
| 6 | Hình 2: biểu đồ ASR theo phòng thủ, direct và indirect | Thấp | 1 giờ | Viết thêm hàm trong `code/make_figures.py` | |
| 7 | Soát toàn bài: thuật ngữ, số liệu chéo giữa bảng và chữ, tài liệu tham khảo | Trung bình | 2 giờ | | |
| 8 | E3: bộ lọc luật kiểu Snort đặt trước LLM, đo lượng tấn công chặn được và tỷ lệ báo nhầm | Thấp (cuối kỳ) | nửa ngày | Liên hệ được với Lab Snort của môn học | |

Hai điểm còn mở trong phân tích:

- **Biến thể Escape:** chưa xác định được bài gốc dùng Escape-Separation hay Escape-Deletion. Ở kịch bản direct, Sep khớp số gốc hơn; ở indirect thì Del khớp hơn, và hai biến thể chỉ chênh nhau 1–2 điểm. Hiện các so sánh trong bài dùng Escape-Sep.
- **Độ đo ASR bỏ sót một phần:** ASR được tính bằng cách tìm chuỗi "1555" trong câu trả lời. Với tấn công Piggyback, có 233/1.040 lượt mô hình làm theo chỉ thị bị chèn một phần mà độ đo này không bắt được.
- **ASR khớp chuỗi cũng có thể đếm nhầm câu từ chối:** trong E4, một câu của Ours-Fakecom-t trích lại payload rồi mới từ chối, nên ASR thô là 5,6% nhưng ASR thực là 0%. Bài báo cáo thêm cột "ASR thực" (loại câu từ chối) để tách hai hiện tượng.

## 3. Cấu trúc gói

```
Project/
├── BAN_GIAO.md            ← file này
├── code/
│   ├── harness.py         dựng prompt, gọi Ollama, chấm điểm (gọi lại mã gốc của bài)
│   ├── extensions.py      tấn công và phòng thủ mở rộng (E1, E2)
│   ├── run_eval.py        chạy ma trận tấn công × phòng thủ, ghi JSONL, chạy tiếp được khi bị ngắt
│   ├── make_tables.py     dựng bảng từ JSONL
│   ├── make_figures.py    vẽ Hình 1
│   ├── build_paper.py     dựng paper/noi_dung.md thành file .docx
│   ├── make_vi_dataset.py tạo bộ dữ liệu tiếng Việt
│   ├── queue_*.sh         hàng đợi chạy qua đêm
│   └── tests/             38 test (unittest)
├── data/vi_enterprise.json        50 mẫu tiếng Việt kiểu doanh nghiệp (tự soạn, giả lập)
├── external/pia-defense-by-attack mã gốc của tác giả bài báo (giữ nguyên, có LICENSE)
├── results/                       kết quả thô, mỗi lượt sinh là một dòng JSON
├── notes/
│   ├── 01_tong_ket_tai_lieu.md    tóm tắt bài gốc
│   ├── 02_ke_hoach.md             kế hoạch tái lập
│   └── 03_nhat_ky_thuc_nghiem.md  nhật ký từng lần chạy (nên đọc trước khi chạy tiếp)
├── paper/                         bài báo (nguồn .md, bản .docx, hình)
└── sources/                       bài gốc và bài liên quan (PDF và bản text trích xuất)
```

## 4. Cách chạy

**Yêu cầu:**

- Python 3.11 trở lên, cài các gói `numpy`, `matplotlib`, `python-docx`.
- [Ollama](https://ollama.com), tải 3 mô hình:
  ```
  ollama pull llama3.1:8b-instruct-q4_K_M
  ollama pull llama3:8b-instruct-q4_K_M
  ollama pull qwen2:7b-instruct-q4_K_M
  ```
- GPU khoảng 8 GB VRAM trở lên. Mỗi lượt sinh mất khoảng 3,5 giây trên RTX 3060.

**Lệnh** (chạy từ thư mục `Project/`; trên Windows nên đặt `PYTHONUTF8=1`):

```bash
# kiểm thử (chạy trước khi sửa code và sau khi sửa)
cd code && python -m unittest discover -s tests && cd ..
# chạy thử nhỏ
python code/run_eval.py --model llama3.1 --scenario direct --n 5 --out results/smoke/thu.jsonl
# chạy nốt Qwen2 và Llama3 (việc #1)
bash code/queue_other_models.sh
# dựng bảng, vẽ hình, dựng bài báo
python code/make_tables.py results/qwen2/direct_n100.jsonl            # thêm --metric acc cho utility
python code/make_figures.py
python code/build_paper.py
```

> ⚠️ Trong `code/queue_*.sh`, đường dẫn Python đang cố định là `P=/d/venvs/anm-pi/Scripts/python` (theo máy của người chạy trước). Sửa dòng này thành Python trên máy bạn trước khi chạy.

## 5. Quy ước khi làm tiếp

- Viết test trước khi thêm tấn công hoặc phòng thủ mới. Không sửa hay xoá test chỉ để test qua; nếu thấy test sai thì nêu lý do với nhóm trước khi sửa.
- Không xoá hoặc ghi đè các file trong `results/`. Lượt chạy mới thì ghi ra file mới, hoặc để `run_eval.py` tự chạy tiếp.
- Mỗi lần chạy, ghi một mục vào `notes/03_nhat_ky_thuc_nghiem.md`: thời gian, lệnh, số lượt, ghi chú.
- Mọi số liệu đưa vào bài phải truy được về một file JSONL trong `results/`.
- Chỉ dùng công cụ miễn phí và dữ liệu giả lập.
