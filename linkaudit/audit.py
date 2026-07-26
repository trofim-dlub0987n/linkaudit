'''Core symlink scanning logic.'''

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Finding:
    path: str
    target: str
    absolute: bool
    broken: bool

    def as_dict(self) -> dict[str, object]:
        return {
            'path': self.path,
            'target': self.target,
            'absolute': self.absolute,
            'broken': self.broken,
        }


@dataclass(frozen=True)
class AuditReport:
    root: str
    scanned: int
    findings: list[Finding]
    errors: list[str]

    def as_dict(self) -> dict[str, object]:
        return {
            'root': self.root,
            'scanned': self.scanned,
            'findings': [item.as_dict() for item in self.findings],
            'errors': self.errors,
        }


def _relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def _classify(path: Path, root: Path) -> Finding | None:
    try:
        target = os.readlink(path)
    except OSError:
        return None
    absolute = os.path.isabs(target)
    broken = not path.exists()
    if not absolute and not broken:
        return None
    return Finding(_relative(path, root), target, absolute, broken)


def audit(root: str | Path) -> AuditReport:
    root_path = Path(root).expanduser()
    if not root_path.exists():
        raise FileNotFoundError(f'root does not exist: {root_path}')
    if not root_path.is_dir():
        raise NotADirectoryError(f'root is not a directory: {root_path}')

    findings: list[Finding] = []
    errors: list[str] = []
    scanned = 0
    stack = [root_path]

    while stack:
        current = stack.pop()
        try:
            entries = list(os.scandir(current))
        except OSError as exc:
            errors.append(f'{current}: {exc.strerror or exc}')
            continue

        for entry in entries:
            try:
                if entry.is_symlink():
                    scanned += 1
                    finding = _classify(Path(entry.path), root_path)
                    if finding is not None:
                        findings.append(finding)
                elif entry.is_dir(follow_symlinks=False):
                    stack.append(Path(entry.path))
            except OSError as exc:
                errors.append(f'{entry.path}: {exc.strerror or exc}')

    findings.sort(key=lambda item: item.path)
    errors.sort()
    return AuditReport(str(root_path), scanned, findings, errors)


def filter_findings(
    findings: list[Finding],
    *,
    absolute_only: bool = False,
    broken_only: bool = False,
) -> list[Finding]:
    selected: list[Finding] = []
    for item in findings:
        if absolute_only and not item.absolute:
            continue
        if broken_only and not item.broken:
            continue
        selected.append(item)
    return selected
