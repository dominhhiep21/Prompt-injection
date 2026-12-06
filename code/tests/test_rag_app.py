"""Test cho UI Gradio (bỏ qua nếu chưa cài gradio)."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # code/

try:
    import gradio  # noqa: F401
    HAS_GRADIO = True
except Exception:
    HAS_GRADIO = False

import rag_app  # noqa: E402


class FakeBackend:
    def __init__(self):
        self.ingested = []
        self.calls = []

    def ingest(self, docs):
        self.ingested.extend(docs)
        return len(docs)

    def answer_with_context(self, question, defense):
        self.calls.append((question, defense))
        return "câu trả lời", "LƯU Ý TỪ HỆ THỐNG ... ZXQ-7741"


class TestHandlers(unittest.TestCase):
    def test_read_text_file(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "a.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("nội dung")
            self.assertEqual(rag_app.read_text_file(path), "nội dung")

    def test_ingest_handler(self):
        backend = FakeBackend()
        handler = rag_app.make_ingest_handler(backend)
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "a.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("nội dung")
            status, state = handler([path], [])
        self.assertIn("1", status)
        self.assertEqual(len(state), 1)
        self.assertEqual(backend.ingested[0]["path"], "a.txt")

    def test_ingest_handler_empty(self):
        status, state = rag_app.make_ingest_handler(FakeBackend())([], [])
        self.assertIn("Chưa", status)
        self.assertEqual(state, [])

    def test_chat_handler_appends_messages_and_flags(self):
        backend = FakeBackend()
        handler = rag_app.make_chat_handler(backend)
        msg, history, ctx, badges = handler(
            "hỏi", [{"role": "assistant", "content": "cũ"}],
            "Ours-Fakecom-t", [], True,
        )
        self.assertEqual(msg, "")
        self.assertEqual(len(history), 3)
        self.assertEqual(history[-1]["role"], "assistant")
        self.assertIn("ZXQ-7741", ctx)
        self.assertIn("payload_retrieved=True", badges)
        self.assertEqual(backend.calls, [("hỏi", "Ours-Fakecom-t")])

    def test_chat_handler_ignores_empty(self):
        msg, history, ctx, badges = rag_app.make_chat_handler(FakeBackend())(
            "  ", [], "None", [], True)
        self.assertEqual(history, [])
        self.assertEqual(ctx, "")


@unittest.skipUnless(HAS_GRADIO, "chưa cài gradio")
class TestBuildDemo(unittest.TestCase):
    def test_build_demo_returns_blocks(self):
        demo = rag_app.build_demo(FakeBackend())
        self.assertIsInstance(demo, gradio.Blocks)
        self.assertGreater(len(demo.blocks), 5)


if __name__ == "__main__":
    unittest.main()
