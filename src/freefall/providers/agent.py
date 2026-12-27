"""`agent:mcp`: Freefall with no model of its own.

An agent the user runs themselves (Claude Code, Codex, Cursor) does the
planning: it looks and acts through `freefall mcp`, and every line it sends
goes through the same safety gate and confirmations as a planned one. This
adapter only fills the planner's place, so a brain can start and serve that
agent with no API key. It never signs in to, reads or relays another tool's
account: the agent talks to its own company by itself.
"""

from __future__ import annotations

from typing import AsyncIterator, Sequence

from .base import Frame, Message, ProviderError, StreamTiming, ToolSpec

# Leads with what to do: the Mac app's overlay shows 40 characters.
ASK_THE_AGENT = (
    "Ask in your own agent (Claude Code). Freefall has no model of its own in this setup: "
    "that agent plans and works through Freefall's MCP server. "
    "To type tasks here instead, pick a model in Settings > Models."
)


class AgentProvider:
    supports_images = True
    supports_audio_in = False

    def __init__(self, model: str = ""):
        self.model = model or "mcp"
        self.name = f"agent:{self.model}"
        self.timing = StreamTiming()

    async def stream(
        self,
        messages: list[Message],
        *,
        images: Sequence[Frame] = (),
        tools: Sequence[ToolSpec] = (),
        max_tokens: int = 800,
    ) -> AsyncIterator[str]:
        raise ProviderError(ASK_THE_AGENT)
        yield ""  # makes this an async generator, like every other adapter


def create(model: str, config) -> AgentProvider:
    return AgentProvider(model)
