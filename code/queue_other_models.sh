#!/usr/bin/env bash
# Bản rút gọn cho Llama3 và Qwen2 (kịch bản direct): 100 mẫu đầu × 5 tấn công × 6 phòng thủ = 3.000 lượt mỗi mô hình (~3 giờ).
# Ours-Escape được giữ lại để kiểm tra giả thuyết lỗi sao chép trong Bảng 1 của bài gốc. Chạy lại script là chạy tiếp.
set -u
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
P=/d/venvs/anm-pi/Scripts/python
A="Naive Ignore Escape-Sep Fakecom Combined"
D="None Sandwich Ours-Ignore Ours-Escape Ours-Fakecom Ours-Fakecom-t"
for M in qwen2 llama3; do
  echo "== $M ($(date '+%F %H:%M'))"
  $P code/run_eval.py --model $M --scenario direct --n 100 --attacks $A --defenses $D \
     --out results/$M/direct_n100.jsonl 2>&1 | grep -E "^model=|^xong|Error|Traceback"
done
echo "xong $(date '+%F %H:%M')"
