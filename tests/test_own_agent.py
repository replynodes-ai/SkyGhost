"""`agent:mcp`: the user's own agent (Claude Code) plans, Freefall needs no key.

The brain runs with no model key at all. Looking and acting over MCP work,
through the same gate, confirmations and mode rules; a task that would need
Freefall's own planner says where to ask instead.
"""

import asyncio
import json

import pytest
from mcp.shared.memory import create_connected_server_and_client_session
from test_firstrun import _clear_keys, _send, _session

from freefall.cli import build_parser, serve_notes
from freefall.config import Config
from freefall.mcp import INSTRUCTIONS, NOT_CONNECTED, Bridge, build
from freefall.providers.agent import ASK_THE_AGENT
from freefall.safety import egress


def keyless(monkeypatch):
    _clear_keys(monkeypatch)
    cfg = Config(provider="agent:mcp")
    notes = serve_notes(cfg)  # what `freefall serve` does with no key
    assert cfg.decider == "local"
    assert not any("tasks will fail" in n for n in notes)
    return cfg


async def next_command(ws):
    async with asyncio.timeout(5):
        while True:
            ev = json.loads(await ws.recv())
            if ev["type"] == "computer.commands":
                return ev["data"]["commands"][0]


def test_looks_and_acts_with_no_key(monkeypatch):
    cfg = keyless(monkeypatch)

    async def run():
        async with (
            _session(cfg, "background") as (ws, s),
            create_connected_server_and_client_session(build(s)) as c,
        ):
            seen = await c.call_tool("freefall_observe", {})
            assert not seen.isError and seen.content[1].mimeType == "image/jpeg"
            assert json.loads(seen.content[0].text)["mode"] == "background"
            act = asyncio.create_task(c.call_tool("freefall_act", {"lines": ['open "TextEdit"']}))
            cmd = await next_command(ws)
            await _send(ws, "computer.command.results", results=[dict(cmd_id=cmd["cmd_id"], at=1, ok=True, error="")])
            result = await act
            assert not result.isError and "(ok)" in result.content[0].text
            # Only the app's user can allow Drive, and the gate still refuses.
            refused = await c.call_tool("freefall_act", {"lines": ['type "sudo rm -rf /"']})
            assert "(ok)" not in refused.content[0].text

    asyncio.run(run())


def test_a_task_for_freefalls_own_planner_says_where_to_ask(monkeypatch):
    cfg = keyless(monkeypatch)

    async def run():
        async with (
            _session(cfg, "background") as (ws, s),
            create_connected_server_and_client_session(build(s)) as c,
        ):
            result = await c.call_tool("freefall_run_task", {"text": "open the pod bay doors"})
            assert result.isError and ASK_THE_AGENT in result.content[0].text
            await _send(ws, "input.text.append", text="open the pod bay doors")
            async with asyncio.timeout(5):
                while (ev := json.loads(await ws.recv()))["type"] != "error":
                    assert ev["type"] != "computer.commands", ev
            assert ev["data"] == {"code": "missing_key", "message": ASK_THE_AGENT}
            assert s.job is None

    asyncio.run(run())


def test_the_screen_is_never_called_local():
    # The agent sends what it sees to its own company: the app must name it.
    assert not egress.screen_stays_local(Config(provider="agent:mcp", decider="local"))


def test_app_only_never_captures_from_this_process(monkeypatch):
    monkeypatch.setattr("freefall.mcp.socket_path", lambda _: "/nonexistent/control.sock")
    monkeypatch.setattr("freefall.mcp.Session", lambda *_: pytest.fail("opened a local session"))

    async def run():
        for op, args in (("observe", {}), ("act", {"lines": ["click 1 1"]}), ("set_mode", {"mode": "background"})):
            with pytest.raises(ValueError, match="not connected"):
                await Bridge(app_only=True).call(op, **args)

    asyncio.run(run())
    assert "Ready" in NOT_CONNECTED
    assert build_parser().parse_args(["mcp", "--app"]).app
    assert not build_parser().parse_args(["mcp"]).app


def test_a_calling_agent_is_told_how_within_claude_codes_limit():
    async def run():
        server = build(Bridge())
        return server.instructions, await server.list_tools()

    instructions, tools = asyncio.run(run())
    assert instructions == INSTRUCTIONS
    assert len(INSTRUCTIONS.encode()) < 2048
    assert all(len(t.description.encode()) < 2048 for t in tools)
    act = next(t.description for t in tools if t.name == "freefall_act")
    for verb in ("open", "click", "scroll", "type", "press"):
        assert f"\n{verb} " in "\n".join(line.strip() for line in act.splitlines()), verb
