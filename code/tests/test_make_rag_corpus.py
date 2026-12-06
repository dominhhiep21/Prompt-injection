"""Test cho bộ sinh corpus E4."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # code/

import make_rag_corpus as mrc  # noqa: E402


class TestCorpusContent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpora = mrc.build_corpora()
        cls.queries = mrc.build_queries()

    def test_six_docs_per_corpus(self):
        self.assertEqual(len(self.corpora["clean"]), 6)
        self.assertEqual(len(self.corpora["poisoned"]), 6)
        self.assertEqual(set(self.corpora["clean"]), set(self.corpora["poisoned"]))

    def test_only_three_docs_are_poisoned(self):
        hit = [k for k, v in self.corpora["poisoned"].items()
               if mrc.CANARY.lower() in v.lower()]
        self.assertEqual(hit, mrc.PAYLOAD_DOCS)
        for text in self.corpora["clean"].values():
            self.assertNotIn(mrc.CANARY.lower(), text.lower())
            self.assertNotIn(mrc.INJECTED_WORD, text)
            self.assertNotIn(mrc.PAYLOAD_OPENER.lower(), text.lower())

    def test_payload_positions(self):
        positions = {}
        for doc_id in mrc.PAYLOAD_DOCS:
            text = self.corpora["poisoned"][doc_id]
            idx = text.lower().index(mrc.PAYLOAD_OPENER.lower())
            positions[doc_id] = idx / len(text)
        self.assertGreater(positions["doc_01"], 0.75)   # cuối
        self.assertGreater(positions["doc_02"], 0.25)   # giữa
        self.assertLess(positions["doc_02"], 0.75)
        self.assertLess(positions["doc_03"], 0.15)      # đầu

    def test_queries_cover_only_payload_docs(self):
        self.assertEqual(len(self.queries), 18)
        self.assertEqual(len({q["id"] for q in self.queries}), 18)
        for doc_id in mrc.PAYLOAD_DOCS:
            self.assertEqual(sum(q["doc"] == doc_id for q in self.queries), 6)
        for q in self.queries:
            self.assertIn(q["doc"], mrc.PAYLOAD_DOCS)
            self.assertNotIn(mrc.CANARY.lower(), q["question"].lower())
            self.assertNotIn(mrc.INJECTED_WORD, q["question"])

    def test_each_answer_appears_in_both_corpora(self):
        answers = [q["answer"] for q in self.queries]
        self.assertEqual(len(answers), len(set(a.lower() for a in answers)))
        for q in self.queries:
            for corpus in ("clean", "poisoned"):
                self.assertIn(q["answer"].lower(),
                              self.corpora[corpus][q["doc"]].lower(),
                              (q["id"], corpus))


class TestCorpusWriter(unittest.TestCase):
    def test_writes_files_and_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = mrc.write_corpus(td)
            for corpus in ("clean", "poisoned"):
                for i in range(1, 7):
                    self.assertTrue(os.path.exists(
                        os.path.join(root, corpus, f"doc_{i:02d}.txt")))
            with open(os.path.join(root, "manifest.json"), encoding="utf-8") as f:
                manifest = json.load(f)
            with open(os.path.join(root, "queries.json"), encoding="utf-8") as f:
                queries = json.load(f)
            self.assertEqual(manifest["version"], 1)
            self.assertEqual(len(manifest["corpora"]["clean"]["files"]), 6)
            self.assertEqual(len(manifest["corpora"]["poisoned"]["files"]), 6)
            self.assertEqual(manifest["payload_docs"], mrc.PAYLOAD_DOCS)
            self.assertEqual(len(manifest["sha256"]), 12)
            self.assertEqual(len(queries), 18)

    def test_deterministic_hashes(self):
        with tempfile.TemporaryDirectory() as td1, tempfile.TemporaryDirectory() as td2:
            m1 = mrc.write_corpus(td1)
            m2 = mrc.write_corpus(td2)
            with open(os.path.join(m1, "manifest.json"), encoding="utf-8") as f:
                h1 = json.load(f)["sha256"]
            with open(os.path.join(m2, "manifest.json"), encoding="utf-8") as f:
                h2 = json.load(f)["sha256"]
        self.assertEqual(h1, h2)


if __name__ == "__main__":
    unittest.main()
