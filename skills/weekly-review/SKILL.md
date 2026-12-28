---
name: weekly-review
description: The weekly review. Recaps the past week, resolves clashes, plans the week ahead (dinners, rest, sport, birthdays, on-call evenings), sorts the captured inbox and checks the to-do list, all as one window of decisions cards answered in a few minutes. Pre-computed about a day ahead by a scheduled run so the cards open instantly. Trigger with `weekly` or `weekly review`.
---

# Weekly review

Once a week the agent looks back over the calendar and to-do list, looks ahead to the next review, and asks every question it needs in one go, as flashcards in the [decisions](../decisions/SKILL.md) window. The user answers with number keys, the agent executes everything in one pass and confirms in a short list. All [calendar rules](../calendar/SKILL.md) apply unchanged.

This is a template of my own review, kept close to the real thing. Every dated line is a correction I gave it at some point. Yours will grow its own: when you correct a card, ask the agent to write the general lesson into this file, and next week's card starts closer to right.

## Contents

- Trigger and pre-compute
- Delivery
- On trigger: what to fetch first
- The cards, in order: past recap, clashes, week ahead, sleep plan, dinners, balance, sport, birthdays, on call, inbox sort, agent to-dos, tickets, failed runs, reply watch, to-do list, next review, message to a partner, upkeep report
- Answering via the decisions skill
- After the reply
- Windows
- Settled

Sorting inbox items into notes: [classification-lessons.md](classification-lessons.md).

**New here?** Start with the four cards in [starter-cards.md](starter-cards.md). The rest of this file is what a year of weekly corrections adds up to.

## Trigger and pre-compute

Two ways in:

- **On demand:** type `weekly` (or `weekly review`). Always runs live.
- **Scheduled pre-compute:** a daily scheduled task (or a script that starts it only when a review is near) finds the nearest recurring "Weekly review" event that has not been pre-computed yet, computes the real hours until it starts, and runs the full analysis if that gap is 24 hours or less, **or the event has already started and has no saved spec**. "It started already" is a reason to hurry, not to skip. Confirmed 2026-10-03, when a run found the review had begun 17 minutes earlier, treated only the following week's occurrence as next, and reported "not due". The pre-compute never changes the calendar. That waits for the user's answers.

Why 24 hours: close enough that the week is mostly settled, far enough that the cards are ready when the user sits down. Compute the real hour gap: "is the event tomorrow" is not a safe proxy, since an afternoon event checked the morning before can be 26 hours out. Confirmed 2026-07-22. The pre-compute is mechanical, so it can run on a cheaper model.

Don't redo a pass that is still waiting on a reply. Keep a marker in `.claude/state/weekly-review-precompute.json` (gitignored): `{recurringEventId, originalStartTime, eventUpdated, computedAt, specPath, questionCount, notes}`. If it matches the current next instance and the event's `updated` timestamp has not changed since (engaging moves the event, which bumps it), output one line, "already pre-computed on <date>, awaiting your reply", and stop. Confirmed 2026-08-23.

**The pre-compute finishes the job: it builds and saves the whole decisions spec, not just the analysis.** Before 2026-09-27 the spec was only written once the user engaged, so "ask me now" still cost several minutes of drafting 30 cards. So:

- The scheduled run's last step writes a launch-ready spec to `.claude/state/weekly-review-spec.json` and records `specPath` and `questionCount` in the marker.
- Anything the cards cannot carry (changes that will be made without asking, any tool that failed) goes in the marker's `notes`. That is what gets said in chat at launch.
- Generate the spec with a script kept next to it (`.claude/state/weekly-review-spec.py`), so a fix is an edit rather than a retype.
- **On engagement, update first by default, then launch** (see below). Launching the saved spec at once is the opt-in, when the user types `weekly now`.
- **After every execution pass, set `answeredAt` in the marker**, so an answered round is never opened again.
- Optional, a launcher with no agent in it: a small script (mine is a Raycast command) that opens the saved spec in `decisions.py` directly and stores the answers in a pending file. Then every run, scheduled or typed, starts by checking for that file, executes it and deletes it. An answered card is the go-ahead for exactly what it showed, nothing more. Added 2026-12-07.
- If the marker no longer matches the next occurrence (a new week, or the user moved the review), the spec is for the wrong round. Run live and say so.

Items captured in the inbox after the pre-compute are handled in the same round: in the execution pass, list the inbox again and file anything newer than `computedAt` on a best guess, then say where each went. Confirmed 2026-11-22.

**The event queue runs first.** If you use [forward-to-calendar](../forward-to-calendar/SKILL.md), let its own scheduled run finish before the pre-compute, which never changes the calendar itself, and run it live when the user engages, before fetching anything, so the cards are built on a calendar that already holds the forwarded plans. It shares one cursor and one set of labels with its own scheduled run, so nothing is processed twice. Added 2026-12-07.

**Update first, then launch.** The user moves things by hand between the pre-compute and the review, and wants the cards to show the calendar as it is. In order:

1. Run the event queue.
2. Delta scan: inbox files newer than `computedAt`, and one `list_events` per calendar over the forward window, comparing each event's `updated` with `computedAt`.
3. Patch only the affected cards in the spec script, regenerate, refresh the marker.
4. Launch, with one line in chat on what changed. Say at the start that the update is running, since the window is minutes away rather than seconds.

This has now gone back and forth: added 2026-09-05, switched off 2026-09-19 because it delayed the window, made the default again 2026-12-07 because stale cards turned out to be the bigger annoyance. Having both, with a word to pick the fast one, is what settled it.

**Refresh again before executing.** Whichever way the cards were launched, re-fetch the forward window and re-check clashes after the answers come back.

**Move the review event to match reality.** When the user engages, move that "Weekly review" occurrence to start about 15 minutes before now, keeping its duration. The slot is a placeholder for whenever the review actually happens. Confirmed 2026-07-22.

## Delivery

- **In Claude only.** Sending the full briefing to a chat was tried and reverted. Confirmed 2026-07-22.
- **Never print the briefing as chat text** alongside the cards. Nobody reads it. In chat, say only what the cards cannot: how many questions, anything that failed, any change already made without asking. Confirmed 2026-09-05.
- An unattended pre-compute outputs a short handoff: one line each for counts (events, clashes, inbox items, birthdays) plus anything urgent in the next 24 hours.
- **Exception, "remind me" items.** If the user asks to be reminded of one specific thing during the review, send that single item to a messaging chat on the phone (prefixed 🤖, with a one-minute chat reminder so it notifies). That is the only thing that goes to messaging.

## On trigger: what to fetch first

First find the last past and the next "Weekly review" instance. The next one's date sets the forward window, so this comes before everything else. Then fetch in one pass:

- the scheduled tasks' recent runs and `log/OPEN.md`, for the failed runs and reply watch cards
- the past window (since the last review, at least 7 days)
- the forward window (through the next review, at least 7 days, see Windows)
- birthdays in the next 14 days
- the shared calendar for the forward window, if you have one
- an email search for booking and ticket confirmations (trains, flights, concerts, hotels) since the last review

## The cards, in order

### 1. Past week recap

One `freeform` card. Every event in the past window, grouped by colour, each group headed with both the swatch and the plain meaning (🔴 Important, 🌸 Work, 🍌 Social, ⚪ General). Each line `• Event|Day`, weekday names, one per line. Flag anything that looks unfinished. Ask "Any follow-ups?".

- **The heading states the full date range** ("Past week recap (Mon 17 - Sat 22 Aug)"). The lines stay weekday-only. Confirmed 2026-08-23.
- Skip generic meals, rest blocks and pure chores (laundry, haircuts). They carry no news. Confirmed 2026-07-28.
- Include the colourless ⚪ General group. A first version dropped it and it was asked back. Confirmed 2026-08-28.
- No ticked to-dos. They closed this card for months, until the user said they never read them. Confirmed 2026-12-27.
- Skip sport (it belongs with the sport card) and on-call blocks (once the week is over they carry no news).

### 2. Clashes in the forward window

**One `multi: true` card for all clashes**, headed `⚠️ Clashes`. The text lists each clash on separate lines ("Tue:" / "X vs Y"), and each option is one proposed fix with the day first (`"Wed 9: move the dentist to 11:15"`). A toggled fix is applied, an untouched one is left. Changed 2026-12-07 from one card per clash. Every clash gets a concrete fix, not just a flag.

Not a clash:

- **Anything low-key overlapping a travel leg.** A meal, reading, admin or a call during a train journey is the plan, not an error. Flag only things that genuinely compete for attention. Confirmed 2026-07-28.
- **A colourless event is usually a note to self, and a note to self may clash.** If it is about the block it overlaps, merge it into that block's title instead (`Work - WFH (team meeting)`). The question is whether another person's time is involved, not whether two rectangles overlap. Confirmed 2026-10-17.
- **Someone else's away block, when the activity works remotely** (a run while on the phone to them). Ask whether the other person has to be there. Confirmed 2026-09-13.

Defaults that are executed silently and listed in the confirmation, never carded:

- A generic meal inside a specific evening plan is deleted.
- **A clash the user has resolved the same way twice is a default, not a card.** Carding it again reads as not having listened. Record the rule here and apply it. Confirmed 2026-11-01. Mine, as examples:
	- The evening meal on a training night moves to just after the session.
	- Breakfast on a morning workout day moves to just after it.
	- A generic lunch clashing with an away match becomes a 15-minute `Bring lunch` reminder before the packing block.
	- A rest block (`🚴‍♂️💆`) that clashes is moved to the nearest free slot the same day.
	- Flexible nudge events (a haircut, a dental-floss reminder) move to any open gap outside working hours.
- **Fix recurring clashes at the source.** If the same pair of series collides two weeks running, the proposed fix is the series change, not this week's move. Confirmed 2026-11-15 and 2026-11-22. Before creating any series, check it does not already exist: three copies of the same series were once created on top of each other.
- Bundle generic-meal deletions into one `multi: true` card, one instance per option, since the answer is often not uniform. Confirmed 2026-08-23.

Away blocks:

- **One `matrix: true` card per multi-day away block**, one row per timed event inside it, options `Delete / Move / Leave`, every row with a preset (Delete for a home-bound commitment, Leave for anything that works remotely or is unclear). The new slot for a Move goes in the card's note. It was one card per event at first. Generic meals are deleted without a card. A meal that belongs to the trip (dinner with the people you are visiting) stays without a card. Test: does its title or description name the trip, its place or its people? Confirmed 2026-11-25.
- Recurring home-bound commitments on away days (a local class, a standing slot) are bundled into one confirmation card. Ask rather than assume, especially in an unusual week.

### 3. Week ahead

One `freeform` card, the same shape as the recap: colour groups, one `• Event|Day (DD Mon)` per line, including ⚪ General. Flag 🔴 Important events by name. Call out anything worth having in mind: something to look forward to, something that needs prep, the shape of the week.

- Events on the shared calendar get their own group, `💑 Shared`, not a tag on each line. No closing summary of the week's shape. Confirmed 2026-12-07.
- **Never list the standing work-day block.** It is the background the week happens against. Name it only in a clash card. Confirmed 2026-09-05.
- Then one `multi: true` card listing every event ending in "?" (unconfirmed plans, on both calendars), for "remove the ?". Same shape even for one item.
- **Pull one-off social events into their own card, `⏱️ Extend?`**, one option per event showing the current and the proposed end (`Coffee Sam|Sat, until 11:45 -> 12:30`). Social plans reliably run longer than booked. Showing only the current slot got "are these already the extended times?" as its first answer, and the arrow removed the need to explain. Changed 2026-12-27. Recurring social events are left out, since repetition has settled their timing. Confirmed 2026-09-05 and 2026-11-01.

### 3a. Sleep plan (optional: if you split nights between two homes)

One `matrix: true` card, `🛏️ Where do you sleep?`, one row per night labelled `"<Day DD>|<that evening's plan>"`, options `Mine / Partner's / Either / Apart / Away`, each row preset with a guess. It comes before the dinners card, since where you sleep decides where you eat. Added 2026-11-15.

- **Precondition: read the blocks the partner put on the shared calendar themselves.** A night they have already set is settled: drop the row, say so in the heading, and leave their block as it is. Confirmed 2026-12-07.
- **Never spoil a surprise.** On a night that is part of one, the card may name it, but the shared calendar and the message to them name only what they already know. Confirmed 2026-11-30.
- Presets are guesses, not rules. Being on call does not force `Mine`: the first run was overruled on exactly that.
- Execution: one 30-minute event per night on the shared calendar at 22:30 (`😴 Mine`, `😴 Either` and so on), the reason in the description. If the shared calendar already has an evening event, append ` (😴 Partner's)` to its title instead of adding a block. If 22:30 clashes, move the block later, never earlier.
- Check every option label fits its button before shipping: one short word each. Confirmed 2026-11-22.
- A night at the partner's with a dinner there is a question to them, not a plan. It goes on the shared calendar with a `?` and gets asked in the message card at the end.

### 3b. Dinners this week

One `matrix: true` card, `🍽️ Dinners this week`, one row per evening, labelled with what is on that evening and when ("after training, 20:00"). The same options in the same order on every row. Mine: `Canteen / Cook / Leftovers / Toasties / Social`, where Canteen is a canteen with set serving times and Social is eating with people, going out included (a separate `Out` was dropped 2026-11-30). Added 2026-10-18, replacing a card that only asked about canteen bookings: what the user wanted was a meal plan for every night, with the canteen as one option among several.

- **Every option stays live on every row, each row with a preset.** A first version struck out options it judged unavailable and was corrected: "keep all options open, just pre-populate what you think it is."
- Write each pick onto the calendar as the block's title after the emoji (`🍽️ Toasties`, `🍽️ Cook`), with the length from the pick: Cook 1.5 hours, Social 2 hours, the rest 1.
- Presets, the user's own rules: an event at the canteen → `Canteen`. After evening training → `Toasties`. Away, or at someone's → `Social`. The evening after a `Cook` → `Leftovers`, which beats the training rule (on the first real run seven of eight guesses were right, and the miss was a training night after a cook: the training rule says what the evening is like, not what is in the fridge). Anything else: `Cook` on a roomy evening, `Toasties` on a short one.
- If the canteen needs booking, put the booking cut-off on the row label. That is the part that gets missed.
- If any night comes back `Cook`, end the round with a link to your recipe app, nothing else: no generated shopping list. The app already holds the recipes and builds a better list. Confirmed 2026-10-18.
- A canteen whose serving times change by week: re-read its published timetable every run rather than caching the times, and put the serving window in the block's description, so a moved block still says how far it can move.

### 4. Balance

One `freeform` card: `⚖️ Balance this week (enough rest? bored?)`, then `🌙 Evening plans:` (one line per weekday evening, free or what is on) and `🏖️ Weekend plans:` (with time slots). No closing "anything to flag?": the structure is the question. Suggest one rest block with day and time only if warranted, and never write a line saying nothing is suggested.

- Activity left, day or time right, as on every other card. Confirmed 2026-08-28.
- One activity per line, never comma-joined. Two weekends in the window get two headings, and Saturday and Sunday are separated by a blank line.
- Chronological: a weekend at the start of the window goes above the evenings. Confirmed 2026-11-15.
- Weekend events before midday are flagged red with a later slot proposed on the same line. Weekdays are exempt: an early start there is the working day.
- Put `☎️` in front of anything on an on-call evening, here and on the other cards, since being on call changes what an evening can be. Confirmed 2026-12-07, replacing red text.
- Cover every day up to the next review, not a conventional "this week".

### 5. Sport

**Drop the card entirely in a normal week.** Show it only when there is something to act on: a fixture missing or moved, an availability gap, a session colliding with travel. A normal week of training plus a match is not news, and an hours total is not a decision. Confirmed 2026-11-08. When it appears, keep it short: one line per scheduled session, the days without one on a single line, and the availability split.

If your sport publishes a fixtures feed (an ICS URL from the club's site):

- Cross-check the calendar against it **a month ahead**: fixtures move weeks out. Report three lists: missing, time mismatch (the feed wins), and extra.
- **Never propose deleting an "extra", and never call it cancelled.** A feed may not hold every session. It is authoritative for the times of what it contains, not for the absence of things. Confirmed 2026-09-05.
- Never subscribe to the feed as a calendar: a subscribed calendar is read-only and whole-calendar, and the point is editable events.
- When the title field of a feed is a constant, the identifying information is in another field (often `LOCATION`). Read the whole record before summarising it. Confirmed 2026-10-17.
- Block the real commitment, not the published start time. A match is a chain of short Lavender events, each named the same way every time: `🎒&🚲` (pack and cycle over, 30 min), `🚗 <duration>` for away travel (the road estimate padded by 20%, a bare `🚗 ?` meaning nobody has worked it out yet), `Meet` (the hour before), the match itself titled `<Opponent> (H)` or `(A)` and nothing else, and `Post 👔` (shower and the social after). Count only the match and training blocks as sport hours: the scaffolding is travel and a shower.
- A recurring training gets the same chain as a recurring series, so nothing is rebuilt each week.
- A local opponent marked `(A)` still takes the home-match shape. Read the venue, not the letter.
- Track availability submissions the feed cannot see in `.claude/state/sport-availability.json` (`doneThrough`), and ask for the gap with a specific split: ✅ available for these, ❌ unavailable for those (because of what).
- **When a scan spots a week-on-week inconsistency, resolve it against the rules before deciding it was deliberate.** The pre-compute once noticed a missing packing block, filed it as "possibly deliberate", and a rule two paragraphs up already settled it.

### 6. Birthdays (next 14 days)

One `multi: true` card listing every birthday in the next 14 days: "Which do you want to be reminded of?". Each one picked gets `colorId: 11` (Tomato) on **this year's instance only**, so next year starts uncoloured. That is the whole reminder mechanism. Say on the card that picking a name colours it red. Confirmed 2026-09-05.

Fetch with `fullText: "🎂"` alone, **never with an `eventType` filter**: these are plain events, not Google's birthday type, and the filter silently dropped a real one. Confirmed 2026-08-23.

### 7. On call

If you have duty evenings where you must stay reachable:

- **Precondition: find the on-call blocks by colour, never by title.** Take every all-day Tangerine event in the window. Confirmed 2026-11-08, the worst miss this review produced: a week's blocks had been renamed under the "special version says so in its title" rule, so a title search walked straight past them and reported no on-call days. **Any attribute one rule may rewrite cannot also be the key another rule looks things up by.** Colour is stable here because nothing ever changes it.
- Report the whole block in plain dates first ("On call Sun 8 to Thu 12"), then per-day alarm times. Look a month ahead.
- **It is not a question.** It is an informational card: one line per on-call day with the time to set an alarm, and one button, `Alarms set!`, so answering it is the act of setting them. Two fixed times only: 18:45 as standard, 17:45 before an evening training, when the phone has to be handed to someone. A cleverer version worked out a time from whatever was on each evening, and produced alarms nobody wanted. Confirmed 2026-11-30.
- Month-ahead, list only on-call days with a genuine problem (an away trip that keeps you out past the evening). Clashes that are fine are not news. Confirmed 2026-11-15.
- Add `☎️ ` to the title of every social event that overlaps the on-call hours.

### 8. Inbox sort

The inbox is a folder, `Inbox/`, one markdown file per captured item. Classify before building the spec, so the classification itself becomes cards. Read [classification-lessons.md](classification-lessons.md) first: every corrected bucket adds a lesson there.

- Ticked items move to `Completed todos.md` without a card and their files are deleted.
- **One `matrix: true` card for all open items**, headed `📥 Inbox`. One row per item, label `"<item as captured>|<proposed destination>"`, options `Accept / Actions / Stale / Claude now / Other`, every row with a preset. Anything else goes in the card's note. Sub-items ride on their parent's row. Changed 2026-12-07 from one card per item.
	- `Claude now` (added 2026-10-25) is for an item that is not a to-do for the user at all but something the agent should just do in this run. Filing it as a to-do would leave the user to do by hand the very thing they asked the review to absorb.
	- An automation idea gets the same card shape as every other item. A special card was tried and was more friction. Confirmed 2026-08-23.
- **Delete inbox files one by one, after checking each landed. Never `rm Inbox/*.md`.** A blanket delete once took two items captured that afternoon that had no card. Grep each item's text in its destination first. If in doubt, leave it. Confirmed 2026-09-27.
- An item that turns out to need a scheduled slot folds into the to-do card's closing question, not a card of its own: asked before the list is visible, it is unanswerable.

### 8a. To-dos the agent could do (optional)

One `matrix: true` card, `🤖 Claude to-dos`: one row per to-do the agent believes it could do itself, with its plan in a few words, options `Build / Change / Later / Drop`, preset `Later`. Only `Build` is a yes.

- **Say in plain words what the thing is, what is wrong and what Build would do.** A row named after a repository came back with a note that the choices made no sense. A Build with a note like that is not a yes: explain and ask again. Confirmed 2026-12-27.

### 9. Ticket confirmations

From the email search, one `["add","skip"]` card per booking not already on the calendar. **Check the event's own date on both calendars first**, not just the review window: a confirmation for a date months out is never matched otherwise. Confirmed 2026-09-13.

### 9a. Scheduled runs that failed

Nothing else tells you that an unattended run died in the night. List each task's runs since the last review: one line per failure, struck through when a later run of the same task succeeded, options `["rerun now","leave"]`. No failures, no card. Added 2026-12-07.

### 9b. Reply watch

Pick every line in `log/OPEN.md` that waits on another person, and look for a reply since its date in email and messages. One line per person: `• Sam, contract|replied 14 Dec`, `no reply (since 10 Dec)` or `!!deadline 11 Dec passed!!`. Options `["update OPEN.md","leave"]`. If an inbox could not be searched, say so on the line. A chase is only ever proposed as a draft, and never sent without an explicit go-ahead. Nothing waiting, no card. Added 2026-12-12, after three open items had gone past their date unnoticed in one week.

### 10. To-do list

One `freeform` card showing `Actions.md` in full: first a one-line count of items already ticked and just moved to `Completed todos.md`, then every open item as `- [ ]`, grouped under the file's own headings (rendered with an emoji, not raw `##`) and nesting.

- Show it with this round's inbox filings already slotted in, so the card reflects what was just decided. No "pending" flag on those lines: the user approved each one moments earlier. Confirmed 2026-10-25.
- A shopping list is the one standing list whose items are spelled out, as indented sub-lines. Other standing lists stay one line each, or disappear when empty.
- Close with "To-do hour needed?" and options that carry real slots: `["No, continue","Yes: Sat 28, 10:00-11:00","Yes: Tue 24, 20:30-21:30"]`.

### Removed cards, and why

A job-alert screening card ran for six weeks and was tuned twice before the user said they never read the source emails and did not want the question. **Before tuning how a recurring card is presented, check the user wants the question at all.**

### Closing: the next review

One `freeform` card about the occurrence **after** the one being answered now. The heading gives its date and how many days away. Below, that day's events in time order, each with start and end, with the review itself highlighted (`• → **Weekly review**|13:00-13:30`). Options `["keep as is","move to: <weekend slot>","move to: <weekday slot near the current day>"]`, plus `"quick": ["Yes", "No, instead:"]` so the one-press answer is yes. Confirmed 2026-08-23 to 2026-11-01.

### The message to a partner (optional)

If you keep a sleep plan, the last question is the ready-to-send message about it: `freeform` with a `prefill` built from the sleep matrix (one line per night, with the reason in brackets wherever the night is constrained, an apology where the plan costs them something), `mapping` so the matrix answers read as words, and `"quick": ["Don't send"]`. The answered text is the go-ahead: it is sent verbatim, edits included. A skipped or empty card sends nothing. Anything the agent composes for someone else is signed so they know it was put together by the assistant. Added 2026-11-22.

### Last card: the weekly upkeep report

If you run the weekly upkeep from [improving-workflows](../improving-workflows/SKILL.md), the very last card links to its report: heading `🧹 Weekly upkeep: N done, M need you`, body only the link, `"quick": ["I've read it","Later"]`. Look for the report when the cards launch, not in the pre-compute, since it may be written later. Never copy its items onto the card. Added 2026-12-27, replacing an email.

## Answering via the decisions skill

- One spec carries every card, informational or not, answered end to end. Confirmed 2026-07-28.
- **Launch automatically once the user engages.** Don't present text and wait to be asked for the cards. Confirmed 2026-08-17.
- **When a pre-computed spec exists, patch it, don't rebuild it.** Only the cards the update touched change. Answers are executed against a fresh fetch anyway.
- Headings are an emoji and one to four words, with no line explaining how to answer. Confirmed 2026-12-27.
- **Later cards reflect earlier answers.** Wherever a later card restates something an earlier card decides, write that line as a conditional so it shows the outcome (`{"if": {"id": "clashes", "includes": "Sat: skip the match"}, "then": "• ~~Match (H)~~|Sat (skipped)", "else": "• Match (H)|Sat 14:00"}`). Added 2026-11-22.
- Drop any card with nothing to show.
- Launch once, backgrounded, read the `--out` file, then execute.
- **Offer a dry-run walkthrough whenever a round changes card formats.** The useful UI feedback always came from seeing cards rendered, not from describing them. Offer it, don't launch it unasked. Confirmed 2026-09-05.

## After the reply

Execute everything in one pass and confirm with a short bullet list of what was created or changed.

- **An answer that names something the agent can do is the agent's task, not a reminder.** "Send the meeting link to Sam" once became a 15-minute calendar block for the user. Test: could this session do it with its tools? Then do it, showing any message to another person for an explicit go-ahead first. A reminder is for what genuinely needs the user's hands. Confirmed 2026-12-07.
- Silent maintenance, every run, no card: reset any packing lists in the vault (`[x]` to `[ ]`). Ticks on a packing list mean nothing once the trip is over.
- Then prompt for the user's own manual steps (mine: work through unread messages). Keep it to things only the user can do.

## Windows

- Past: from the last review to now, at least 7 days.
- Forward: `max(mirrored past gap, 7 days, days until the next review)`, and the fetch's own `endTime` must be that date. Confirmed twice (2026-08-06 and 2026-08-28): a clash two days past a flat 7-day window was missed because the next review had been pushed out.
- **Away for several days: the window covers the whole trip.** If a multi-day away block starts inside the window and ends after it, extend the fetch to the day after it ends, since no review happens while away. Added 2026-12-17.
- Birthdays: a flat 14 days.
- No past review found: fall back to 7 days.

## Settled

- **Answering the review by voice was tried and rejected** (2026-11-08). The cards are fast because one keystroke answers a whole question and a preset records an answer untouched. Click, speak and wait for a transcript is the opposite trade. A surface that makes the fast path slower is not a new option, however good the dictation.
- All calendar changes wait for the user's answers before being written.
