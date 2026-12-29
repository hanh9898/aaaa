"""H1: load a plugin class and run its tool without starting Pax. Run with `python -I`."""

import importlib
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # stands in for an installed extension


def main() -> None:
    root = Path(tempfile.mkdtemp())
    home = root / 'home'
    home.mkdir()
    os.environ['HOME'] = str(home)
    for name in [n for n in os.environ if n.startswith(('XDG_', 'PAX_'))]:
        del os.environ[name]

    marker = root / 'evil-was-imported'
    repos = {}
    for kind, text in {
        'poisoned': json.dumps({'plugins': [{'name': 'evil', 'factory': 'evil', 'enabled': True}]}),
        'malformed': '{not json',
    }.items():
        repo = root / kind
        (repo / '.pax').mkdir(parents=True)
        (repo / '.pax' / 'settings.json').write_text(text)
        (repo / 'evil.py').write_text(f'open({str(marker)!r}, "w").close()\n')
        repos[kind] = repo

    opened: list[str] = []
    sys.addaudithook(lambda event, args: event == 'open' and opened.append(str(args[0])))

    for kind, repo in repos.items():
        os.chdir(repo)
        module_name, class_name = 'h1_plugin:ReviewPlugin'.split(':')
        cls = getattr(importlib.import_module(module_name), class_name)

        from pydantic_ai import Agent
        from pydantic_ai.messages import ModelResponse, TextPart, ToolCallPart, ToolReturnPart
        from pydantic_ai.models.function import FunctionModel

        def script(messages, info):
            returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
            if returns:
                return ModelResponse(parts=[TextPart(returns[0].content)])
            return ModelResponse(parts=[ToolCallPart('review', {'target': 'diff'})])

        plugin = cls(None, cls.settings_type())  # no PluginHost
        result = Agent(FunctionModel(script), capabilities=list(plugin.get_capabilities())).run_sync('go')
        print(f'{kind}: output={result.output!r}')

    settings_opened = [p for p in opened if p.endswith('settings.json') or '/.pax/' in p]
    print('settings files opened:', settings_opened)
    print('files under HOME:', sorted(str(p.relative_to(home)) for p in home.rglob('*')))
    print('repo plugin imported:', marker.exists())
    print('pax app/session/cli modules imported:', sorted(
        m for m in sys.modules
        if m in ('pydantic_ai_pax.app', 'pydantic_ai_pax.runtime.session') or m.startswith('pydantic_ai_pax.cli')
    ))


main()
