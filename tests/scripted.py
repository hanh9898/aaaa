"""A scripted model. It reports each shown line marked BUG, and refutes those that also say HARMLESS."""

import json
import os
import re

from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessagesTypeAdapter, ModelResponse, TextPart, ToolCallPart, ToolReturnPart
from pydantic_ai.models.function import AgentInfo, DeltaToolCall, FunctionModel


def _log(messages, info):
    if path := os.environ.get('SCRIPT_LOG'):
        record = {
            'instructions': info.instructions,
            'messages': json.loads(ModelMessagesTypeAdapter.dump_json(messages)),
            'environment': dict(os.environ),
        }
        with open(path, 'a') as log:
            log.write(json.dumps(record) + '\n')


def _answer(info, value):
    return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, value)])


def _script(messages, info: AgentInfo):
    _log(messages, info)
    instructions = info.instructions or ''
    prompt = str(messages[0].parts[-1].content)
    if instructions.startswith('You review'):
        found, path = [], None
        for row in prompt.split('\n'):
            if row.startswith('### '):
                path = row[4:]
            elif (match := re.match(r' *(\d+) .*BUG', row)) and path:
                line = int(match[1])
                found.append({'path': path, 'line': line, 'title': f'bug {line}', 'body': row.split(' ', 1)[1]})
        if found:  # one report that is outside the diff
            found.append({'path': found[0]['path'], 'line': 999, 'title': 'elsewhere', 'body': 'x'})
        return _answer(info, {'response': found})
    if instructions.startswith('You check'):
        if os.environ.get('SCRIPT_VERIFY') == 'crash':
            raise RuntimeError('verifier down')
        return _answer(info, {'confirmed': 'HARMLESS' not in prompt.split('Diff:')[0], 'reason': 'scripted'})
    # The host agent, under Pax: call the review tool once, then repeat what it returned.
    returns = [p for m in messages for p in m.parts if isinstance(p, ToolReturnPart)]
    if returns:
        return ModelResponse(parts=[TextPart(json.dumps(returns[0].content))])
    return ModelResponse(parts=[ToolCallPart('review_changes', {'base': 'HEAD~1'})])


async def _stream(messages, info):  # Pax streams its requests
    part = _script(messages, info).parts[0]
    if isinstance(part, TextPart):
        yield part.content
    else:
        yield {0: DeltaToolCall(part.tool_name, json.dumps(part.args), tool_call_id=part.tool_call_id)}


model = FunctionModel(_script, stream_function=_stream)
host = Agent(model)
