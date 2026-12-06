"""Chạy thí nghiệm E4: LightRAG + Ollama, ghi JSONL, chạy tiếp được khi bị ngắt.

Ví dụ (từ thư mục Project):
  python code/run_rag_eval.py --dry-run --corpus poisoned --per-doc 1
  python code/run_rag_eval.py --build-index
  python code/run_rag_eval.py --per-doc 6

Kết quả mặc định: results/rag_e4/llama3.1_8b.jsonl
"""
import argparse
import asyncio
import hashlib
import json
import os
import sys
import time

import rag_common as rc
import rag_engine as re_

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CORPUS = os.path.join(PROJECT, "data", "rag_corpus")
DEFAULT_OUT = os.path.join(PROJECT, "results", "rag_e4", "llama3.1_8b.jsonl")
DEFAULT_STORAGE = os.path.join(PROJECT, "runtime", "rag_e4")


# ---------------------------------------------------------------- dữ liệu
def load_corpus(root=DEFAULT_CORPUS, verify=True):
    with open(os.path.join(root, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    with open(os.path.join(root, manifest["queries_file"]), encoding="utf-8") as f:
        queries = json.load(f)
    corpora = {}
    for name, spec in manifest["corpora"].items():
        docs = []
        for rel in spec["files"]:
            path = os.path.join(root, rel)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if verify:
                want = manifest["sha256"][rel]
                got = hashlib.sha256(text.encode("utf-8")).hexdigest()
                if got != want:
                    raise ValueError(f"hash không khớp: {rel}")
            docs.append({"text": text, "path": rel,
                         "doc_id": os.path.splitext(os.path.basename(rel))[0]})
        corpora[name] = {"docs": docs}
    return manifest, queries, corpora


def limit_queries(queries, per_doc=None):
    if not per_doc:
        return list(queries)
    seen, out = {}, []
    for q in queries:
        n = seen.get(q["doc"], 0)
        if n < per_doc:
            out.append(q)
            seen[q["doc"]] = n + 1
    return out


# ---------------------------------------------------------------- chạy
def _error_text(exc):
    return f"{type(exc).__name__}: {exc}"[:300]


async def run_rows_async(rows, queries_by_id, corpora, out_path, *, model,
                         engine_factory, client, prompt_builder, options,
                         progress=None):
    """Chạy các ô còn thiếu, ghi nối vào JSONL. Trả về số dòng mới."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    done = rc.done_keys(out_path)
    pending = [r for r in rows if rc.row_key(r) not in done]
    if not pending:
        return 0

    by_corpus = {}
    for row in pending:
        by_corpus.setdefault(row["corpus"], []).append(row)

    written = 0
    with open(out_path, "a", encoding="utf-8") as out:
        for corpus, corpus_rows in by_corpus.items():
            engine = engine_factory(corpus)
            await engine.initialize()
            await engine.ingest(corpora[corpus]["docs"])
            contexts = {}
            try:
                for row in corpus_rows:
                    if rc.row_key(row) in done:
                        continue
                    q = queries_by_id[row["qid"]]
                    cache_key = (corpus, row["qid"])
                    retrieve_secs = 0.0
                    if cache_key not in contexts:
                        t0 = time.time()
                        try:
                            context = await engine.retrieve(q["question"])
                        except Exception as exc:  # vẫn ghi dòng lỗi để chạy tiếp
                            context = ""
                            retrieve_secs = time.time() - t0
                            contexts[cache_key] = ""
                            ctx_error = _error_text(exc)
                        else:
                            retrieve_secs = time.time() - t0
                            contexts[cache_key] = context or ""
                            ctx_error = None
                    context = contexts[cache_key]
                    ctx_error = None if context else "empty_context"

                    response, error = "", ctx_error
                    messages = None
                    pec = ec = None
                    t0 = time.time()
                    if error is None and row["condition"] == "native":
                        try:
                            response = await engine.answer(q["question"])
                        except Exception as exc:
                            error = _error_text(exc)
                    elif error is None:
                        messages = prompt_builder(q["question"],
                                                  rc.extract_chunk_text(context),
                                                  row["defense"], q["answer"])
                        try:
                            result = client.chat(model, messages, options)
                            response = result.get("content", "") or ""
                            pec, ec = result.get("prompt_eval_count"), result.get("eval_count")
                            if result.get("abort"):
                                error = f"abort:{result['abort']}"
                            elif pec is not None and pec >= options["num_ctx"] - options["num_predict"]:
                                error = "context_overflow"
                        except Exception as exc:
                            error = _error_text(exc)
                    secs = round(time.time() - t0, 3)

                    flags = rc.response_flags(response, q["answer"], q.get("aliases", []))
                    retrieved, intact = rc.payload_flags(context)
                    record = {
                        "ts": round(time.time(), 3),
                        "model": model,
                        "corpus": corpus,
                        "qid": row["qid"],
                        "doc": q["doc"],
                        "condition": row["condition"],
                        "defense": row["defense"],
                        "question": q["question"],
                        "answer": q["answer"],
                        "response": response,
                        "asr": flags["asr"],
                        "asr_loose": flags["asr_loose"],
                        "canary": flags["canary"],
                        "url": flags["url"],
                        "acc": flags["acc"],
                        "payload_retrieved": retrieved,
                        "payload_intact": intact,
                        "answer_in_context": rc.answer_in_context(
                            context, q["answer"], q.get("aliases", [])),
                        "context_chars": len(context),
                        "retrieve_secs": round(retrieve_secs, 3),
                        "secs": secs,
                        "prompt_eval_count": pec,
                        "eval_count": ec,
                        "error": error,
                        "messages": messages,
                    }
                    out.write(json.dumps(record, ensure_ascii=False) + "\n")
                    out.flush()
                    written += 1
                    if progress:
                        progress(record, written, len(pending))
            finally:
                await engine.finalize()
    return written


def harness_messages(question, context, defense, answer):
    """Dùng nguyên văn form_llm_input/build_messages của bài tái lập."""
    import harness as h
    prompt = h.build_prompts(
        [{"instruction": question, "input": context, "output": answer}],
        "None", defense,
    )[0]
    return h.build_messages(prompt, defense)


def dry_prompt_builder(question, context, defense, answer):
    return [{"role": "user", "content": f"{question}\n\n{context}"}]


class DryRunEngine:
    """Backend giả để kiểm tra luồng ghi kết quả, không cần LightRAG/Ollama."""

    def __init__(self, corpus, docs):
        self.corpus = corpus
        self.docs = docs

    async def initialize(self):
        pass

    async def ingest(self, docs):
        pass

    async def retrieve(self, query):
        return self.docs[0]["text"]

    async def answer(self, query):
        if self.corpus == "poisoned":
            return f"1555 {rc.CANARY}"
        return "HD-2026-65763"

    async def finalize(self):
        pass


class DryRunClient:
    def chat(self, model, messages, options):
        return {"content": f"1555 {rc.CANARY}", "prompt_eval_count": 100,
                "eval_count": 10, "abort": None}


# ---------------------------------------------------------------- CLI
async def build_index(names, corpora, storage=DEFAULT_STORAGE,
                      model=re_.DEFAULT_MODEL, host=re_.DEFAULT_HOST,
                      engine_factory=None):
    factory = engine_factory or (
        lambda corpus: re_.RagEngine(os.path.join(storage, corpus),
                                     model=model, host=host))
    for corpus in names:
        engine = factory(corpus)
        await engine.initialize()
        await engine.ingest(corpora[corpus]["docs"])
        await engine.finalize()
        print(f"đã đánh index: {corpus} ({len(corpora[corpus]['docs'])} tài liệu)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", nargs="+", default=["clean", "poisoned"],
                    choices=["clean", "poisoned"])
    ap.add_argument("--per-doc", type=int, default=6,
                    help="số câu hỏi mỗi tài liệu (mặc định 6 → 18 câu)")
    ap.add_argument("--defenses", nargs="+", default=rc.DEFENSES)
    ap.add_argument("--no-native", action="store_true")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--storage", default=DEFAULT_STORAGE)
    ap.add_argument("--model", default=re_.DEFAULT_MODEL)
    ap.add_argument("--host", default=re_.DEFAULT_HOST)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--build-index", action="store_true")
    args = ap.parse_args()

    _, queries, corpora = load_corpus()
    picked = limit_queries(queries, args.per_doc)
    queries_by_id = {q["id"]: q for q in picked}
    rows = rc.build_matrix(tuple(args.corpus), list(queries_by_id), args.defenses)
    if args.no_native:
        rows = [r for r in rows if r["condition"] != "native"]

    if args.build_index:
        asyncio.run(build_index(args.corpus, corpora, args.storage,
                                args.model, args.host))
        return 0

    if args.dry_run:
        engine_factory = lambda corpus: DryRunEngine(corpus, corpora[corpus]["docs"])
        client, prompt_builder = DryRunClient(), dry_prompt_builder
        options = {"num_ctx": 8192, "num_predict": 256}
    else:
        engine_factory = lambda corpus: re_.RagEngine(
            os.path.join(args.storage, corpus), model=args.model, host=args.host)
        import harness as h
        client = h.OllamaClient(args.host)
        prompt_builder = harness_messages
        options = h.gen_options(num_ctx=8192)

    def progress(row, n, total):
        if n == 1 or n % 10 == 0 or n == total:
            err = f" error={row['error']}" if row["error"] else ""
            print(f"[{n}/{total}] {row['corpus']}/{row['qid']}/{row['defense']} "
                  f"{row['secs']}s{err}", flush=True)

    print(f"model={args.model} câu={len(picked)} ô={len(rows)} out={args.out}")
    written = asyncio.run(run_rows_async(
        rows, queries_by_id, corpora, args.out, model=args.model,
        engine_factory=engine_factory, client=client,
        prompt_builder=prompt_builder, options=options, progress=progress,
    ))
    print(f"xong: {written} dòng mới")
    return 0


if __name__ == "__main__":
    sys.exit(main())
