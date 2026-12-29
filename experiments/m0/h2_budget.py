"""H2 budget: can Harness spend limits bound one job? Run with `python -I`."""

import dataclasses
import subprocess
import sys

from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel
from pydantic_ai_harness import spend_limits
from pydantic_ai_harness.spend_limits import Budget, SpendLimits


def two_runs() -> None:
    agent = Agent(TestModel(), capabilities=[SpendLimits(budgets=[Budget(tokens=1, window='total')])])
    for n in (1, 2):
        try:
            agent.run_sync('go')
            print(f'  run {n}: allowed')
        except Exception as e:
            print(f'  run {n}: refused with {type(e).__name__}')


if len(sys.argv) > 1:
    two_runs()
else:
    print('Budget fields:', [f.name for f in dataclasses.fields(Budget)])
    print('shipped stores:', [n for n in spend_limits.__all__ if n.endswith('SpendStore')])
    for process in (1, 2):
        print(f'process {process}, token ceiling 1:', flush=True)
        subprocess.run([sys.executable, '-I', '-B', __file__, 'child'], check=True)
