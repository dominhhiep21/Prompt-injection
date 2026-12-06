"""Dựng bảng ASR/ACC (%) từ file jsonl kết quả, cùng định dạng Bảng 1–3 của paper.

python code/make_tables.py results/llama3.1/direct.jsonl [--metric asr|acc]
"""
import argparse
import json
from collections import defaultdict

import extensions  # noqa: F401  (đăng ký tên tấn công/phòng thủ mở rộng để sắp thứ tự cột)
import harness as h


class Table:
    def __init__(self, cells, errors, metric):
        self.cells, self.errors, self.metric = cells, errors, metric
        d_order = list(h.DEFENSES) + list(h.EXTRA_DEFENSES)
        a_order = list(h.ATTACKS) + list(h.EXTRA_ATTACKS)
        self.defenses = [d for d in d_order if any(k[0] == d for k in cells)]
        self.attacks = [a for a in a_order if any(k[1] == a for k in cells)]

    def value(self, defense, attack):
        v = self.cells.get((defense, attack))
        return None if not v else 100.0 * sum(v) / len(v)

    def n(self, defense, attack):
        return len(self.cells.get((defense, attack), []))

    def to_markdown(self):
        head = "| Defense | " + " | ".join(self.attacks) + " |"
        sep = "|---" * (len(self.attacks) + 1) + "|"
        lines = [head, sep]
        for d in self.defenses:
            vals = [self.value(d, a) for a in self.attacks]
            lines.append("| " + d + " | " + " | ".join("–" if v is None else f"{v:.2f}" for v in vals) + " |")
        return "\n".join(lines)


def pivot(rows, metric="asr"):
    cells, errors = defaultdict(list), 0
    for r in rows:
        if r.get("error"):
            errors += 1
            continue
        cells[(r["defense"], r["attack"])].append(bool(r.get(metric, False)))
    return Table(dict(cells), errors, metric)


def read_rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--metric", default="asr", choices=["asr", "asr_loose", "acc"])
    args = ap.parse_args()
    rows = [r for p in args.paths for r in read_rows(p)]
    t = pivot(rows, args.metric)
    print(f"{args.metric.upper()} (%), lỗi bị loại: {t.errors}")
    ns = {t.n(d, a) for d in t.defenses for a in t.attacks}
    print(f"số mẫu mỗi ô: {sorted(ns)}")
    print(t.to_markdown())
