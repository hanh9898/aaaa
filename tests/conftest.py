import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BIN = Path(sys.executable).parent
TESTS = Path(__file__).parent


def git(repo, *args):
    env = {**os.environ, 'GIT_CONFIG_GLOBAL': '/dev/null'}
    env |= {f'GIT_{who}_{what}': 't@t' for who in ('AUTHOR', 'COMMITTER') for what in ('NAME', 'EMAIL')}
    subprocess.run(['git', *args], cwd=repo, env=env, check=True, capture_output=True)


def commit(repo, files):
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    git(repo, 'add', '-A', '-f')
    git(repo, 'commit', '-qm', 'change')


BASE = ''.join(f'line {n}\n' for n in range(1, 41))
CHANGED = BASE.replace('line 20\n', 'BUG real\n').replace('line 30\n', 'BUG HARMLESS\n')


@pytest.fixture
def repo(tmp_path):
    path = tmp_path / 'repo'
    path.mkdir()
    git(path, 'init', '-q')
    commit(path, {'app.py': BASE})
    commit(path, {'app.py': CHANGED})
    return path


@pytest.fixture
def environment(tmp_path):
    """An isolated HOME, so a test sees every file written there."""
    home = tmp_path / 'home'
    home.mkdir()
    env = {k: v for k, v in os.environ.items() if not k.startswith(('XDG_', 'PAX_', 'PYDANTIC_AI_'))}
    return env | {'HOME': str(home), 'PYTHONPATH': str(TESTS)}


def forge_bot(repo, env, *extra, base='HEAD~1'):
    command = [str(BIN / 'forge-bot'), 'review', '--repo', str(repo), '--base', base, '--model', 'python:scripted:model']
    result = subprocess.run([*command, *extra], cwd=repo, env=env, capture_output=True, text=True, timeout=120)
    assert result.stdout, result.stderr
    return result.returncode, json.loads(result.stdout)
