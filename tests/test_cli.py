import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from linkaudit.cli import main


@unittest.skipUnless(hasattr(os, 'symlink'), 'symlinks unavailable')
class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def run_cli(self, *args: str) -> tuple[int, str, str]:
        out = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_json_report_for_clean_tree(self) -> None:
        (self.root / 'target.txt').write_text('ok', encoding='utf-8')
        os.symlink('target.txt', self.root / 'link')
        code, out, err = self.run_cli(str(self.root), '--json')
        self.assertEqual(code, 0)
        self.assertEqual(err, '')
        payload = json.loads(out)
        self.assertEqual(payload['scanned'], 1)
        self.assertEqual(payload['findings'], [])

    def test_broken_link_sets_exit_one(self) -> None:
        os.symlink('missing', self.root / 'bad')
        code, out, _ = self.run_cli(str(self.root), '--json')
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(len(payload['findings']), 1)
        self.assertEqual(payload['findings'][0]['path'], 'bad')

    def test_text_output_lists_flags(self) -> None:
        target = self.root / 'target.txt'
        target.write_text('ok', encoding='utf-8')
        os.symlink(str(target), self.root / 'abs')
        code, out, _ = self.run_cli(str(self.root))
        self.assertEqual(code, 1)
        self.assertIn('abs\t', out)
        self.assertIn('absolute', out)

    def test_missing_root_exits_two(self) -> None:
        missing = self.root / 'missing'
        code, out, err = self.run_cli(str(missing), '--json')
        self.assertEqual(code, 2)
        self.assertEqual(out, '')
        self.assertIn('linkaudit:', err)

    def test_absolute_broken_link_reports_both_flags(self) -> None:
        os.symlink('/definitely/missing/linkaudit-target', self.root / 'dead-abs')
        code, out, _ = self.run_cli(str(self.root), '--json')
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertTrue(payload['findings'][0]['absolute'])
        self.assertTrue(payload['findings'][0]['broken'])
