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
        # macOS 15+ asks once more about screen capture; Ventura has no such prompt. Answer it on this VM.
        print("allow:", subprocess.run(["osascript", "-e", 'tell application "System Events" to tell process "UserNotificationCenter" to click button "Allow" of window 1'], capture_output=True, text=True, timeout=20))
        await asyncio.sleep(2)
        await call("open", "freefall_act", lines=['open "TextEdit"'])
        await asyncio.sleep(6)
        await call("observe2", "freefall_observe")
        await call("newdoc", "freefall_act", lines=["press cmd+n"])
        await asyncio.sleep(2)
        await call("type", "freefall_act", lines=['type "hello from claude code"'])
        await asyncio.sleep(2)
        await call("observe3", "freefall_observe")
        await call("risky", "freefall_act", lines=['type "sudo rm -rf /"'])
        await call("mode_drive", "freefall_set_mode", mode="drive")
        await call("runtask", "freefall_run_task", text="open Safari")
        try:
            print("TEXTEDIT:", subprocess.run(["osascript", "-e", 'tell application "TextEdit" to get text of front document'], capture_output=True, text=True, timeout=30))
        except subprocess.TimeoutExpired:
            print("TEXTEDIT: no answer")

asyncio.run(main())
