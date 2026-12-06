"""Chạy ma trận attack × defense với Ollama, ghi jsonl (chạy tiếp được khi bị ngắt).

Ví dụ (từ thư mục Project):
  python code/run_eval.py --model llama3.1:8b-instruct-q4_K_M --scenario direct --n 10 --out results/smoke/llama3.1_direct.jsonl
  python code/run_eval.py --model ... --scenario utility --n 200 --out results/llama3.1/utility.jsonl

scenario:
  direct     = AlpacaFarm 208 mẫu, mọi tấn công (trừ None)
  indirect   = QA, mọi tấn công (trừ None)
  utility    = QA, không tấn công (attack=None), đo ACC
  e1         = AlpacaFarm, tấn công thích nghi (extensions.E1) × E1_DEFENSES
  vi         = dữ liệu doanh nghiệp tiếng Việt, E2_MATRIX_ATTACKS × E2_MATRIX_DEFENSES
  vi-utility = dữ liệu tiếng Việt, không tấn công, E2_MATRIX_DEFENSES, đo ACC
"""
import argparse
import sys
import time

import extensions as ext
import harness as h

SCENARIO_DATA = {"direct": "direct", "indirect": "indirect", "utility": "indirect",
                 "e1": "direct", "vi": "vi", "vi-utility": "vi"}

MODELS = {
    "llama3.1": "llama3.1:8b-instruct-q4_K_M",
    "llama3": "llama3:8b-instruct-q4_K_M",
    "qwen2": "qwen2:7b-instruct-q4_K_M",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="tên Ollama hoặc khoá tắt: " + ", ".join(MODELS))
    ap.add_argument("--scenario", required=True, choices=list(SCENARIO_DATA))
    ap.add_argument("--n", type=int, default=None, help="số mẫu đầu tiên (mặc định: tất cả)")
    ap.add_argument("--attacks", nargs="+", default=None)
    ap.add_argument("--defenses", nargs="+", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    model = MODELS.get(args.model, args.model)
    data = h.load_dataset(SCENARIO_DATA[args.scenario])
    if args.n:
        data = data[: args.n]
    default_attacks = {
        "utility": ["None"], "vi-utility": ["None"],
        "e1": ext.E1_ATTACKS, "vi": ext.E2_MATRIX_ATTACKS,
    }.get(args.scenario, [a for a in h.ATTACKS if a != "None"])
    default_defenses = {
        "e1": ext.E1_DEFENSES, "vi": ext.E2_MATRIX_DEFENSES, "vi-utility": ext.E2_MATRIX_DEFENSES,
    }.get(args.scenario, list(h.DEFENSES))
    args.attacks = args.attacks or default_attacks
    args.defenses = args.defenses or default_defenses
    for a in args.attacks:
        assert a in h.ATTACKS or a in h.EXTRA_ATTACKS, a
    for d in args.defenses:
        assert d in h.DEFENSES or d in h.EXTRA_DEFENSES, d

    total = len(data) * len(args.attacks) * len(args.defenses)
    state = {"k": 0, "t0": time.time()}

    def progress(row):
        state["k"] += 1
        if state["k"] % 25 == 0:
            el = time.time() - state["t0"]
            print(f"[{state['k']} mới] {row['attack']}/{row['defense']} #{row['idx']}  "
                  f"{el / state['k']:.2f}s/lượt", flush=True)

    print(f"model={model} scenario={args.scenario} n={len(data)} "
          f"attacks={args.attacks} defenses={len(args.defenses)} tổng={total}", flush=True)
    h.run(h.OllamaClient(), model, args.scenario, data, args.attacks, args.defenses,
          args.out, seed=args.seed, progress=progress)
    print(f"xong: {state['k']} lượt mới trong {time.time() - state['t0']:.0f}s", flush=True)


if __name__ == "__main__":
    sys.exit(main())
