#!/bin/bash
# wait-for-lid.sh (UserPromptSubmit, macOS laptops): holds a scheduled run until the Mac is
# really awake.
#
# Why: with the lid closed on battery, macOS wakes for a few seconds every 15 minutes or so. A
# scheduled task can start in such a moment and then crawl for hours or days, with connector
# timeouts and half-done jobs. Here the run waits before its first model call, so waiting costs
# no tokens, and it starts as usual once the lid is open or the charger is in.
#
# A prompt you type yourself passes straight through: only "<scheduled-task name=..." waits.
# When several runs of one task pile up, only the newest goes ahead. The older ones are blocked,
# which ends them without a model call.
#
# The timeout in settings.json is 7 days on purpose: the default is far shorter, and on a
# timeout the prompt simply goes ahead.
#
# Test without closing the lid: LID_TEST=/path/to/file holds the run while that file contains
# "closed". LID_POLL sets the seconds between looks.
set -u
IN="$(cat)"
TASK="$(printf '%s' "$IN" | /usr/bin/python3 -c '
import json, re, sys
try: p = json.load(sys.stdin).get("prompt", "")
except Exception: p = ""
m = re.match(r"\s*<scheduled-task name=\"([\w.-]+)\"", p if isinstance(p, str) else "")
print(m.group(1) if m else "")' 2>/dev/null)"
[ -n "$TASK" ] || exit 0

STATE="$(cd "$(dirname "$0")/.." && pwd)/state/lid-wait"
LOG="$STATE/log.txt"
POLL="${LID_POLL:-20}"
mkdir -p "$STATE"
TICKET="$STATE/$TASK.ticket"
ME="$(date +%s)-$$"
printf '%s' "$ME" > "$TICKET"
say() { echo "$(date '+%F %T') $TASK $*" >> "$LOG"; }

held() { # 0 = the Mac is not really awake
  if [ -n "${LID_TEST:-}" ]; then grep -q closed "$LID_TEST" 2>/dev/null; return; fi
  pmset -g batt 2>/dev/null | head -1 | grep -q "Battery Power" || return 1
  ioreg -r -k AppleClamshellState -d 1 | grep -q '"AppleClamshellState" = Yes' && return 0
  # A short background wake has no Graphics capability, a real one has.
  local caps; caps="$(pmset -g systemstate 2>/dev/null | grep Capabilities)"
  [ -n "$caps" ] && ! echo "$caps" | grep -q Graphics
}

waited=0
while held; do
  [ $waited = 0 ] && { waited=1; T0=$(date +%s); say "waiting: lid closed on battery"; }
  sleep "$POLL"
  if [ "$(cat "$TICKET" 2>/dev/null)" != "$ME" ]; then break; fi
done

if [ "$(cat "$TICKET" 2>/dev/null)" != "$ME" ]; then
  say "dropped: a newer run of this task is waiting or running"
  echo '{"decision":"block","reason":"Skipped: the lid was closed on battery, and a newer run of this task has taken over."}'
  exit 0
fi
[ $waited = 1 ] && say "started after $(( ($(date +%s) - T0) / 60 )) min"
exit 0
