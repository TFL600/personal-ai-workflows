#!/usr/bin/env python3
"""queue-gate.py: start a Claude run only when the calendar queue has a new message.

An hourly agent session that finds an empty queue still pays for its whole startup. This
script does the looking (no tokens) and starts `claude -p` only when there is work.

    queue-gate.py            # what the hourly timer runs
    queue-gate.py --dry-run  # say what it would do, start nothing

Settings, as environment variables:

    QUEUE_FETCH    required. A shell command that prints the newest messages of the queue
                   chat as JSON: {"items": [{"id", "timestamp", "text", ...}]}, timestamps
                   in ISO 8601 with an offset or Z. A curl call to your messaging bridge.
    DECIDE_FETCH   optional. The same for the chat your questions go to. Only messages that
                   reply to one of the queue's own questions count (`linkedMessageID` points
                   at a message starting with the prefix below).
    QUEUE_VAULT    folder the run works in (default: current directory)
    QUEUE_CURSOR   file holding the timestamp of the last processed message, relative to
                   the vault (default: .claude/state/calendar-queue-cursor)
    QUEUE_HOURS    first and last hour to run, local time (default: 8-22)
    CLAUDE_BIN     default: claude

Rules it keeps:
- At most one run per new message. A run that fails is not retried every hour: the daily
  run picks the message up, because the cursor has not moved.
- One run at a time (a lock file, considered stale after 30 minutes).
- Messages starting with a robot emoji are the pipeline's own, and reactions are not messages.
- It never sends anything itself, and never launches the messaging app.

`claude -p` uses the CLI's own login, which is separate from the desktop app's. If it lapses,
every run logs FAIL, so have something look at the log (.claude/state/queue-gate.log).
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

VAULT = Path(os.environ.get("QUEUE_VAULT", ".")).expanduser().resolve()
STATE = VAULT / ".claude" / "state"
CURSOR = VAULT / os.environ.get("QUEUE_CURSOR", ".claude/state/calendar-queue-cursor")
SEEN = STATE / "queue-gate.json"
LOCK = STATE / "queue-gate.lock"
LOG = STATE / "queue-gate.log"
CLAUDE = os.environ.get("CLAUDE_BIN", "claude")
OWN = "🤖"          # every message this pipeline sends starts with it
QUESTION = "🤖📅"   # and its questions with this
DRY = "--dry-run" in sys.argv

PROMPT = """Hourly run of the calendar queue, started because a new message is waiting. \
Unattended: nobody can answer questions. Read the forward-to-calendar skill and carry out its \
run for the chat source only. Skip email and wallet links, which the daily run does. If no \
calendar tools are available, change nothing, leave the cursor alone and send nothing. \
End with exactly one line: OK <what was created or changed> or FAIL <why>."""


def say(msg):
    print(msg)
    if not DRY:
        with LOG.open("a") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")


def when(s):
    return dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))


def fetch(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120)
    if DRY and r.returncode:
        print("fetch failed:", r.stderr.strip()[-300:])
    return json.loads(r.stdout)["items"]


def text(m):
    # some bridges wrap a message in HTML, which would hide the leading robot emoji
    return re.sub(r"^(\s*<[^>]+>)+", "", m.get("text") or "").strip()


def main():
    STATE.mkdir(parents=True, exist_ok=True)
    first, last = map(int, os.environ.get("QUEUE_HOURS", "8-22").split("-"))
    if not DRY and not first <= dt.datetime.now().hour <= last:
        return
    if "QUEUE_FETCH" not in os.environ:
        sys.exit("set QUEUE_FETCH, see the top of this file")
    if LOCK.exists():
        if time.time() - LOCK.stat().st_mtime < 1800:
            return say("ok skipped, previous run still going")
        LOCK.unlink()  # stale: a run died without cleaning up
    if not CURSOR.exists():
        return say("ok skipped, no cursor yet: run the skill once by hand first")
    try:
        queue = fetch(os.environ["QUEUE_FETCH"])
        decide = fetch(os.environ["DECIDE_FETCH"]) if os.environ.get("DECIDE_FETCH") else []
    except (json.JSONDecodeError, KeyError, TypeError, subprocess.TimeoutExpired) as e:
        return say(f"ok skipped, messages not readable (messaging app closed?): {type(e).__name__}")

    floor = when(CURSOR.read_text())
    if SEEN.exists():
        floor = max(floor, when(json.loads(SEEN.read_text())["lastTriggered"]))

    def fresh(m):
        return when(m["timestamp"]) > floor and not text(m).startswith(OWN) and m.get("type") != "REACTION"

    asked = {m["id"] for m in decide if text(m).startswith(QUESTION)}
    new = [m for m in queue if fresh(m)]
    new += [m for m in decide if fresh(m) and m.get("linkedMessageID") in asked]
    if not new:
        return say("ok nothing new")
    newest = max((m["timestamp"] for m in new), key=when)
    if DRY:
        return say(f"would start a run for {len(new)} new message(s), newest {newest}")

    SEEN.write_text(json.dumps({"lastTriggered": newest}))
    say(f"started a run for {len(new)} new message(s), newest {newest}")
    LOCK.touch()
    try:
        r = subprocess.run([CLAUDE, "-p", PROMPT, "--permission-mode", "auto"],
                           cwd=VAULT, capture_output=True, text=True, timeout=1500)
        lines = (r.stdout + r.stderr).strip().splitlines()
        end = lines[-1] if lines else "no output"
        say(f"run {end[:200]}" if r.returncode == 0 and end.startswith("OK") else f"FAIL {end[:200]}")
    except subprocess.TimeoutExpired:
        say("FAIL run timed out after 25 minutes")
    except FileNotFoundError:
        say(f"FAIL {CLAUDE} not found: set CLAUDE_BIN to its full path")
    finally:
        LOCK.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
