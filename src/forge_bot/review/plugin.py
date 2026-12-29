"""`review` as a Pax plugin: the runner takes its workflow, Pax takes its tool."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic_ai import RunContext
from pydantic_ai.capabilities import AgentCapability, Capability
from pydantic_ai.models import Model
from pydantic_ai_pax.plugins import Plugin

from forge_bot import core
from forge_bot.forge import Forge, MemoryForge
from forge_bot.review.git import Snapshot
from forge_bot.review.workflow import review


class ReviewPlugin(Plugin):
    def workflow(
        self,
        repo: Path,
        base: str,
        head: str,
        model: Model | str,
        forge: Forge,
        journal: core.Journal,
        max_tokens: int | None = None,
    ) -> tuple[core.Workflow, str]:
        """The workflow and the job it works on. Must not use `self.host`: the runner has none."""
        snapshot = Snapshot.pin(repo, base, head)
        return review(snapshot, model, forge, journal, max_tokens), f'{snapshot.base}..{snapshot.head}'

    def get_capabilities(self) -> Sequence[AgentCapability[None]]:
        async def review_changes(ctx: RunContext[Any], base: str, head: str = 'HEAD') -> dict[str, Any]:
            """Review the commits from `base` to `head` of the current repository and return verified findings."""
            forge, journal = MemoryForge(), core.Journal(':memory:')  # interactive use posts nothing
            workflow, job = self.workflow(Path.cwd(), base, head, ctx.model, forge, journal)
            outcome = await core.run(workflow, job, journal)
            return {'verdict': outcome.verdict.value, 'reasons': outcome.reasons, 'comments': forge.comments}

        return (Capability(tools=[review_changes]),)
