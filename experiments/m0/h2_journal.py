"""H2 journal: can the Harness step store back a job of plain function steps? Run with `python -I`."""

import asyncio
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from pydantic_ai_harness.step_persistence import SqliteStepStore, ToolEffectRecord


async def effect(store: SqliteStepStore, outbox: Path, key: str, crash: bool) -> None:
    """Act once per key, recording the intent first. The store's run and tool call ids hold job and key."""
    prior = await store.get_tool_effect(run_id='job-1', tool_call_id=key)
    if prior is not None:
        verdict = 'skip (done)' if prior.status == 'completed' else 'unknown (interrupted), not repeated'
        print(f'  {key}: {verdict}')
        return
    record = ToolEffectRecord(run_id='job-1', tool_call_id=key, tool_name='post', status='started')
    await store.record_tool_effect(record)
    if crash:
        sys.stdout.flush()
        os._exit(9)  # killed between the intent and the act
    with outbox.open('a') as f:
        f.write(key + '\n')
    record.status, record.ended_at = 'completed', datetime.now(UTC)
    await store.record_tool_effect(record)
    print(f'  {key}: posted')


async def job(root: Path, crash: bool) -> None:
    store = SqliteStepStore(database=root / 'journal.db')
    await effect(store, root / 'outbox', 'comment:a', crash=False)
    await effect(store, root / 'outbox', 'comment:b', crash=crash)
    await effect(store, root / 'outbox', 'comment:c', crash=False)


if len(sys.argv) > 1:
    asyncio.run(job(Path(sys.argv[1]), crash=sys.argv[2] == 'crash'))
else:
    root = Path(tempfile.mkdtemp())
    for mode in ('crash', 'rerun', 'rerun'):
        print(f'process ({mode}):', flush=True)
        code = subprocess.run([sys.executable, '-I', '-B', __file__, str(root), mode]).returncode
        print(f'  exit {code}')
    print('outbox:', (root / 'outbox').read_text().split())
