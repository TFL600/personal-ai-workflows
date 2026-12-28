#!/bin/bash
# session-start.sh (SessionStart): loads what a new session actually needs:
# what is still open, and the recent effects that left no commit.
#
# OPEN is loaded in full because it is small by construction and every line is
# live. The work log is loaded as a short tail only: it is a record, not state,
# and before 2026-08-31 this hook was injecting 10.6 KB of mostly closed
# history into every single session.
#
# Arg 1: log file, repo-relative (default WORKLOG.md).
# Arg 2: open-loops file, repo-relative (default OPEN.md, resolved next to the
# log file if not given).
#
# The tail is the newest part because new lines go at the bottom of the work log.

LOGFILE="${1:-WORKLOG.md}"
PROJECT="$(cd "$(dirname "$0")/../.." && pwd)"
LOG="$PROJECT/$LOGFILE"

if [ -n "$2" ]; then
  OPEN="$PROJECT/$2"
else
  OPEN="$(dirname "$LOG")/OPEN.md"
fi

OPEN_PART=""
[ -f "$OPEN" ] && OPEN_PART="$(cat "$OPEN")"

LOG_PART=""
[ -f "$LOG" ] && LOG_PART="$(tail -n 15 "$LOG")"

[ -z "$OPEN_PART" ] && [ -z "$LOG_PART" ] && exit 0

TEXT=""
[ -n "$OPEN_PART" ] && TEXT="$(printf 'Still open (from %s). Treat as current state, not history:\n\n%s\n\n' \
  "${2:-$(basename "$(dirname "$OPEN")")/OPEN.md}" "$OPEN_PART")"
[ -n "$LOG_PART" ] && TEXT="$(printf '%s\n\nRecent effects that left no commit (%s tail):\n\n%s' \
  "$TEXT" "$LOGFILE" "$LOG_PART")"

cat <<EOF
{
  "hookSpecificOutput": {
    "hookEventName": "SessionStart",
    "additionalContext": $(printf '%s' "$TEXT" | jq -Rs .)
  }
}
EOF
