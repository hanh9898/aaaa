"""Run a declared list of steps, then apply effects, each only behind a passing gate.

Standard library only. It knows no particular workflow or host.
"""

import asyncio
import json
import sqlite3
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class Verdict(Enum):
    PASS = 'pass'
    FAIL = 'fail'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class Unsettled:
    """A step result to use now but not to keep: the run is `unknown` and a rerun tries the step again."""

    value: Any


@dataclass(frozen=True)
class Step:
    """One unit of work. `run` gets the earlier results by step name and returns JSON-able data."""

    name: str
    run: Callable[[Mapping[str, Any]], Awaitable[Any]]


@dataclass(frozen=True)
class Effect:
    """A change to the outside world. Without a key and a gate there is no effect."""

    key: str
    gate: Callable[[], Awaitable[Verdict]]
    apply: Callable[[], Awaitable[None]]

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError('an effect needs a stable key')


@dataclass(frozen=True)
class Workflow:
    name: str
    steps: Sequence[Step]
    effects: Callable[[Mapping[str, Any]], Sequence[Effect]]


@dataclass(frozen=True)
class Budget:
    attempts: int = 3
    """How many runs of one job may execute steps."""
    seconds: float = 600
    """Wall time of one run."""


@dataclass
class Outcome:
    verdict: Verdict = Verdict.PASS
    results: dict[str, Any] = field(default_factory=dict)
    applied: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    def unknown(self, reason: str) -> None:
        self.verdict = Verdict.UNKNOWN
        self.reasons.append(reason)


class Journal:
    """What has been done, in SQLite, so that running a job again is safe."""

    def __init__(self, path: Path | str) -> None:
        if path != ':memory:':
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, isolation_level=None, timeout=30)
        self._db.executescript(
            'CREATE TABLE IF NOT EXISTS steps (job TEXT, name TEXT, result TEXT, PRIMARY KEY (job, name));'
            'CREATE TABLE IF NOT EXISTS effects (key TEXT PRIMARY KEY, done INTEGER NOT NULL);'
            'CREATE TABLE IF NOT EXISTS counters (key TEXT PRIMARY KEY, value TEXT NOT NULL);'
        )

    def load_step(self, job: str, name: str) -> tuple[bool, Any]:
        row = self._db.execute('SELECT result FROM steps WHERE job = ? AND name = ?', (job, name)).fetchone()
        return (False, None) if row is None else (True, json.loads(row[0]))

    def save_step(self, job: str, name: str, result: Any) -> None:
        self._db.execute('INSERT OR REPLACE INTO steps VALUES (?, ?, ?)', (job, name, json.dumps(result)))

    def effect_done(self, key: str) -> bool | None:
        """None if never claimed, False if claimed and not finished, True if finished."""
        row = self._db.execute('SELECT done FROM effects WHERE key = ?', (key,)).fetchone()
        return None if row is None else bool(row[0])

    def claim(self, key: str) -> bool:
        """Record the intent to apply an effect. Only one caller sharing this file gets True."""
        return self._db.execute('INSERT OR IGNORE INTO effects VALUES (?, 0)', (key,)).rowcount == 1

    def finish(self, key: str) -> None:
        self._db.execute('UPDATE effects SET done = 1 WHERE key = ?', (key,))

    def counter(self, key: str) -> str | None:
        row = self._db.execute('SELECT value FROM counters WHERE key = ?', (key,)).fetchone()
        return None if row is None else row[0]

    def set_counter(self, key: str, value: str) -> None:
        self._db.execute('INSERT OR REPLACE INTO counters VALUES (?, ?)', (key, value))


async def run(workflow: Workflow, job: str, journal: Journal, budget: Budget = Budget()) -> Outcome:
    """Run one job. Anything that cannot be established makes the outcome `unknown`."""
    outcome = Outcome()
    try:
        async with asyncio.timeout(budget.seconds):
            if await _steps(workflow, f'{workflow.name}:{job}', journal, budget, outcome):
                for effect in workflow.effects(outcome.results):
                    await _apply(workflow.name, effect, journal, outcome)
    except Exception as error:  # the one place where a failure becomes `unknown`
        outcome.unknown(f'{type(error).__name__}: {error}')
    return outcome


async def _steps(workflow: Workflow, job: str, journal: Journal, budget: Budget, outcome: Outcome) -> bool:
    counted = False
    for step in workflow.steps:
        found, result = journal.load_step(job, step.name)
        if not found:
            if not counted:
                used = int(journal.counter(f'attempts:{job}') or 0)
                if used >= budget.attempts:
                    outcome.unknown(f'attempt budget of {budget.attempts} used up')
                    return False
                journal.set_counter(f'attempts:{job}', str(used + 1))
                counted = True
            result = await step.run(outcome.results)
            if isinstance(result, Unsettled):
                result = result.value
                outcome.unknown(f'step {step.name} is not settled')
            else:
                journal.save_step(job, step.name, result)
        outcome.results[step.name] = result
    return True


async def _apply(namespace: str, effect: Effect, journal: Journal, outcome: Outcome) -> None:
    key = f'{namespace}:{effect.key}'
    done = journal.effect_done(key)
    if done:
        return
    if done is False:
        outcome.unknown(f'effect {effect.key} was interrupted earlier and is not repeated')
        return
    verdict = await effect.gate()
    if verdict is Verdict.UNKNOWN:
        outcome.unknown(f'gate of effect {effect.key} is unknown')
    if verdict is not Verdict.PASS or not journal.claim(key):
        return
    await effect.apply()
    journal.finish(key)
    outcome.applied.append(effect.key)
