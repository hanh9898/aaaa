"""Read two pinned commits from git objects. Nothing from the repository is executed."""

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

MAX_DIFF_CHARS = 120_000
MAX_READ_CHARS = 40_000


class GitError(Exception):
    pass


def git(repo: Path, *args: str, ok: tuple[int, ...] = (0,)) -> str:
    result = subprocess.run(
        ['git', '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=/dev/null', '-c', 'core.quotePath=false', *args],
        cwd=repo,
        capture_output=True,
        timeout=60,
        env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_NO_REPLACE_OBJECTS': '1'},
    )
    if result.returncode not in ok:
        raise GitError(f'git {args[0]}: {result.stderr.decode(errors="replace").strip()}')
    return result.stdout.decode(errors='replace')


@dataclass(frozen=True)
class FileDiff:
    path: str
    text: str
    """The patch with new-file line numbers."""
    lines: frozenset[int]
    """New-file lines a finding may point at: those shown in a hunk."""


@dataclass(frozen=True)
class Snapshot:
    repo: Path
    base: str
    head: str

    @classmethod
    def pin(cls, repo: Path, base: str, head: str) -> 'Snapshot':
        """Resolve both refs once, to the merge base and the head commit."""
        ids = [
            git(repo, 'rev-parse', '--verify', '--end-of-options', f'{ref}^{{commit}}').strip() for ref in (base, head)
        ]
        return cls(repo, git(repo, 'merge-base', *ids).strip(), ids[1])

    def diff(self) -> tuple[list[FileDiff], list[str]]:
        """The changed text files, and the paths left out because the diff is too large."""
        names = git(self.repo, 'diff-tree', '-r', '--no-renames', '--name-only', '-z', self.base, self.head)
        files: list[FileDiff] = []
        too_large: list[str] = []
        size = 0
        for path in filter(None, names.split('\0')):
            # `--text`: a `.gitattributes` in the repository must not be able to hide a change.
            patch = git(
                self.repo, 'diff-tree', '-p', '-r', '--no-renames', '--no-ext-diff', '--no-textconv', '--text',
                '--no-color', '-U5', self.base, self.head, '--', f':(literal){path}',
            )  # fmt: skip
            if '\0' in patch:
                continue  # binary
            text, lines = _number(patch)
            if not text:
                continue  # mode change only
            if size + len(text) > MAX_DIFF_CHARS:
                too_large.append(path)
            else:
                size += len(text)
                files.append(FileDiff(path, text, frozenset(lines)))
        return files, too_large

    def lines(self, path: str) -> list[str]:
        return git(self.repo, 'cat-file', 'blob', f'{self.head}:{path}').split('\n')

    def read_file(self, path: str) -> str:
        """Read a file as it is in the head commit."""
        try:
            return '\n'.join(self.lines(path))[:MAX_READ_CHARS]
        except GitError:
            return f'no file {path!r} in the head commit'

    def search(self, text: str) -> str:
        """Find a fixed string in the files of the head commit."""
        found = git(self.repo, 'grep', '-n', '-I', '-F', '--no-textconv', '-e', text, self.head, '--', ok=(0, 1))
        return found[:MAX_READ_CHARS] or 'no match'


def _number(patch: str) -> tuple[str, set[int]]:
    out: list[str] = []
    valid: set[int] = set()
    n = 0
    for raw in patch.split('\n'):
        if match := re.match(r'@@ -\d+(?:,\d+)? \+(\d+)', raw):
            n = int(match[1])
            out.append(raw)
        elif not out:
            continue  # file header
        elif raw.startswith(('-', '\\')):
            out.append(f'      {raw}')
        elif raw:
            valid.add(n)
            out.append(f'{n:>5} {raw}')
            n += 1
    return '\n'.join(out), valid
