#!/bin/bash
# log-breadcrumb.sh (Stop): keeps the work log current.
#
# Fires when I finish a reply. If repo content changed since the last time this
# hook ran (ignoring the log files, hook scripts, and state), it asks me to add
# a short dated line to the work log, and (only if there was a non-obvious
# decision) one line to NARRATIVE.md. A hook can't write the log itself, but
# it can make me do it before stopping.
#
# Detection is git-based, not transcript-based: it unions the uncommitted
# worktree changes with everything committed since the last run. Scanning the
# transcript for Edit/Write tool calls used to miss whole turns, because in auto
# mode edits go through Bash (sed, python heredocs) and never appear as an Edit
# call at all. Changed 2026-08-25 after four commits in one session produced no
# breadcrumb.
#
# Arg 1: log file, repo-relative (default WORKLOG.md).
# Arg 2: narrative file, repo-relative (default NARRATIVE.md).

LOGFILE="${1:-WORKLOG.md}"
NARRFILE="${2:-NARRATIVE.md}"
OPENFILE="${3:-OPEN.md}"

# Fire at most once every EVERY substantive turns. Before 2026-08-31 this fired on every
# turn that touched a file, which on a long session meant a dozen prompts to
# rewrite the same growing line. The git marker is only advanced when we
# actually fire, so a throttled turn's changes are still covered by the next
# one rather than being dropped.
EVERY=3
INPUT="$(cat)"

# Don't re-fire on the reply to our own reminder.
ACTIVE="$(printf '%s' "$INPUT" | jq -r '.stop_hook_active // false')"
[ "$ACTIVE" = "true" ] && exit 0

PROJECT="$(cd "$(dirname "$0")/../.." && pwd)"
LOG="$PROJECT/$LOGFILE"
[ -f "$LOG" ] || exit 0

git -C "$PROJECT" rev-parse --git-dir >/dev/null 2>&1 || exit 0

# Marker: the commit this hook last looked at. Machine-local, gitignored.
STATE="$PROJECT/.claude/state/log-breadcrumb-head.txt"
mkdir -p "$(dirname "$STATE")"
CURRENT="$(git -C "$PROJECT" rev-parse HEAD 2>/dev/null)"
PREVIOUS="$(cat "$STATE" 2>/dev/null)"

# Everything touched since the last run: uncommitted work, plus anything
# committed since the marker (so a turn that commits before stopping still
# counts).
{
  git -C "$PROJECT" status --porcelain 2>/dev/null | sed 's/^...//'
  if [ -n "$PREVIOUS" ] && [ "$PREVIOUS" != "$CURRENT" ] \
     && git -C "$PROJECT" cat-file -e "$PREVIOUS^{commit}" 2>/dev/null; then
    git -C "$PROJECT" diff --name-only "$PREVIOUS" "$CURRENT" 2>/dev/null
  fi
} > /tmp/log-breadcrumb-$$.txt

# Regex-safe log filename for the exclusion below.
LOGRE="$(printf '%s' "$LOGFILE" | sed 's/[.[\*^$]/\\&/g')"
NARRRE="$(printf '%s' "$NARRFILE" | sed 's/[.[\*^$]/\\&/g')"

# The log files, the hooks, and machine-local state are not "content".
TOUCHED="$(sort -u /tmp/log-breadcrumb-$$.txt \
  | grep -vE "(^|/)(${LOGRE}|${NARRRE})$" \
  | grep -vE '(^|/)\.claude/(state|hooks)/' \
  | grep -v '^$' \
  | head -1)"
rm -f /tmp/log-breadcrumb-$$.txt

[ -z "$TOUCHED" ] && exit 0

# Throttle. The counter only advances on turns that actually had changes, so
# EVERY counts substantive turns, not every keystroke.
COUNTER="$PROJECT/.claude/state/log-breadcrumb-count.txt"
n=$(( $(cat "$COUNTER" 2>/dev/null || echo 0) + 1 ))
printf '%s' "$n" > "$COUNTER"
if [ $(( n % EVERY )) -ne 0 ]; then
  exit 0
fi

# Advance the marker only when firing, so the line we ask for covers everything
# since the last time we asked.
printf '%s' "$CURRENT" > "$STATE"

TODAY="$(date +%F)"

MESSAGE="Before you stop, update the log files if, and only if, this turn gave them something. Each has a different job, so most turns touch one or none.

1. $LOGFILE: effects git cannot see. A calendar event created or moved, an email or message drafted or sent, a scheduled run's outcome (including 'ran, found nothing'), or an investigation that concluded no change was needed. **If \`git log\` would show it, it does not go here**: file changes are already recorded by the commit. Add '- [$TODAY] <effect>' at the top of ## Log, under ~300 characters, one line per thread rather than per day. If none of this turn's work had an effect outside the repo, add nothing.

2. $OPENFILE: what is still unfinished. Add a line if this turn left something open, and DELETE the line if this turn closed something. It is state, not history, and it is loaded in full every session, so a stale closed item there costs more than a missing one.

3. $NARRFILE: what was learned. Only for a non-obvious decision or trade-off worth keeping: why X rather than Y, a reversal, a rule that generalises. Not a summary of what happened. One entry per thread. If today already has an entry for this same thread, extend it rather than adding a second.

Do this silently, no need to ask or announce it."

jq -n --arg reason "$MESSAGE" '{
  "decision": "block",
  "reason": $reason
}'
