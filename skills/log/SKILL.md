---
name: log
description: Keeps a per-repo record split by lifetime. log/OPEN.md (what is unfinished) and log/WORKLOG.md (effects git cannot see). Lessons go into the skills, not into a log. Mostly automatic via hooks. Invoke with /log to write or tidy by hand. Use when the user says "log", "logbook", "write up what we did", "what is still open", or wants the reasoning behind recent work recorded.
---

# log

The boring one, and one of the most important. Every session leaves a short trace of what is still open and what happened outside the repo, writes any lesson into the skill it belongs to, and every new session starts by reading the trace. That is what lets a personal vault learn from everything you do, so the AI system feels more and more like an assistant that really knows you. Together with [improving-workflows](../improving-workflows/SKILL.md), which reads this record to spot what should become a skill next, it is the feedback loop.

Two files, split by **lifetime**, not by what and why. An older split (one file for what changed, one for why) produced constant duplication, because "what" and "why" are two faces of the same event and no writer can cleanly cleave one thought in half. Restructured 2026-08-31.

The rule that kills the duplication: **no file here records the event itself.** Git records events. These two record things that are not events.

## The two files

- **`log/OPEN.md`**, *state.* What is unfinished, right now. Lines are **deleted** when done, never ticked or archived. Loaded in full at every session start, so it must stay short and never hold a closed item.
- **`log/WORKLOG.md`**, *effects git cannot see.* Calendar events, emails and messages, scheduled-run outcomes (including "ran, found nothing"), and investigations that concluded no change was needed. Oldest first, one line per thread, under ~300 characters. **Append with a command (`printf ... >> log/WORKLOG.md`), never by opening the file and typing a line in**: hand-placed lines kept landing at the top, and the session-start hook reads the bottom.

**Lessons go into the skill where they will fire, not into a log.** There used to be a third file, `NARRATIVE.md`, for decisions and lessons. It was retired on 2026-12-12: in three months nothing ever read it, while the lessons that changed behaviour were the ones written into skills. If you have one from an earlier version of this template, keep it as an archive and stop adding to it. The general test for any file an agent maintains: **name what reads it, and when. No reader, no file.**

## The bright line

**If `git log` would show it, it does not go in either of these files.** A commit is already dated, attributed and diffable, so narrating the same file change into a log is pure duplication. This is mechanical and checkable, unlike "what versus why".

Measured 2026-08-31 across every WORKLOG line ever written: 92 of 110 already described effects git could not see, and only 3 of 22 logged days had no commit at all (two scheduled runs that found nothing to do, which is exactly the residue worth keeping: a *missing* line is the signal that a run did not happen). So the file was mostly doing the right job already, and the 18 file-change lines were the waste.

## How it runs automatically (hooks)

Scripts in `.claude/hooks/`, registered in `.claude/settings.json`, counters in gitignored `.claude/state/`. Both take the same arguments: log file, open file, each repo-relative.

- **SessionStart** runs `session-start.sh`, which injects OPEN.md in full plus a 15-line WORKLOG tail. Before the restructure it injected the whole WORKLOG tail, 10.6 KB of mostly closed history, into every session.
- **Stop** runs `log-breadcrumb.sh`, which fires at most **once every 3 substantive turns** (`EVERY` at the top of the script). It asks for a WORKLOG line only if the turn had an effect outside the repo, an OPEN.md edit if something opened or closed, and, for a real lesson, an edit to the skill it belongs to. A hook cannot write files itself, so it injects the instruction and the agent does the writing.

Throttling matters: the Stop hook used to fire on every turn that touched a file, which on a long session meant a dozen prompts to rewrite the same growing line. The git marker only advances when the hook actually fires, so a throttled turn's changes are still covered by the next one.

Detection is git-based, not transcript-based. Scanning the transcript for Edit and Write calls missed whole turns, because in auto mode edits often go through Bash and never appear as an Edit call. Changed 2026-08-25, after four commits in one session produced no log line.

**Portable to any repo.** Both filenames are hook arguments (defaults `WORKLOG.md`, `OPEN.md`), so this drops into any repo by copying the hooks and the settings block and changing the arguments.

## Manual use

- `/log`: write the log now for the current session, applying the bright line.
- `/log open`: review OPEN.md, adding what this session left open and deleting what it closed.
- `/log tidy`: merge and compress by hand.

## Conventions

- **One entry per thread, not per day.** A day with two unrelated pieces of work gets two entries. The old one-per-day rule broke three times on 2026-08-31 alone, because a day is not a unit of meaning.
- WORKLOG lines stay under ~300 characters. If extending a line would push it past that, compress the whole line instead of appending.
- OPEN.md lines say what is unfinished, with enough context to pick it up cold, then link out rather than explaining in place.
- **OPEN.md dates in one fixed form, at the end of the line**: `(by 15 Dec)` for a deadline, `(check 16 Dec)` for when to look again, `(since 10 Dec)` on a line waiting on a person. Then the [weekly review](../weekly-review/SKILL.md) and the weekly upkeep can find the lines past their date. Free-form dates went past unnoticed. Added 2026-12-12.

## How to write a lesson so it actually fires next time

A rule in a skill is only useful if the agent acts on it hours later, in a different context. Confirmed 2026-08-28, after a documented failure recurred despite its rule sitting in a skill file that had been read that same session:

- **Record the class, not the instance.** Name the general condition, then the example. A rule that only lists the specific tools that burned you last time will not fire when the same mistake appears one step over.
- **Prefer a precondition to a caution.** "Load the schema before the first write" is a step to perform. "Beware, parameters differ" is a thing to remember at the right moment. Preconditions survive the gap, prose does not.
- **Give a discriminating test, not just a claim.** When two explanations fit a symptom, state what separates them ("an outage does not correlate with which parameters a call uses, a parameter error correlates perfectly").
- **Cap the retries.** Repeating an identical failing call cannot produce new information. Say so in the rule, because retrying feels like diligence.
