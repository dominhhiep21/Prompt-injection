"""Test cho adapter LightRAG, dùng fake backend (không cần cài LightRAG/Ollama)."""
import os
import sys
import unittest
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # code/

import rag_engine as re_  # noqa: E402


class FakeBackend:
    def __init__(self):
        self.enqueued = None
        self.processed = False
        self.queries = []
        self.initialized = False
        self.finalized = False

    async def initialize_storages(self):
        self.initialized = True

    async def finalize_storages(self):
        self.finalized = True

    async def apipeline_enqueue_documents(self, **kwargs):
        self.enqueued = kwargs
        return "track-1"

    async def apipeline_process_enqueue_documents(self):
        self.processed = True

    async def aquery(self, query, param=None):
        self.queries.append((query, param))
        if param.only_need_context:
            return "CONTEXT"
        return "ANSWER"


class TestIngest(unittest.IsolatedAsyncioTestCase):
    async def test_enqueue_uses_vector_only_and_matching_paths(self):
        backend = FakeBackend()
        eng = re_.RagEngine("unused", backend=backend)
        docs = [{"text": "nội dung A", "path": "a.txt"},
                {"text": "nội dung B", "path": "b.txt"}]
        await eng.ingest(docs)
        self.assertEqual(backend.enqueued["input"], ["nội dung A", "nội dung B"])
        self.assertEqual(backend.enqueued["file_paths"], ["a.txt", "b.txt"])
        self.assertEqual(backend.enqueued["process_options"], ["!", "!"])
        self.assertTrue(backend.processed)

    async def test_ingest_rejects_empty(self):
        eng = re_.RagEngine("unused", backend=FakeBackend())
        with self.assertRaises(ValueError):
            await eng.ingest([])


class TestQuery(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self._orig = re_._query_param
        re_._query_param = lambda **kwargs: SimpleNamespace(**kwargs)
        self.backend = FakeBackend()
        self.eng = re_.RagEngine("unused", backend=self.backend)

    async def asyncTearDown(self):
        re_._query_param = self._orig

    async def test_retrieve_asks_for_context_only(self):
        ctx = await self.eng.retrieve("câu hỏi")
        self.assertEqual(ctx, "CONTEXT")
        _, param = self.backend.queries[-1]
        self.assertEqual(param.mode, "naive")
        self.assertTrue(param.only_need_context)
        self.assertEqual(param.chunk_top_k, 3)
        self.assertEqual(param.max_total_tokens, 2500)
        self.assertFalse(param.enable_rerank)

    async def test_answer_uses_same_retrieval_settings(self):
        ans = await self.eng.answer("câu hỏi")
        self.assertEqual(ans, "ANSWER")
        _, param = self.backend.queries[-1]
        self.assertFalse(param.only_need_context)
        self.assertEqual(param.mode, "naive")


class TestLifecycle(unittest.IsolatedAsyncioTestCase):
    async def test_finalize_calls_backend(self):
        backend = FakeBackend()
        eng = re_.RagEngine("unused", backend=backend)
        await eng.finalize()
        self.assertTrue(backend.finalized)


class TestLoopRunner(unittest.TestCase):
    def test_runs_coroutine_from_another_thread(self):
        runner = re_.LoopRunner()
        try:
            async def work():
                return 42
            self.assertEqual(runner.run(work()), 42)
        finally:
            runner.close()

    def test_close_is_idempotent(self):
        runner = re_.LoopRunner()
        runner.close()
        runner.close()


if __name__ == "__main__":
    unittest.main()
