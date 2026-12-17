import tempfile
import unittest
from pathlib import Path

from evalrun import cli


class MissingFileTest(unittest.TestCase):
    def test_exit_code_is_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            code = cli.main([str(Path(tmp) / "absent.ini"), "--db", str(Path(tmp) / "runs.db")])
            self.assertEqual(code, 2)
