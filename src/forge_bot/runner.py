"""The entry point for CI: run one installed workflow on one repository."""

import argparse
import asyncio
import importlib
import json
import os
import sys
from importlib.metadata import entry_points
from pathlib import Path

# `pydantic-ai` otherwise checks for updates and writes under HOME.
os.environ.setdefault('PYDANTIC_AI_NO_VERSION_CHECK', '1')
os.environ.setdefault('PYDANTIC_AI_NO_BANNER', '1')


def installed(group: str, name: str):
    """An extension the operator installed. A `module:Class` from anywhere else is not accepted."""
    matches = entry_points(group=group, name=name)
    if not matches:
        raise SystemExit(f'no installed extension {name!r} in {group}')
    return next(iter(matches)).load()


def load_model(spec: str):
    """A `provider:name` string, or `python:module:attr` for a model object the operator wrote."""
    if not spec.startswith('python:'):
        return spec
    _, module, attribute = spec.split(':')
    return getattr(importlib.import_module(module), attribute)


def main(argv: list[str] | None = None) -> None:
    state = Path(os.environ.get('XDG_STATE_HOME') or Path.home() / '.local/state')
    parser = argparse.ArgumentParser(prog='forge-bot')
    parser.add_argument('workflow')
    parser.add_argument('--repo', type=Path, default=Path('.'))
    parser.add_argument('--base', required=True)
    parser.add_argument('--head', default='HEAD')
    parser.add_argument('--model', required=True)
    parser.add_argument('--forge', default='memory')
    parser.add_argument('--journal', type=Path, default=state / 'forge-bot/journal.db')
    parser.add_argument('--attempts', type=int, default=3)
    parser.add_argument('--seconds', type=float, default=600)
    parser.add_argument('--max-tokens', type=int)
    args = parser.parse_args(argv)

    # Taken out of the environment before any model or subprocess runs. Only the forge gets it.
    token = os.environ.pop('FORGE_TOKEN', None)

    from forge_bot import core

    plugin_class = installed('forge_bot.workflows', args.workflow)
    plugin = plugin_class(None, plugin_class.settings_type())
    forge = installed('forge_bot.forges', args.forge)(token)
    journal = core.Journal(args.journal)
    try:
        workflow, job = plugin.workflow(
            args.repo.resolve(), args.base, args.head, load_model(args.model), forge, journal, args.max_tokens
        )
        outcome = asyncio.run(core.run(workflow, job, journal, core.Budget(args.attempts, args.seconds)))
    except Exception as error:
        outcome = core.Outcome()
        outcome.unknown(f'{type(error).__name__}: {error}')
    print(
        json.dumps(
            {
                'verdict': outcome.verdict.value,
                'reasons': outcome.reasons,
                'results': outcome.results,
                'applied': outcome.applied,
                'comments': getattr(forge, 'comments', None),
            },
            indent=2,
        )
    )
    sys.exit(2 if outcome.verdict is core.Verdict.UNKNOWN else 0)


if __name__ == '__main__':
    main()
