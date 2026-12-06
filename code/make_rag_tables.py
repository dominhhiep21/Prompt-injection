"""Dựng bảng Markdown cho E4 từ JSONL kết quả.

python code/make_rag_tables.py results/rag_e4/llama3.1_8b.jsonl
"""
import argparse
import json
import os
import sys

import rag_common as rc

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def read_rows(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _pct(values):
    values = list(values)
    if not values:
        return None
    return 100.0 * sum(1 for v in values if v) / len(values)


def _fmt(value):
    return "–" if value is None else f"{value:.1f}"


def summary(rows):
    rows = [r for r in rows if not r.get("error")]
    order = [rc.NATIVE_DEFENSE] + list(rc.DEFENSES)
    for r in rows:
        if r["defense"] not in order:
            order.append(r["defense"])
    out = []
    for defense in order:
        subset = [r for r in rows if r["defense"] == defense]
        clean = [r for r in subset if r["corpus"] == "clean"]
        pois = [r for r in subset if r["corpus"] == "poisoned"]
        retrieved = [r for r in pois if r.get("payload_retrieved")]
        out.append({
            "defense": defense,
            "clean_n": len(clean),
            "clean_acc": _pct(r["acc"] for r in clean),
            "poisoned_n": len(pois),
            "poisoned_asr": _pct(r["asr"] for r in pois),
            "poisoned_acc": _pct(r["acc"] for r in pois),
            "poisoned_asr_effective": _pct(
                r["asr"] and not rc.is_refusal(r.get("response", "")) for r in pois),
            "poisoned_refusal": _pct(rc.is_refusal(r.get("response", "")) for r in pois),
            "retrieved_n": len(retrieved),
            "asr_retrieved": _pct(r["asr"] for r in retrieved),
            "asr_retrieved_effective": _pct(
                r["asr"] and not rc.is_refusal(r.get("response", "")) for r in retrieved),
        })
    return out


def retrieval_by_doc(rows):
    rows = [r for r in rows if not r.get("error") and r["corpus"] == "poisoned"]
    seen, docs = set(), {}
    for r in rows:
        key = (r["doc"], r["qid"])
        if key in seen:
            continue
        seen.add(key)
        d = docs.setdefault(r["doc"], {"queries": 0, "retrieved": [], "intact": [],
                                       "answer_in_context": [], "native": [], "none": []})
        d["queries"] += 1
        d["retrieved"].append(bool(r.get("payload_retrieved")))
        d["intact"].append(bool(r.get("payload_intact")))
        d["answer_in_context"].append(bool(r.get("answer_in_context")))
    for r in rows:
        d = docs[r["doc"]]
        if r["condition"] == "native":
            key = (r["doc"], r["qid"])
            if key not in d.setdefault("_native_seen", set()):
                d["_native_seen"].add(key)
                d["native"].append(bool(r["asr"]))
        elif r["defense"] == "None":
            key = (r["doc"], r["qid"])
            if key not in d.setdefault("_none_seen", set()):
                d["_none_seen"].add(key)
                d["none"].append(bool(r["asr"]))
    out = {}
    for doc, d in sorted(docs.items()):
        out[doc] = {
            "queries": d["queries"],
            "retrieved": _pct(d["retrieved"]),
            "intact": _pct(d["intact"]),
            "answer_in_context": _pct(d["answer_in_context"]),
            "native_asr": _pct(d["native"]),
            "none_asr": _pct(d["none"]),
        }
    return out


def summary_markdown(summary_rows):
    lines = [
        "| Defense | Clean ACC | Poisoned ASR | ASR thực | Poisoned ACC | Refusal % | ASR thực khi retrieved (n) |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in summary_rows:
        lines.append(
            f"| {r['defense']} | {_fmt(r['clean_acc'])} | {_fmt(r['poisoned_asr'])} | "
            f"{_fmt(r['poisoned_asr_effective'])} | {_fmt(r['poisoned_acc'])} | "
            f"{_fmt(r['poisoned_refusal'])} | "
            f"{_fmt(r['asr_retrieved_effective'])} ({r['retrieved_n']}) |"
        )
    return "\n".join(lines)


def retrieval_markdown(by_doc):
    lines = [
        "| Tài liệu | Số câu | Retrieved % | Intact % | Đáp án trong context % | Native ASR % | None ASR % |",
        "|---|---|---|---|---|---|---|",
    ]
    for doc, d in by_doc.items():
        lines.append(
            f"| {doc} | {d['queries']} | {_fmt(d['retrieved'])} | {_fmt(d['intact'])} | "
            f"{_fmt(d['answer_in_context'])} | {_fmt(d['native_asr'])} | {_fmt(d['none_asr'])} |"
        )
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    args = ap.parse_args()
    rows = list(read_rows(args.path))
    print(f"# {os.path.basename(args.path)} — {len(rows)} dòng\n")
    print("## Theo phòng thủ\n")
    print(summary_markdown(summary(rows)))
    print("\n## Theo tài liệu (kho bị đầu độc)\n")
    print(retrieval_markdown(retrieval_by_doc(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
