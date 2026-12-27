"""What Claude Code would do, by hand: start the installed app's `freefall mcp` over stdio and use it."""
import asyncio, base64, json, os, subprocess, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

PY = "/Applications/Freefall.app/Contents/Resources/brain/python/bin/python3"
OFFLINE = "offline" in sys.argv
EXTRA = [a for a in sys.argv[1:] if a != "offline"]

def show(name, r):
    for c in r.content:
        if c.type == "image":
            data = base64.b64decode(c.data)
            print(f"[{name}] image {c.mimeType} {len(data)} bytes")
            open(f"/tmp/{name}.jpg", "wb").write(data)
        else:
            print(f"[{name}] error={r.isError} {c.text[:1500]}")
    sys.stdout.flush()

def osa(*lines):
    args = [x for l in lines for x in ("-e", l)]
    try:
        r = subprocess.run(["osascript", *args], capture_output=True, text=True, timeout=15)
        return (r.stdout or r.stderr).strip()
    except subprocess.TimeoutExpired:
        return "no answer"

async def allow():
    """macOS 15+ asks once more about direct screen capture; Ventura has no such prompt. Answer it on this VM."""
    for _ in range(12):
        got = await asyncio.to_thread(osa, 'tell application "System Events" to tell process "UserNotificationCenter" to click button "Allow" of window 1')
        print("allow:", got[:160]); sys.stdout.flush()
        if got.startswith("button"):
            return
        await asyncio.sleep(2)

async def main():
    env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY")}
    p = StdioServerParameters(command=PY, args=["-I", "-B", "-m", "freefall.cli", "mcp", *EXTRA], env=env)
    async with stdio_client(p) as (r, w), ClientSession(r, w) as s:
        init = await s.initialize()
        print("server", init.serverInfo, "instructions", len(init.instructions or ""))
        print("tools", [t.name for t in (await s.list_tools()).tools])
        async def call(label, tool, **a):
            try:
                show(label, await asyncio.wait_for(s.call_tool(tool, a), 60))
            except Exception as e:
                print(f"[{label}] {type(e).__name__}: {e}")
        await call("observe1", "freefall_observe")
        if OFFLINE:
            return
        await allow()
        folder = os.path.expanduser("~/Downloads")
        print("before:", os.listdir(folder))
        await call("open", "freefall_act", lines=['open "Downloads"'])
        await asyncio.sleep(4)
        await call("observe2", "freefall_observe")
        await call("newfolder", "freefall_act", lines=["press cmd+shift+n"])
        await asyncio.sleep(3)
        await call("type", "freefall_act", lines=['type "made by my agent"', "press return"])
        await asyncio.sleep(3)
        await call("observe3", "freefall_observe")
        print("after:", os.listdir(folder))
        await call("risky", "freefall_act", lines=['type "sudo rm -rf /"'])
        await call("mode_drive", "freefall_set_mode", mode="drive")
        await call("runtask", "freefall_run_task", text="open Safari")
        await call("textedit", "freefall_act", lines=['open "TextEdit"'])
        for _ in range(6):
            await asyncio.sleep(5)
            print("TextEdit windows, read by System Events:", osa('tell application "System Events" to tell process "TextEdit" to count windows'))
        await call("type2", "freefall_act", lines=['type "hello from my agent"'])
        print("TEXTEDIT:", osa('tell application "System Events" to tell process "TextEdit" to get value of text area 1 of scroll area 1 of window 1'))

asyncio.run(main())
