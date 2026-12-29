"""A minimal workflow-bearing Pax plugin."""

from collections.abc import Sequence

from pydantic_ai.capabilities import AgentCapability, Capability
from pydantic_ai_pax.plugins import Plugin


def review(target: str) -> str:
    """Review a target."""
    return f'reviewed {target}'


class ReviewPlugin(Plugin):
    def get_capabilities(self) -> Sequence[AgentCapability[None]]:
        return (Capability(tools=[review]),)
