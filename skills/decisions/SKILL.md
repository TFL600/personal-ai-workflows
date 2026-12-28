---
name: decisions
description: Ask the user a row of decisions as fast flashcards in a small browser window, answered with number keys (with a free-text "other" option). Use when there are 5+ choices to make at once (a weekly review, sorting an inbox, approving a batch of proposed changes), or when the user says "decisions", "ask me", "let me pick". Reads the answers back and continues.
---

# decisions

Instead of asking one thing at a time in chat, or guessing, line up the choices as flashcards in a small browser window. The user answers with the number keys in seconds, the answers come back as JSON, and I continue with them. I do the bulk. The user makes only the judgements that need them.

The concrete example throughout is the [weekly review](../weekly-review/SKILL.md), which is built entirely on this skill: one window of cards covering the past week, clashes, the week ahead, a meal plan, the inbox and the to-do list, answered end to end in a few minutes. Most of the rules below were learned on it.

## When

- **5 or more** choices at once. Fewer than that, just ask in chat.
- Good fits: the weekly review, sorting a captured inbox into notes, approving a batch of proposed edits.

## How to call it

Pass the spec as JSON on stdin and an `--out` file to read the answers from:

```bash
/usr/bin/python3 ~/.claude/skills/decisions/scripts/decisions.py --out /tmp/decisions-out.json <<'EOF'
{"title":"Weekly review","options":["apply fix","leave","other:"],
 "questions":[
   {"id":"clash_tue","q":"Clash Tue:\nDentist|10:00-10:30\nTeam call|10:00-11:00\nFix: move the dentist to 11:15"},
   {"id":"recap","q":"Past week recap (Mon 16 - Sun 22 Nov)\n🌸 Work\n• Paper draft|Mon\n• Group meeting|Wed\n🍌 Social\n• Dinner with friends|Fri\n\nAny follow-ups?","freeform":true},
   {"id":"dinners","q":"🍽️ Dinners this week","matrix":true,
    "options":["Canteen","Cook","Leftovers","Toasties","Social"],
    "rows":[{"label":"Mon 23|training till 20:00","preset":"Toasties"},
            {"label":"Tue 24|free evening","preset":"Cook"},
            {"label":"Wed 25|free evening","preset":"Leftovers"}]}
 ]}
EOF
```

The script opens the window, **blocks until the user submits**, then prints the answers as JSON (and writes them to `--out`). Read them and carry on. When running it via a backgrounded Bash call, rely on the `--out` file for the result.

**Pass a saved spec as the positional file-path argument, never on stdin.** `decisions.py <spec.json> --out <answers.json>` works. `decisions.py --out ... < spec.json` fails immediately with `bad spec: [Errno 1] Operation not permitted: '/dev/stdin'`, because a backgrounded Bash call's stdin is not readable in the sandbox. Confirmed 2026-10-17, on a weekly review whose first launch died on this. The heredoc form above is fine for a spec written inline in the call. Once the spec lives in a file (as the weekly review's pre-computed spec always does), use the argument. The general shape: a redirect that works in an interactive shell is not evidence it works from a backgrounded tool call.

## Spec

- One batch-level `options` set so the same number key means the same thing across cards (that is what makes it fast). A question may override with its own `options`.
- `options` defaults to `["yes","no"]`. Max 9 per question. All `id`s unique.
- Keep questions short and self-contained, with any needed context in the question text. `q` can contain literal newlines (e.g. a bulleted recap), which render as line breaks.
- `"multi": true` on a question: number keys **toggle** options instead of picking one, and `Enter` (or the "Confirm selection" button) submits the set. The answer comes back as an array. Use it whenever more than one option can apply at once ("which of these birthdays do you want to be reminded of"). Also use it to fold a batch of same-shaped yes/no questions (several "remove the ?" confirmations) into **one** card, one option per item. Confirmed 2026-08-23.
- `"~~text~~"` renders smaller and struck through, `"!!text!!"` renders as a red highlight. Strikethrough is for context that needs no decision. Red is for something that should probably change (a weekend event before midday, with a later slot proposed on the same line). Confirmed 2026-09-05. Red text alone was too weak on a long card, so `!!` now renders as a filled block (pale red background, dark red bold text, a red bar on the left). Confirmed 2026-10-10. The lesson: an emphasis style has to survive being one line among twenty, so test it inside a full card, not on its own.
	- Never let a `!!…!!` span the `|` split. Flag one side only, e.g. `"• Training, then food|Mon !!(on call)!!"`. Confirmed 2026-11-22.
- Inside `q`, `"left|right"` right-aligns the part after the last `|` (`"Book the dentist|Thu (27 Aug)"` puts the day on the right) and `"**text**"` renders bold (highlighting one event inside a full day's schedule). Confirmed 2026-08-23.
- `"left|right"` works in option strings too (name left, detail right), and `->` is drawn as a quiet arrow everywhere: `"Barbecue|until 21:00 -> 22:30"` shows the current and the proposed end without a line of explanation. Display only: answers and conditions use the option string as written. Added 2026-12-27.
- `"[label](href)"` renders a styled link that opens in a new tab. For a vault file, pass a real `obsidian://open?vault=<vault name>&file=<url-encoded relative path, no extension>` URI so the click opens the note. Confirmed 2026-08-28.
- A line starting with a tab renders as a smaller, indented sub-line. Up to three levels (since 2026-09-27), each indenting 22px. Before that only one level rendered, so a genuine sub-item flattened onto its parent and the user read a correct filing as wrong. Put the destination on its own line and let a preview keep its own indentation, so depth means nesting and nothing else.
- Use `|` consistently within a list or not at all. A single right-aligned line among plain ones reads as misaligned. Only a line containing `|` becomes a flex row.
- `"matrix": true`: one row per item, with the options laid out across it, so a whole week is decided on one card. Added 2026-10-18 for the weekly review's meal plan. Use it whenever the same question is asked of several items and a flat option list would blow the 9-key limit (7 days times 5 options is 35 options).
	- `"rows"`: a list of row labels, or `{label, options}` objects when a row's choices differ. The label takes the usual `"left|right"` split, so the day sits left and its time or context right.
	- Number keys pick for the highlighted row and jump to the next undecided one, so a week is answered by typing `1 3 2 1 ...`. `↑`/`↓` move between rows, `Enter` confirms, `` ` `` skips the whole card.
	- The answer is an object, `{"<row label>": "<option>", ...}`. A row left undecided is absent, so read it with `.get()`.
	- **Give every row a `"preset"`**, the option you think is right, already selected. Confirmed 2026-10-18 ("keep all options open, just pre-populate what you think it is"). An untouched preset renders dashed and the button reads "Confirm (N still my guess)", so the user corrects a filled-in week rather than filling one in, and an untouched row still records an answer.
	- Free text on a matrix card is a comment, not a replacement. It used to submit the typed string alone and throw every row away, presets included, which lost a whole week of picks once (fixed 2026-11-01). Now a matrix always sends its row map and hangs the text off a `_text` key. **Skip `_text` when iterating rows.** Since 2026-12-27 a `multi` card does the same: the note comes back as a last entry, `"_text: <note>"`, next to the picks, so skip entries with that prefix. Once something is typed the Confirm button disappears and only `Enter to submit` is left, which always sends both.
	- Prefer a preset to disabling. A genuinely impossible option can take a `-` prefix (`"-Canteen"`), which renders it struck through and unclickable in place, never dropped, since dropping it would shift every later option's number. Use it rarely: the first meal-plan card struck out everything it judged unavailable and the user asked for them all back, because availability is a guess and the user is the one who knows.
	- Keep option labels to one or two short words. Matrix cards widen to about 1100px (since 2026-11-30). Six options is still the practical ceiling before labels truncate. Put the specifics in the row label instead.
- `"skipUnless": {"id": "<earlier id>", "includes": "<value>"}`: the card is answered empty automatically and never shown unless that earlier answer includes the value. Use it to chain a meta multi-select ("which days do you want to add a workout to?") into per-day follow-ups. Confirmed 2026-08-23.
- **Cards that update from earlier answers.** Added 2026-11-22, so later cards reflect what was just answered (a clash resolved on one card shows as resolved on the week overview) and a last card can hold a ready-to-send message built from the answers. Everything is re-evaluated each time a card is shown, so going back and changing an answer updates the later cards.
	- `q` may be a list of lines. An item is a plain line or `{"if": <cond>, "then": <line or list>, "else": <line or list>}` (nestable, no `else` means no line).
	- Condition: `{"id": "<qid>", "<op>": <value or list>}`, ops `equals`, `notEquals`, `includes`, `notIncludes`, `startsWith` and `"answered": true|false`. Add `"row": "Wed 25"` to test one matrix row. Combine with `{"all": [...]}`, `{"any": [...]}`, `{"not": cond}`. Match single-pick answers with `startsWith` on the option's opening words, so an `other:` answer still behaves predictably. An untouched matrix row counts as its preset.
	- `skipUnless` takes any condition, e.g. `{"id": "sleep", "row": "Sat 28", "equals": "Away"}`.
	- `{{qid}}` or `{{qid.<row>}}` inside any line is replaced by the current answer (an unanswered row gives its preset).
	- `"mapping"` on the spec or the card rewrites interpolated values, e.g. `{"Mine": "mine", "Partner's": "yours"}`. Conditions always test the raw option.
	- `"prefill"` on a `freeform` card opens the text box holding generated text. `Enter` accepts it as is, `a` edits it (`⌘Enter` submits). The submitted text is the answer. A `quick` button such as `["Don't send"]` records that label instead.
- An option ending in `:` (e.g. `"different bucket:"`) opens the free-text box prefilled with that label, so the user finishes the thought rather than recording the bare label. Use it for any "other, tell me what" option. Confirmed 2026-08-23.
- `"quick": ["Yes", "No, instead:"]` on a `freeform` question replaces the single **No** button with one or two quick buttons (`1`/`2`, and `n` for the last). Use it wherever the honest expected answer is "yes, fine": a lone **No** button makes the negative look like the default. Confirmed 2026-09-13, on the weekly review's closing "next review still works?" card.
- `"freeform": true` skips the option buttons. The free-text box (plus a **No** button) is shown but not auto-focused, so typing needs `a` first. Use it for informational cards whose only question is an open one, such as the past-week recap ("Any follow-ups?").

## Content inside `q` (learned on the weekly review)

- **Minimal titles, no instruction lines.** An emoji and one to four words (`⏱️ Extend?`, `📥 Inbox`), then the content. If a line explaining how to answer seems needed, fix the option text instead. Confirmed 2026-12-27.
- **Every card stands on its own.** The user may answer days later, without the session that produced it. Quote the text being changed and say where it lives. Test: would the card make sense to someone who never saw the file name? Confirmed 2026-11-29 and 2026-12-27.
- **One item per line, each with a leading `•`.** Never comma-joined.
- Consecutive `•` lines render as one group joined by a vertical rule, so a blank line between bullets now means something: it breaks the group. Saturday's events and Sunday's events with a blank line between them become two visibly separate days. Added 2026-10-17.
- **Group by the axis the source uses, and give each group both a colour swatch and a plain name**: "🔴 Important", not bare "Tomato" and not bare "Important". The colour cue matters because it is how the user reads the calendar at a glance. Confirmed 2026-08-23, after a plain-name-only version was tried and reverted the same day.
- **Weekday names, not dates,** inside the current week ("Thu", not "27 Aug"). Dates matter for anything further out.
- **Pre-fill suggested defaults in the options themselves**: `["keep as is", "move to: Sat 10:00"]`, not a bare `["keep","move"]` that needs another round. In a meta multi-select, put the proposal in each option (`"Tue 20:00 (after the team dinner)"`, not `"Tue"`). Confirmed 2026-08-23.
- **An option label is shown to the user, so it carries the answer, never an instruction to Claude.** `Yes: Sat 28, 10:00-11:00`, never `Yes (propose a slot)`. Confirmed 2026-11-22.
- **Two-stage choices: ask the meta question first**, then one skippable card per candidate. Do not guess which one or two candidates matter: propose every one that qualifies and let skip handle the rest. Confirmed 2026-08-23.
- **Show the before and after when proposing a filed version of raw text**: the original inbox line, a blank line, then a small preview of exactly how it would be written at the destination, matching the destination's own headings and nesting. Confirmed 2026-08-23.
- **Match the destination's list convention.** To-dos that stay to-dos render as `- [ ]`, reference content as `•`.
- **Clashes are multi-line too**: "Tue:" / "X vs Y", not one run-on sentence.
- **Merge same-shaped cards.** Clashes, inbox items and events during a trip each began as one card per item and each ended up as a single `multi` or `matrix` card. Confirmed 2026-12-07.
- **Don't point at the next card.** It speaks for itself.
- **One structured card beats three small ones** when there is a single open question (a balance card with "🌙 Evening plans:" and "🏖️ Weekend plans:" lists is one `freeform` card).
- **A special item keeps its siblings' card shape.** An automation idea among inbox items gets the same options as every other item, with the difference folded into the text. Confirmed 2026-08-23, after a bespoke card proved more friction than it saved.
- **Never ask a question whose scope is ambiguous between instances.** A "next weekly review" card names the exact occurrence and shows that day's other events.
- **Report automatic actions as a one-line count**, not the rule: "3 items moved to Completed todos".
- **Before tuning how a recurring card looks, check the user wants the question at all.** A card that was polished twice was later dropped entirely: the user never read its source and had no opinion to give.

## Keys (shown in the window)

- `1`-`9`: pick an option, toggle it on a `multi` question, or pick for the highlighted row on a `matrix`
- `↑` / `↓`: move between rows on a `matrix`
- `Enter`: confirm a `multi` or `matrix`, submit while typing, or accept a `prefill` as is
- `a`: start typing a free answer
- `n`: on a `freeform` question, the last quick button (default **No**)
- `` ` ``: skip (empty answer, `[]` on `multi`, `{}` on `matrix`)
- `←`: back to the previous question (press `Esc` first if a text box has focus)

## Output

One JSON object, `{id: answer, ...}`. Skipped questions are `""` (`[]` for `multi`, `{}` for `matrix`). Free text comes back as typed, `multi` as an array of option strings (plus `"_text: <note>"` last if something was typed), `matrix` as `{row label: option}`.

```json
{"clash_tue":"apply fix","recap":"no","dinners":{"Mon 23|training till 20:00":"Toasties","Tue 24|free evening":"Cook"}}
```

Exit code 1 means cancelled or timed out: fall back to asking in chat, do not retry blindly.

The timeout is 6 hours (`TIMEOUT_S` in the script), raised from 30 minutes on 2026-10-17. A weekly review was opened, abandoned part-way through an evening, and the window was dead when the user came back, so the whole round had to be pasted in by hand. A window costs nothing while it waits. A half-answered round that dies is lost work.

## Notes

- **Always launch with `run_in_background: true` from the very first call.** A foreground Bash call is killed by the tool's own timeout long before the user has answered, which orphans the server. Confirmed 2026-07-28: a second window was opened on a new port after the first was killed, and the user, who had started answering, lost their place. Once a window is open, don't touch it. Wait for the `--out` file. If submission fails ("could not reach the local script"), the user pastes the answers and you process them as given.
- **Invoke it as `python3 <path>`, never as a bare executable.** Cloud-synced folders such as iCloud do not reliably keep the executable bit, so a shebang launch works one week and fails with exit code 126 the next. Confirmed 2026-10-25.
- Available in every project once this folder is in `~/.claude/skills`. Call the script by its `~/.claude/...` path, never a repo-relative one.
- Local only: a tiny stdlib HTTP server on `127.0.0.1`. Nothing leaves the machine. Needs a browser.
- A slow-to-appear window is a cold browser start, not the script. If no browser is open yet, say so before launching.
- The `/action` endpoint can open local apps from buttons on the done screen (macOS `open -a`). Add them to `doneHtml()` and to the candidates mapping in the handler, e.g. a button that opens your messaging app for the review's last manual step.
