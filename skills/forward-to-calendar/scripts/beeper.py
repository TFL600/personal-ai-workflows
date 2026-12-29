#!/usr/bin/env python3
"""beeper.py: call Beeper Desktop's MCP server over plain HTTP, without an agent.

    beeper.py up                    # start Beeper if needed, wait until it answers
    beeper.py tools                 # list the tools it offers
    beeper.py call <tool> '<json>'  # call one tool

Example, and what queue-gate.py needs in QUEUE_FETCH:

    beeper.py call list_messages '{"chatID": "<chat ID>"}'

The access token is read from the environment variable BEEPER_TOKEN, or from the "beeper"
server in ~/.claude.json, where Claude Code keeps it. It is never printed. Only `up` starts
the app, so an hourly check stays quiet when Beeper is closed. macOS only for that part.
"""
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = os.environ.get("BEEPER_API", "http://127.0.0.1:23373")


def token():
    if os.environ.get("BEEPER_TOKEN"):
        return os.environ["BEEPER_TOKEN"]
    try:
        servers = json.loads((Path.home() / ".claude.json").read_text())["mcpServers"]
        return servers["beeper"]["headers"]["Authorization"].removeprefix("Bearer ").strip()
    except (OSError, KeyError, ValueError):
        sys.exit("no Beeper token: set BEEPER_TOKEN, or add Beeper to Claude Code with a token, see Connect WhatsApp in SETUP.md")


def request(path, body=None):
    head = {"Authorization": "Bearer " + token(), "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"}
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(urllib.request.Request(API + path, data, head), timeout=60) as r:
        return r.read().decode()


def rpc(method, params):
    try:
        raw = request("/v0/mcp", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    except (urllib.error.URLError, OSError) as e:
        sys.exit(f"Beeper does not answer: {e}")
    for line in raw.splitlines():  # the reply may arrive as an event stream
        if line.startswith("data: "):
            raw = line[6:]
    reply = json.loads(raw)
    if "error" in reply:
        sys.exit("error: " + json.dumps(reply["error"]))
    return reply.get("result", {})


def up():
    for i in range(40):
        try:
            request("/v1/chats?limit=1")
            return print("ready")
        except urllib.error.HTTPError as e:
            if i > 10 and e.code == 401:
                sys.exit("Beeper runs but refuses the token")
        except OSError:
            if i == 0:
                subprocess.run(["open", "-g", "-j", "-a", "Beeper Desktop"])
        time.sleep(3)
    sys.exit("Beeper did not come up")


def main():
    args = sys.argv[1:]
    if args == ["up"]:
        up()
    elif args == ["tools"]:
        print("\n".join(t["name"] for t in rpc("tools/list", {}).get("tools", [])))
    elif len(args) in (2, 3) and args[0] == "call":
        result = rpc("tools/call", {"name": args[1], "arguments": json.loads(args[2]) if len(args) == 3 else {}})
        print("\n".join(c.get("text", "") for c in result.get("content", [])))
        if result.get("isError"):
            sys.exit(1)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
