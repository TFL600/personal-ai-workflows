---
name: improving-workflows
description: Looks back over recent Claude Code work and flags candidates for a new skill or automation, something the user does manually and repeatedly that no skill covers yet. Proposes, does not build. Use when the user says "improving workflows", "what should I automate", "what skill am I missing", "blind spots", or "/improving-workflows". Also describes the weekly unattended upkeep run that calls it.
---

# improving-workflows

The other half of the feedback loop with [log](../log/SKILL.md). The log records what you do with your AI tools. This reads that record, and your recent sessions, and finds things that recur but have no skill or automation yet. It builds nothing: it names one to three strong candidates and explains why, and the user decides whether any becomes a skill.

## Scope

Claude Code sessions only, for now. Normal claude.ai web chats live server-side with no local export, so they are out of scope until there is a way to read them.

## Sources

1. **Recent sessions.** Use the session-management tools to list and read recent Claude Code sessions: `mcp__ccd_session_mgmt__list_sessions` to enumerate, `mcp__ccd_session_mgmt__search_session_transcripts` to search across them, `mcp__ccd_session_mgmt__get_session` to read one. Default to the last ~30 days or ~20 sessions, and say what window you actually covered.
2. **The work log.** `log/WORKLOG.md` in this repo: the dated record of effects outside git.
   - For an unattended run, a small script that pulls out only what the user typed and which tool calls failed is worth writing. Raw transcripts run to over 100 MB a week, so never read them directly. Cap the digest (mine: 40,000 characters).
   - Read it for friction: corrections the user had to make, the same mistake twice, failed calls retried, long detours.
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

## When it runs: the weekly upkeep

**Asking permission to run a review does not work. Running it does.** A session-start hook used to count sessions and offer this review every fifth one. The offers were never taken up, because they arrived in the middle of other work. It was retired on 2026-11-27 for a weekly scheduled task that runs unattended and leaves one report. A second nudge, for tidying the context files, went the same way. If a nudge keeps being ignored, stop nudging: do the work unasked if it is safe, or drop it.

The task (mine: late Saturday, so the report is ready for Sunday's [weekly review](../weekly-review/SKILL.md)):

1. **Tidy the context.** Check `log/OPEN.md` first and hardest, since it is loaded every session. Then `CLAUDE.md`, the skills and `log/WORKLOG.md`: stale facts, duplicates, dead paths, lines that git already records. Also look for the reverse, anything that runs but is documented nowhere (a scheduled task, a background script). Those turned out to be the most welcome findings.
2. **Look for workflow ideas** with the method above, over the last seven days.
3. **Check the background scripts** are still alive. A script that dies says nothing.
4. **Sort every finding into do or propose** (below), apply the first kind in one commit, and write the report.

### Do or propose

Card-by-card approval of small cleanups was tried first. The user approved nearly all of them, so the safe ones are now simply done and reported.

| Do, then report | Propose, then wait |
| --- | --- |
| Delete an open item that evidence shows is closed | An open item whose status is only a guess |
| Fix a plainly outdated fact, count or path | Anything that changes how a skill, rule or scheduled task behaves |
| Rewrite dates into the fixed form | Deleting or moving the user's own notes |
| Document something that runs but is not mentioned | Every workflow idea |

Unsure means propose. Never touch a file with uncommitted changes from the user. Nothing in this run messages anyone.

### The report

- One page. `## Done` with numbered items (D1, D2) that quote enough of the old text to recognise and undo each one. `## Needs you` with numbered proposals (P1, P2), workflow ideas first.
- **Write each proposal so it makes sense days later, to someone who does not remember the file name.** Say what the thing is, what is wrong and what a yes would do. "I have no idea what this is referring to" was the answer to a one-line summary.
- **One report at a time.** If last week's was not read, this week's replaces it and carries its open items over.
- **Nothing twice.** Leave out whatever the weekly review already asks about.
- Keep a list of declined proposals and read it before proposing. Nothing on it comes back.
- Link it from somewhere the user already goes. Mine is the last card of the weekly review, after an email proved to be one channel too many.
