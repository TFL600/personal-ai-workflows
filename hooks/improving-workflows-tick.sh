#!/bin/bash
# improving-workflows-tick.sh (SessionStart): every Nth session, nudge to run
# the improving-workflows review. It only OFFERS. It never auto-runs and never
# derails the session. Counter in .claude/state (machine-local, gitignored).
#
# Arg 1: interval N (default 5). The improving-workflows skill resets the
# counter to 0 when it actually runs, so this counts sessions-since-last-review.

EVERY="${1:-5}"
PROJECT="$(cd "$(dirname "$0")/../.." && pwd)"
STATE_DIR="$PROJECT/.claude/state"
COUNTER="$STATE_DIR/improving-workflows.txt"
mkdir -p "$STATE_DIR"

n=0
[ -f "$COUNTER" ] && n="$(cat "$COUNTER" 2>/dev/null)"
case "$n" in ''|*[!0-9]*) n=0;; esac
n=$((n + 1))
echo "$n" > "$COUNTER"

[ $((n % EVERY)) -eq 0 ] || exit 0

MSG="It has been about $EVERY sessions since the last improving-workflows review ($n sessions counted). At a natural break in the current task, offer to run the improving-workflows skill (review recent Claude Code sessions and the work log for recurring manual work that could become a skill or automation). Do not derail what the user is doing, and do not run it unasked, just offer. If it runs, reset the counter: echo 0 > .claude/state/improving-workflows.txt"

cat <<EOF
{
  "hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": $(printf '%s' "$MSG" | jq -Rs .)
  }
}
EOF
