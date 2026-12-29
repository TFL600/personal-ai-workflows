#!/usr/bin/env python3
"""A daily nudge in a WhatsApp chat of your own, with a tally. No AI runs here.

Claude wrote this script once. After that it needs no judgement, so no agent run and no tokens.
I use it for flossing.

- Sends one message a day through Beeper Desktop (https://www.beeper.com), which must be open.
- React to it (👍) when done. The next message shows this week's score and your streak.
- Reply "stop" to pause it for the off period.
- Runs in rounds, by default a week on and two weeks off, so it does not become wallpaper.

    python3 daily_reminder.py --dry-run   # show today's message, send nothing
    python3 daily_reminder.py             # what the timer runs, sends at most once a day

Settings live in config.json next to this file, see config.example.json. Use a chat with only
you in it: whatever chat you name here gets the messages, without asking.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATE = HERE / "state.json"
DRY = "--dry-run" in sys.argv
MCP = os.environ.get("BEEPER_MCP", "http://127.0.0.1:23373/v0/mcp")


def token():
    """BEEPER_TOKEN, or the one Claude Code already has for a server called "beeper"."""
    if os.environ.get("BEEPER_TOKEN"):
        return os.environ["BEEPER_TOKEN"]
    try:
        conf = json.loads((Path.home() / ".claude.json").read_text())
        return conf["mcpServers"]["beeper"]["headers"]["Authorization"].removeprefix("Bearer ").strip()
    except (OSError, KeyError, ValueError):
        sys.exit("FAIL no Beeper token: set BEEPER_TOKEN (Beeper, Settings, Integrations)")


def call(tool, args):
    body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}}
    req = urllib.request.Request(MCP, json.dumps(body).encode(), {
        "Authorization": "Bearer " + token(), "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    try:
        raw = urllib.request.urlopen(req, timeout=60).read().decode()
    except OSError as e:
        sys.exit(f"FAIL Beeper not reachable, nothing sent: {e}")
    for line in raw.splitlines():
        if line.startswith("data: "):
            raw = line[6:]
    d = json.loads(raw)
    if "error" in d or d.get("result", {}).get("isError"):
        sys.exit(f"FAIL {tool}: {raw[:300]}")
    return "\n".join(c.get("text", "") for c in d["result"].get("content", []))


def messages(chat):
    return json.loads(call("list_messages", {"chatID": chat})).get("items", [])


def main():
    conf = json.loads((HERE / "config.json").read_text())
    chat, text = conf["chatID"], conf["text"]
    on, off = conf.get("daysOn", 7), conf.get("daysOff", 14)
    today = dt.date.today()
    s = json.loads(STATE.read_text()) if STATE.exists() else {"phase": "on", "since": today.isoformat(), "sent": []}
    if s.get("lastRun") == today.isoformat() and not DRY:
        return print("ok already ran today")
    if dt.datetime.now().hour < conf.get("notBeforeHour", 0) and not DRY:
        return print("ok woke up after a missed evening, nothing sent")

    items = messages(chat)
    by_id = {m["id"]: m for m in items}
    for h in s["sent"]:
        if by_id.get(h["id"], {}).get("reactions"):
            h["done"] = True

    days = (today - dt.date.fromisoformat(s["since"])).days
    asked = {h["id"] for h in s["sent"] if h["date"] >= s["since"]}
    stop = any(m.get("linkedMessageID") in asked and "stop" in (m.get("text") or "").lower()
               and not (m.get("text") or "").startswith("🤖") for m in items)
    if s["phase"] == "on" and (stop or days >= on):
        s.update(phase="off", since=today.isoformat())
        days = 0
    if s["phase"] == "off" and not stop and days >= off:
        s.update(phase="on", since=today.isoformat())

    if s["phase"] == "on":
        week = [h for h in s["sent"] if h["date"] >= s["since"]] or s["sent"][-on:]
        streak = next((i for i, h in enumerate(reversed(s["sent"])) if not h["done"]), len(s["sent"]))
        lines = ["🤖 " + text]
        if week:
            lines.append(f"Last {len(week)}: {sum(h['done'] for h in week)} done" + (f", streak {streak}" if streak > 1 else ""))
        lines.append('(👍 when done. Reply "stop" to pause.)')
        if DRY:
            return print("\n".join(lines))
        call("send_message", {"chatID": chat, "text": "\n".join(lines)})
        mine = [m for m in messages(chat) if text in (m.get("text") or "") and m["id"] not in by_id]
        if not mine:
            sys.exit("FAIL send not confirmed")
        s["sent"] = (s["sent"] + [{"date": today.isoformat(), "id": mine[0]["id"], "done": False}])[-60:]
        # Your own messages never notify you. A chat reminder one minute from now does.
        call("set_chat_reminder", {"chatID": chat, "reminder": {"remindAtMs": int(dt.datetime.now().timestamp() * 1000) + 60000}})
        out = "ok sent"
    else:
        out = f"ok pause, back on {dt.date.fromisoformat(s['since']) + dt.timedelta(days=off)}"
    if not DRY:
        s["lastRun"] = today.isoformat()
        STATE.write_text(json.dumps(s, indent=1))
    print(out)


if __name__ == "__main__":
    main()
