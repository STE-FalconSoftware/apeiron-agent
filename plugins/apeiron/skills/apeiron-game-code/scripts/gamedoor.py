#!/usr/bin/env python3
"""usage: gamedoor.py [--port N] [--server] [--web TOKEN [--bridge PATH]] (list | call <op> [json-args] | shot <out.png> | script <file.json>) — talk to a RUNNING game's or dedicated server's agent door without an MCP client.

The door must be open: export the game with the door (`ngine export --agent-door=observe|drive`) and
start the bundle with its `run.bat` / `run.sh`, which sets NGINE_AGENT_DOOR (port 8792; a dedicated
server's is 8793, pass --server). The per-run token is read from
<user config dir>/gamedoor.<port>.token, the same file `ngine mcp connect --game` reads.

A WEB build exported with the door (opened with `?agent_door=drive`) has no socket: the tab dials a
local bridge. Pass `--web <token>` with the token the tab prints in the browser console and the
in-game console (`~`). This script starts `ngine-mcp-bridge --serve 127.0.0.1:8792 --pair <token>`
using the installed bridge or the path supplied by `--bridge <path>`. Messages stay between the
local bridge and the game tab. Chrome asks for local network access. Use the native build with Safari.

  list                      the ops this door serves at its tier
  call game.players         one op (args as a JSON object, default {})
  call input.action '{"action":"Move","value":[0,1]}'
  shot shots/out.png        `game.screenshot {path}`: the GAME writes the PNG under the one screenshot
                            path rule (relative = under the project's captures folder, for a shipped
                            game <Saved>/Captures; absolute only inside the project / workspace /
                            captures folder, else refused naming them) and the reply names the full
                            path. --web: a browser has no disk, so this script writes the inline image
                            to that path itself
  script steps.json         [{"op": "...", "args": {...}, "sleep": 0.5}, ...] in order; prints each result
  script walk.ngtest        a GT3 scenario's `steps` ops, in order (its asserts run in-process:
                            qa.run_tests, `ngine-test`, or a dev player with NGINE_SCENARIO=<file>)

The ops are the ONE game-door vocabulary PIE (`game.door`), a dev player and a dedicated server
all serve — `list` shows what this host offers at its tier.

Exit code 0 = every call ok, 1 = a call returned isError / a JSON-RPC error, 2 = could not connect.
"""
import base64
import json
import os
import socket
import subprocess
import sys
import time

# Door replies carry `—`, `→`, `…`: on a Windows console or pipe (cp1252) a plain print raises
# UnicodeEncodeError mid-reply, so a call that succeeded exits 1 with a traceback (seen on `list`).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def token_path(port):
    for d in (os.environ.get("NGINE_CONFIG_DIR"), os.path.join(os.environ.get("APPDATA", ""), "Ngine"),
              os.path.expanduser("~/.config/ngine"), os.path.expanduser("~/Library/Application Support/Ngine")):
        if d:
            p = os.path.join(d, f"gamedoor.{port}.token")
            if os.path.isfile(p):
                return p
    return None


class Door:
    def __init__(self, port):
        p = token_path(port)
        if not p:
            raise SystemExit(f"no gamedoor.{port}.token found — is the game running with NGINE_AGENT_DOOR set?")
        self.token = open(p).read().strip()
        try:
            self.sock = socket.create_connection(("127.0.0.1", port), timeout=30)
        except OSError as e:
            print(f"cannot connect to 127.0.0.1:{port}: {e}", file=sys.stderr)
            sys.exit(2)
        self.f = self.sock.makefile("rw", encoding="utf-8", newline="\n")
        self.n = 0
        init = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                       "clientInfo": {"name": "gamedoor.py", "version": "1"}, "token": self.token})
        self.info = init.get("result", init)

    def rpc(self, method, params):
        self.n += 1
        self.f.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n")
        self.f.flush()
        line = self.f.readline()
        if not line:
            raise SystemExit("the door closed the connection")
        return json.loads(line)

    def call(self, op, args=None):
        return self.rpc("tools/call", {"name": op, "arguments": args or {}})


class WebDoor(Door):
    """The same door in a browser tab, reached through a local `ngine-mcp-bridge --serve` this script starts:
    the tab dials it (a tab cannot listen) and proves the page-load token as its pairing code."""

    def __init__(self, token, port, bridge):
        try:
            self.proc = subprocess.Popen(
                [bridge, "--serve", f"127.0.0.1:{port}", "--pair", token],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
            )
        except OSError as e:
            print(f"cannot start {bridge}: {e} (pass --bridge <path to ngine-mcp-bridge>)", file=sys.stderr)
            sys.exit(2)
        self.n = 0
        print(f"waiting for the tab to dial ws://127.0.0.1:{port} (keep it in front; Chrome may ask to allow local network access)", file=sys.stderr)
        init = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                       "clientInfo": {"name": "gamedoor.py", "version": "1"}})
        self.info = init.get("result", init)

    def rpc(self, method, params):
        self.n += 1
        self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            print("the bridge exited (see its message above)", file=sys.stderr)
            sys.exit(2)
        return json.loads(line)


def is_advisory(block):
    """Whether a tool-result content block is an ADVISORY (marked `_meta: {"<ns>/advisory": kind}`)
    rather than the op's payload: a reader that parses the payload skips it."""
    meta = block.get("_meta") if isinstance(block, dict) else None
    return isinstance(meta, dict) and any(k.endswith("/advisory") for k in meta)


def show(resp):
    """Print one tools/call response; return True when it was ok."""
    if "error" in resp:
        print("RPC ERROR:", resp["error"])
        return False
    res = resp["result"]
    bad = res.get("isError")
    for c in res.get("content", []):
        if is_advisory(c):
            print(f"[advisory] {c.get('text', '')}", file=sys.stderr)
        elif c["type"] == "text":
            print(c["text"])
        elif c["type"] == "image":
            print(f"<image {c['mimeType']} {len(c['data'])} b64 chars>")
    return not bad


def main():
    a = sys.argv[1:]
    port = 8792
    if "--server" in a:
        a.remove("--server")
        port = 8793
    if "--port" in a:
        i = a.index("--port")
        port = int(a[i + 1])
        del a[i:i + 2]
    web = None
    bridge = "ngine-mcp-bridge"
    if "--web" in a:
        i = a.index("--web")
        web = a[i + 1]
        del a[i:i + 2]
    if "--bridge" in a:
        i = a.index("--bridge")
        bridge = a[i + 1]
        del a[i:i + 2]
    if not a:
        print(__doc__)
        return 0
    d = WebDoor(web, port, bridge) if web else Door(port)
    cmd = a[0]
    if cmd == "list":
        for t in d.rpc("tools/list", {})["result"]["tools"]:
            print(f"{t['name']:<18} {t['description']}")
        return 0
    if cmd == "call":
        return 0 if show(d.call(a[1], json.loads(a[2]) if len(a) > 2 else {})) else 1
    if cmd == "shot":
        path = a[1].replace("\\", "/")
        res = d.call("game.screenshot", {} if web else {"path": path})["result"]
        for c in res["content"]:
            if c["type"] == "image":
                if web:
                    open(a[1], "wb").write(base64.b64decode(c["data"]))
                    print("wrote", a[1], "(the browser has no disk: written by this script)")
            else:
                print(c["text"])
        return 1 if res.get("isError") else 0
    if cmd == "script":
        ok = True
        doc = json.load(open(a[1]))
        steps = [s for s in doc.get("steps", []) if "op" in s] if isinstance(doc, dict) else doc
        for step in steps:
            print(f"> {step['op']} {json.dumps(step.get('args', {}))}")
            # A scenario row may expect a refusal (`expect_error`): then a refusal is the pass.
            ok &= show(d.call(step["op"], step.get("args"))) != bool(step.get("expect_error"))
            time.sleep(step.get("sleep", 0))
        return 0 if ok else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
