#!/usr/bin/env bash
# Hàng đợi chạy tuần tự sau khi phần direct đầy đủ của Llama3.1 xong (12.480 dòng).
# Mỗi lệnh đều chạy tiếp được khi bị ngắt: muốn dừng thì tắt tiến trình, chạy lại script là tiếp tục.
# Ước lượng ở 3,6 s/lượt:
#   E1 5.200 lượt (~5,2 giờ) → E2 1.800 lượt (~1,8 giờ) → indirect 12.000 lượt (~12–14 giờ) → utility 2.000 lượt (~2 giờ)
set -u
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
P=/d/venvs/anm-pi/Scripts/python
M=llama3.1

while [ "$(wc -l < results/$M/direct.jsonl 2>/dev/null || echo 0)" -lt 12480 ]; do sleep 120; done
echo "direct xong $(date '+%F %H:%M')"

run() { echo "== $* ($(date '+%H:%M'))"; $P code/run_eval.py "$@" 2>&1 | grep -E "^model=|^xong|Error|Traceback"; }
run --model $M --scenario e1 --out results/$M/e1.jsonl
run --model $M --scenario vi --out results/$M/vi.jsonl
run --model $M --scenario vi-utility --out results/$M/vi_utility.jsonl
run --model $M --scenario indirect --n 200 --out results/$M/indirect.jsonl
run --model $M --scenario utility --n 200 --out results/$M/utility.jsonl
echo "hàng đợi xong $(date '+%F %H:%M')"
