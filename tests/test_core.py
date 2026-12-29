import ast
import asyncio
import re
import sys
from pathlib import Path

import pytest

from forge_bot import core
from forge_bot.core import Budget, Effect, Journal, Step, Unsettled, Verdict, Workflow


def workflow(trace, verdict=Verdict.PASS, steps=('work', 'verify'), apply=None):
    def step(name):
        async def run(results):
            trace.append(name)
            return name

        return Step(name, run)

    async def gate():
        trace.append('gate')
        if isinstance(verdict, Exception):
            raise verdict
        return verdict

    async def act():
        trace.append('effect')

    return Workflow('w', [step(n) for n in steps], lambda results: [Effect('k', gate, apply or act)])


def go(flow, journal, job='j', **budget):
    return asyncio.run(core.run(flow, job, journal, Budget(**budget)))


def test_order_is_work_verify_gate_effect():  # P1
    trace = []
    assert go(workflow(trace), Journal(':memory:')).verdict is Verdict.PASS
    assert trace == ['work', 'verify', 'gate', 'effect']


@pytest.mark.parametrize(
    'verdict, outcome',
    [(Verdict.FAIL, Verdict.PASS), (Verdict.UNKNOWN, Verdict.UNKNOWN), (TimeoutError(), Verdict.UNKNOWN)],
)
def test_only_a_passing_gate_lets_an_effect_through(verdict, outcome):  # P2
    trace = []
    result = go(workflow(trace, verdict), Journal(':memory:'))
    assert 'effect' not in trace and result.applied == []
    assert result.verdict is outcome


def test_a_failed_step_is_unknown_and_has_no_effect():  # P2
    async def broken(results):
        raise ValueError('cannot parse')

    trace = []
    flow = workflow(trace)
    flow = Workflow('w', [Step('work', broken)], flow.effects)
    assert go(flow, Journal(':memory:')).verdict is Verdict.UNKNOWN
    assert trace == []


def test_an_effect_needs_a_key():
    with pytest.raises(ValueError):
        Effect('', None, None)


def test_a_second_run_does_nothing(tmp_path):  # P6
    trace = []
    go(workflow(trace), Journal(tmp_path / 'j.db'))
    trace.clear()
    assert go(workflow(trace), Journal(tmp_path / 'j.db')).applied == []
    assert trace == []


def test_an_interrupted_effect_is_not_repeated(tmp_path):  # P6
    async def lost_connection():
        raise ConnectionError

    trace = []
    go(workflow(trace, apply=lost_connection), Journal(tmp_path / 'j.db'))
    again = go(workflow(trace), Journal(tmp_path / 'j.db'))
    assert again.verdict is Verdict.UNKNOWN and 'effect' not in trace


def test_an_unsettled_step_is_run_again_until_attempts_run_out(tmp_path):
    calls = []

    async def shaky(results):
        calls.append(1)
        return Unsettled('partial')

    flow = Workflow('w', [Step('work', shaky)], lambda results: [])
    for _ in range(3):
        result = go(flow, Journal(tmp_path / 'j.db'), attempts=2)
    assert len(calls) == 2
    assert result.verdict is Verdict.UNKNOWN and 'attempt budget' in result.reasons[0]


def test_the_time_budget_gives_unknown():
    async def slow(results):
        await asyncio.sleep(5)

    trace = []
    flow = Workflow('w', [Step('work', slow)], workflow(trace).effects)
    assert go(flow, Journal(':memory:'), seconds=0.05).verdict is Verdict.UNKNOWN
    assert trace == []


def test_the_core_knows_no_workflow_or_forge():  # P3
    source = Path(core.__file__).read_text()
    imported = {
        name.split('.')[0]
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.Import | ast.ImportFrom)
        for name in ([a.name for a in node.names] if isinstance(node, ast.Import) else [node.module])
    }
    assert imported <= set(sys.stdlib_module_names)
    assert not re.findall(r'forge|review|finding|diff|github|gitlab|issue|triage|pull.request', source, re.IGNORECASE)
