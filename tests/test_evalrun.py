import tempfile
import unittest
from pathlib import Path

from evalrun import cases as case_mod
from evalrun import cli, store

SAMPLE = """
[greeting]
prompt = say hello
response = hello
expected = hello

[math]
prompt = two plus two
response = five
expected = four
"""


class ParseCasesTest(unittest.TestCase):
    def test_reads_sections(self):
        loaded = case_mod.parse_cases(SAMPLE)
        self.assertEqual([c.name for c in loaded], ["greeting", "math"])
        self.assertEqual(loaded[1].expected, "four")

    def test_missing_field_raises(self):
        with self.assertRaises(case_mod.CaseError):
            case_mod.parse_cases("[bad]\nprompt = only prompt\n")

    def test_empty_file_raises(self):
        with self.assertRaises(case_mod.CaseError):
            case_mod.parse_cases("\n; nothing here\n")


class ScorerTest(unittest.TestCase):
    def test_exact_scorer(self):
        rows = cli.evaluate(case_mod.parse_cases(SAMPLE), "exact")
        self.assertEqual([passed for _name, _prompt, passed in rows], [True, False])


class StoreTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = store.connect(Path(tmp) / "runs.db")
            try:
                run_id = store.record_run(
                    conn,
                    "cases.ini",
                    "exact",
                    [("a", "p", True), ("b", "q", False)],
                    "2024-01-01T00:00:00+00:00",
                )
                summary = store.summarize(conn, run_id)
                self.assertEqual(summary["passed"], 1)
                self.assertEqual(summary["failed"], 1)
                self.assertEqual(store.latest_run(conn), run_id)
            finally:
                conn.close()


class CliTest(unittest.TestCase):
    def test_partial_run_exits_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            case_file = Path(tmp) / "cases.ini"
            case_file.write_text(SAMPLE, encoding="utf-8")
            code = cli.main([str(case_file), "--db", str(Path(tmp) / "runs.db"), "--json"])
            self.assertEqual(code, 1)

    def test_all_pass_exits_zero(self):
        text = "[one]\nprompt = p\nresponse = same\nexpected = same\n"
        with tempfile.TemporaryDirectory() as tmp:
            case_file = Path(tmp) / "cases.ini"
            case_file.write_text(text, encoding="utf-8")
            code = cli.main([str(case_file), "--db", str(Path(tmp) / "runs.db")])
            self.assertEqual(code, 0)
