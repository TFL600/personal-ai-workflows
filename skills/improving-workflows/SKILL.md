---
name: improving-workflows
description: Looks back over recent Claude Code work and flags candidates for a new skill or automation, something the user does manually and repeatedly that no skill covers yet. Proposes, does not build. Use when the user says "improving workflows", "what should I automate", "what skill am I missing", "blind spots", or "/improving-workflows".
---

# improving-workflows

The other half of the feedback loop with [log](../log/SKILL.md). The log records what you do with your AI tools. This reads that record, and your recent sessions, and finds things that recur but have no skill or automation yet. It builds nothing: it names one to three strong candidates and explains why, and the user decides whether any becomes a skill.

## Scope

Claude Code sessions only, for now. Normal claude.ai web chats live server-side with no local export, so they are out of scope until there is a way to read them.

## Sources

1. **Recent sessions.** Use the session-management tools to list and read recent Claude Code sessions: `mcp__ccd_session_mgmt__list_sessions` to enumerate, `mcp__ccd_session_mgmt__search_session_transcripts` to search across them, `mcp__ccd_session_mgmt__get_session` to read one. Default to the last ~30 days or ~20 sessions, and say what window you actually covered.
2. **The work log.** `log/WORKLOG.md` and `log/NARRATIVE.md` in this repo: the dated record of what was done and why.
3. **Existing skills** to check against. Read the folder, never a list from memory. A hardcoded list goes stale the moment a skill is added or deleted, and the failure mode is proposing something that already exists:

   ```bash
   for d in ~/.claude/skills/*/; do
     printf '%s: ' "$(basename "$d")"
     awk '/^description:/{sub(/^description: /,""); print; exit}' "$d/SKILL.md"
   done
   ```

## Method

1. Look for a recurring **type of action**, not one-off events: the same kind of manual work on different days (reformatting the same kind of output by hand, re-explaining the same context, chasing the same status, doing the same multi-step fetch).
2. Test each pattern against the existing skills. If it already falls inside one, it is not a candidate (say so briefly).
3. Keep to **one to three candidates**, the strongest. This is signal, not a brainstorm.
4. Present each candidate as:
   - **What**: the recurring action.
   - **Evidence**: the sessions or log lines (with dates) that show the pattern.
   - **Why no skill yet**: why it keeps happening by hand.
   - **Sketch**: one line on what a skill or automation would do.
5. Stop. Build nothing, create no skill folder, change no files. The user decides.

## Self-nudging

A `SessionStart` hook, `improving-workflows-tick.sh` (interval **5** in `.claude/settings.json`), counts sessions and every fifth one injects a nudge to *offer* this review at a natural break. It never runs the review unasked and never derails the session.

When the review actually runs, reset the counter, so it measures sessions since the last review:

```bash
echo 0 > .claude/state/improving-workflows.txt
```

Change the interval with the `5` argument in the hook command, or remove the hook entry to pause it. A weekly scheduled task is an alternative if you would rather it run unattended and send you its candidates.
