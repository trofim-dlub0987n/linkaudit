import os
import tempfile
import unittest
from pathlib import Path

from linkaudit.audit import Finding, audit, filter_findings


@unittest.skipUnless(hasattr(os, 'symlink'), 'symlinks unavailable')
class AuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_relative_valid_link_is_ignored(self) -> None:
        target = self.root / 'target.txt'
        target.write_text('ok', encoding='utf-8')
        os.symlink('target.txt', self.root / 'link')
        report = audit(self.root)
        self.assertEqual(report.scanned, 1)
        self.assertEqual(report.findings, [])

    def test_broken_relative_link_is_reported(self) -> None:
        os.symlink('does-not-exist', self.root / 'missing-link')
        report = audit(self.root)
        self.assertEqual(len(report.findings), 1)
        item = report.findings[0]
        self.assertEqual(item.path, 'missing-link')
        self.assertEqual(item.target, 'does-not-exist')
        self.assertTrue(item.broken)
        self.assertFalse(item.absolute)

    def test_absolute_link_is_reported(self) -> None:
        target = self.root / 'target.txt'
        target.write_text('ok', encoding='utf-8')
        os.symlink(str(target), self.root / 'abs-link')
        report = audit(self.root)
        self.assertEqual(len(report.findings), 1)
        self.assertTrue(report.findings[0].absolute)
        self.assertFalse(report.findings[0].broken)

    def test_symlink_directory_is_not_traversed(self) -> None:
        target = self.root / 'target'
        target.mkdir()
        (target / 'inner.txt').write_text('x', encoding='utf-8')
        os.symlink(str(target), self.root / 'dir-link')
        report = audit(self.root)
        self.assertEqual(report.scanned, 1)
        self.assertEqual([item.path for item in report.findings], ['dir-link'])

    def test_filters_combine(self) -> None:
        items = [
            Finding('a', '/tmp/a', True, False),
            Finding('b', 'x', False, True),
            Finding('c', '/tmp/c', True, True),
        ]
        self.assertEqual(
            [item.path for item in filter_findings(items, absolute_only=True)],
            ['a', 'c'],
        )
        self.assertEqual(
            [item.path for item in filter_findings(items, broken_only=True)],
            ['b', 'c'],
        )
        self.assertEqual(
            [
                item.path
                for item in filter_findings(
                    items, absolute_only=True, broken_only=True
                )
            ],
            ['c'],
        )
