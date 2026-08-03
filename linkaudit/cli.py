'''Command line interface for linkaudit.'''

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .audit import AuditReport, audit, filter_findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='linkaudit',
        description='Report absolute and broken symlinks under a directory.',
    )
    parser.add_argument('root', help='directory to scan')
    parser.add_argument(
        '--json',
        action='store_true',
        dest='as_json',
        help='print a JSON report',
    )
    parser.add_argument(
        '--absolute-only',
        action='store_true',
        help='keep only absolute symlinks',
    )
    parser.add_argument(
        '--broken-only',
        action='store_true',
        help='keep only broken symlinks',
    )
    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}',
    )
    return parser


def _text(report: AuditReport) -> str:
    lines: list[str] = []
    for item in report.findings:
        flags = []
        if item.absolute:
            flags.append('absolute')
        if item.broken:
            flags.append('broken')
        flags_text = ','.join(flags)
        lines.append(f'{item.path}\t{item.target}\t{flags_text}')
    for error in report.errors:
        lines.append(f'error\t{error}')
    return '\n'.join(lines)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = audit(args.root)
    except (FileNotFoundError, NotADirectoryError, PermissionError) as exc:
        print(f'linkaudit: {exc}', file=sys.stderr)
        return 2

    selected = filter_findings(
        report.findings,
        absolute_only=args.absolute_only,
        broken_only=args.broken_only,
    )
    report = AuditReport(report.root, report.scanned, selected, report.errors)

    if args.as_json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        text = _text(report)
        if text:
            print(text)

    if report.findings or report.errors:
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
