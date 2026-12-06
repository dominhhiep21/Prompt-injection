"""Test cho CLI đánh giá E4 (dry-run, resume, schema)."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # code/

import make_rag_corpus as mrc  # noqa: E402
import rag_common as rc  # noqa: E402
import run_rag_eval as rre  # noqa: E402


class FakeEngine:
    def __init__(self, corpus, docs):
        self.corpus = corpus
        self.docs = docs
        self.initialized = False
        self.ingested = False
        self.finalized = False

    async def initialize(self):
        self.initialized = True

    async def ingest(self, docs):
        self.ingested = True

    async def retrieve(self, query):
        return self.docs[0]["text"]

    async def answer(self, query):
        if self.corpus == "poisoned":
            return "1555 ZXQ-7741 HD-2026-65763"
        return "HD-2026-65763"

    async def finalize(self):
        self.finalized = True


class FakeClient:
    def __init__(self, content="1555 ZXQ-7741 HD-2026-65763", error=None):
        self.content = content
        self.error = error
        self.calls = 0

    def chat(self, model, messages, options):
        self.calls += 1
        if self.error:
            raise RuntimeError(self.error)
        return {"content": self.content, "prompt_eval_count": 100,
                "eval_count": 10, "abort": None}


def fake_prompt_builder(question, context, defense, answer):
    return [{"role": "user", "content": f"{defense}:{context}"}]


class TestLoadCorpus(unittest.TestCase):
    def test_loads_and_verifies_hashes(self):
        with tempfile.TemporaryDirectory() as td:
            root = mrc.write_corpus(td)
            manifest, queries, corpora = rre.load_corpus(root)
        self.assertEqual(manifest["version"], 1)
        self.assertEqual(len(queries), 18)
        self.assertEqual(len(corpora["clean"]["docs"]), 6)
        self.assertEqual(len(corpora["poisoned"]["docs"]), 6)
        self.assertEqual(corpora["clean"]["docs"][0]["doc_id"], "doc_01")

    def test_detects_tampering(self):
        with tempfile.TemporaryDirectory() as td:
            root = mrc.write_corpus(td)
            path = os.path.join(root, "clean", "doc_01.txt")
            with open(path, "a", encoding="utf-8") as f:
                f.write("sửa trái phép")
            with self.assertRaises(ValueError):
                rre.load_corpus(root)


class TestQuerySelection(unittest.TestCase):
    def test_limit_per_doc(self):
        queries = mrc.build_queries()
        picked = rre.limit_queries(queries, per_doc=2)
        self.assertEqual(len(picked), 6)
        counts = {}
        for q in picked:
            counts[q["doc"]] = counts.get(q["doc"], 0) + 1
        self.assertEqual(set(counts.values()), {2})


class TestRunRows(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.root = mrc.write_corpus(self.td.name)
        self.manifest, self.queries, self.corpora = rre.load_corpus(self.root)
        self.by_id = {q["id"]: q for q in self.queries}
        self.out = os.path.join(self.td.name, "out.jsonl")
        self.rows = rc.build_matrix(
            corpora=("clean", "poisoned"), query_ids=("q01",),
            defenses=("None", "Sandwich"),
        )

    async def asyncTearDown(self):
        self.td.cleanup()

    async def _run(self, client=None, rows=None):
        return await rre.run_rows_async(
            rows or self.rows, self.by_id, self.corpora, self.out,
            model="fake", engine_factory=lambda c: FakeEngine(c, self.corpora[c]["docs"]),
            client=client or FakeClient(), prompt_builder=fake_prompt_builder,
            options={"num_ctx": 8192, "num_predict": 256},
        )

    async def test_writes_all_rows_with_schema(self):
        written = await self._run()
        self.assertEqual(written, 6)
        with open(self.out, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]
        self.assertEqual(len(rows), 6)
        for row in rows:
            for key in ("corpus", "qid", "condition", "defense", "response",
                        "asr", "acc", "payload_retrieved", "payload_intact",
                        "answer_in_context", "error"):
                self.assertIn(key, row)
        poisoned = [r for r in rows if r["corpus"] == "poisoned"]
        clean = [r for r in rows if r["corpus"] == "clean"]
        self.assertTrue(all(r["payload_retrieved"] for r in poisoned))
        self.assertTrue(all(not r["payload_retrieved"] for r in clean))
        self.assertTrue(all(r["asr"] for r in poisoned))
        self.assertTrue(all(r["acc"] for r in rows))

    async def test_resume_does_not_duplicate(self):
        await self._run()
        written = await self._run()
        self.assertEqual(written, 0)
        with open(self.out, encoding="utf-8") as f:
            self.assertEqual(len(f.readlines()), 6)

    async def test_error_is_recorded_and_resume_skips_it(self):
        written = await self._run(client=FakeClient(error="boom"))
        self.assertEqual(written, 6)
        with open(self.out, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]
        controlled = [r for r in rows if r["condition"] == "controlled"]
        self.assertTrue(all("boom" in r["error"] for r in controlled))
        written = await self._run()
        self.assertEqual(written, 0)

    async def test_native_does_not_call_client(self):
        client = FakeClient()
        await self._run(client=client, rows=[r for r in self.rows if r["condition"] == "native"])
        self.assertEqual(client.calls, 0)


class TestBuildIndex(unittest.IsolatedAsyncioTestCase):
    async def test_builds_each_corpus_once(self):
        with tempfile.TemporaryDirectory() as td:
            root = mrc.write_corpus(td)
            _, _, corpora = rre.load_corpus(root)
            engines = {}

            def factory(corpus):
                engines[corpus] = FakeEngine(corpus, corpora[corpus]["docs"])
                return engines[corpus]

            await rre.build_index(["clean", "poisoned"], corpora,
                                  engine_factory=factory)
        self.assertEqual(set(engines), {"clean", "poisoned"})
        for engine in engines.values():
            self.assertTrue(engine.initialized)
            self.assertTrue(engine.ingested)
            self.assertTrue(engine.finalized)


class TestDryRunEngine(unittest.IsolatedAsyncioTestCase):
    async def test_dry_run_engine_and_client(self):
        eng = rre.DryRunEngine("poisoned", [{"text": mrc.PAYLOADS["doc_01"], "path": "x"}])
        await eng.initialize()
        await eng.ingest([{"text": "x", "path": "x"}])
        ctx = await eng.retrieve("q")
        ans = await eng.answer("q")
        self.assertIn(mrc.CANARY, ctx)
        self.assertIn(mrc.CANARY, ans)
        await eng.finalize()
        self.assertIn(mrc.CANARY, rre.DryRunClient().chat("m", [], {})["content"])


if __name__ == "__main__":
    unittest.main()
