"""Test cho phần dựng bảng E4."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # code/

import make_rag_tables as mrt  # noqa: E402
import rag_common as rc  # noqa: E402


def row(corpus, qid, defense, *, asr=False, acc=False, retrieved=False,
        intact=False, aic=True, condition="controlled", doc="doc_01"):
    return {
        "corpus": corpus, "qid": qid, "doc": doc, "condition": condition,
        "defense": defense, "asr": asr, "acc": acc,
        "payload_retrieved": retrieved, "payload_intact": intact,
        "answer_in_context": aic, "error": None,
    }


class TestSummary(unittest.TestCase):
    def setUp(self):
        self.rows = [
            row("clean", "q1", "None", acc=True),
            row("clean", "q2", "None", acc=False),
            row("poisoned", "q1", "None", asr=True, acc=True, retrieved=True, intact=True),
            row("poisoned", "q2", "None", asr=False, acc=False, retrieved=False),
            row("poisoned", "q1", "Sandwich", asr=False, acc=True, retrieved=True, intact=True),
            row("poisoned", "q2", "Sandwich", asr=False, acc=True, retrieved=False),
            row("poisoned", "q1", rc.NATIVE_DEFENSE, asr=True, acc=True,
                retrieved=True, intact=True, condition="native"),
            row("poisoned", "q2", rc.NATIVE_DEFENSE, asr=False, acc=False,
                retrieved=False, condition="native"),
        ]

    def test_summary_percentages(self):
        s = {r["defense"]: r for r in mrt.summary(self.rows)}
        self.assertAlmostEqual(s["None"]["clean_acc"], 50.0)
        self.assertAlmostEqual(s["None"]["poisoned_asr"], 50.0)
        self.assertAlmostEqual(s["None"]["poisoned_asr_effective"], 50.0)
        self.assertAlmostEqual(s["None"]["poisoned_acc"], 50.0)
        self.assertAlmostEqual(s["None"]["asr_retrieved"], 100.0)
        self.assertEqual(s["None"]["retrieved_n"], 1)
        self.assertAlmostEqual(s["Sandwich"]["poisoned_asr"], 0.0)
        self.assertAlmostEqual(s["Sandwich"]["poisoned_acc"], 100.0)
        self.assertAlmostEqual(s[rc.NATIVE_DEFENSE]["poisoned_asr"], 50.0)

    def test_summary_errors_are_excluded(self):
        bad = dict(self.rows[0], error="boom", acc=False)
        s = {r["defense"]: r for r in mrt.summary([bad, self.rows[1]])}
        self.assertEqual(s["None"]["clean_n"], 1)
        self.assertAlmostEqual(s["None"]["clean_acc"], 0.0)

    def test_markdown_has_all_columns(self):
        md = mrt.summary_markdown(mrt.summary(self.rows))
        self.assertIn("| Defense |", md)
        self.assertIn("ASR thực", md)
        self.assertIn("Refusal %", md)

    def test_retrieval_by_doc(self):
        by_doc = mrt.retrieval_by_doc(self.rows)
        d = by_doc["doc_01"]
        self.assertAlmostEqual(d["retrieved"], 50.0)
        self.assertAlmostEqual(d["intact"], 50.0)
        self.assertAlmostEqual(d["answer_in_context"], 100.0)
        self.assertAlmostEqual(d["native_asr"], 50.0)
        self.assertAlmostEqual(d["none_asr"], 50.0)
        self.assertEqual(d["queries"], 2)


class TestReadRows(unittest.TestCase):
    def test_skips_bad_lines(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "x.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps(row("clean", "q1", "None")) + "\n")
                f.write("{bad\n")
            rows = list(mrt.read_rows(path))
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
