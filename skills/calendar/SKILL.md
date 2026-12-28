---
name: calendar
description: Create, edit, and cancel Google Calendar events from screenshots, pasted text, forwarded emails, or voice-note transcripts, following the user's house rules for timezone, colours, durations, titles, reminders and a shared calendar. Use whenever the user mentions calendar, events, scheduling, availability, or drops a screenshot with plans. The weekly-review and forward-to-calendar skills build on these rules.
---

# Calendar

The single source of truth for how events are made. The [weekly review](../weekly-review/SKILL.md) and [forward-to-calendar](../forward-to-calendar/SKILL.md) both follow it unchanged.

This is a template. The rules are mine, kept because they show the kind of thing worth writing down. Swap the colours, times and durations for your own, and keep the MCP section as is: those lessons cost real hours.

## Purpose

Turn whatever the user drops in (screenshots, pasted text, forwarded emails, voice-note transcripts) into calendar events. Create new events, and edit or cancel existing ones when asked.

## Tool and calendar

- Use a Google Calendar MCP, not the native Calendar app. Primary calendar unless told otherwise.
- **Parameter names are this MCP's, not the raw Google API's.** `Calendar:list_events` takes `startTime`/`endTime` (ISO 8601), not `timeMin`/`timeMax`. `Calendar:create_event` and `Calendar:update_event` take flat `startTime`/`endTime` strings, not nested `start`/`end` objects. `Calendar:search_events` takes only `query`, so narrow by time with `list_events` plus `fullText` instead. Wrong parameter names fail as a bare "Tool execution failed", which reads like an outage but is not. `Calendar:list_calendars` takes no parameters, so it succeeds regardless: never infer from it that the events endpoints are up.
- **Precondition before the first write of any session:** load the real schemas with `ToolSearch select:...create_event,...update_event` and build the call from what comes back. Never infer a parameter shape from the Google API. This is a step to perform, not a warning to remember.
- **Two failures in a row: run the discriminating test, do not retry.** List what the failing calls share that the succeeding ones do not. A real outage does not correlate with which parameters a call uses. A parameter-shape error correlates perfectly. If any parameter differs between the two groups, it is the parameters: go and read the schema.
- **Never retry an identical call more than once.** Change something (the parameters, or the diagnosis) or stop. A malformed call repeated cannot produce new information.
- Why these are preconditions and not cautions, confirmed 2026-08-28: a weekly review passed nested `start`/`end` objects to the write tools. Every write failed while reads and deletes worked, and that perfect split was reported as a partial outage, followed by batches of identical retries. The read-side version of the same trap had been written down a month earlier and read that same session. It did not generalise because it only named the read tools.
- **Before editing a recurring series' master (title, colour), list the instances that carry their own overrides and re-apply them afterwards.** Renaming a series master through this MCP overwrote every instance's custom title, and one moved instance jumped to another week. Confirmed 2026-11-22.
- If `update_event` is blocked, replace the event: create the new version, confirm it succeeded, then delete the old one. Never delete before the create is confirmed.
- Descriptions take plain newlines, not `<br>`. HTML entities are stored literally.
- **Timezone gotcha:** when a `timeZone` parameter is passed, the tool reads the clock digits of `startTime` as local time in that zone and ignores the offset in the string. If offset and zone disagree, the event lands an hour off. Make them agree, then check the returned start against what was intended. Confirmed 2026-07-22.
- **The offset a write echoes back is in the calendar's display timezone**, which follows the user when they travel. A correct write can echo as an hour off. The test: compare the returned `timeZone` and the instant, never the raw offset digits. A wrong write disagrees on the instant, a travelling calendar only on the rendering. Confirmed 2026-09-24.
- **All-day events:** pass plain UTC midnights (`2026-10-10T00:00:00Z` to `2026-10-11T00:00:00Z`). A `+01:00` offset on an all-day create lands it a day early. Confirmed 2026-08-24.
- **`update_event` cannot turn an all-day event into a timed one.** It returns success, saves the other fields and leaves the event all-day. Create the timed version, check it, then delete the old one. Confirmed 2026-12-18.
- Never add attendees or send invites unless asked.

## A shared calendar

If you share a calendar with a partner or housemate:

- Anything involving them goes on the shared calendar, in its default colour (the colour rules below are for the primary calendar).
- **Exception: anything they must not see goes on primary, with `visibility: private`.** Surprise or gift planning is about them but not an event with them. Test: would the title give the surprise away? Added 2026-10-21.
- Before creating, check whether they already added it. If so, update theirs rather than duplicating.
- **A trip goes on the shared calendar only for the days the other person is part of it.** Read their own entries first, stop at the day they leave, and keep the rest on primary even though it is the same trip. Confirmed 2026-12-18.
- Two events on different calendars for the same plan: merge into one on the shared calendar.

## Timezone and dates

- One home timezone (mine is `Europe/London`). If the content clearly implies another (a trip abroad), use that and say so.
- Resolve relative dates ("next Thursday") against today. A missing year means the next occurrence.

## Durations and default times

- Defaults: a meal 1 hour, coffee or a snack 30 min, errands and admin 30 min, sport 1 to 2 hours. Unclear type and no end time: 1 hour.
- **A meal you cook is 1.5 hours, a meal with other people 2 hours.** Confirmed 2026-10-18, after a week of meal blocks all went in at a flat hour and were resized by hand. Cooking adds the cooking, eating with people adds the sitting around afterwards.
- A date with no time becomes an all-day event only when you are away from home or it is a birthday. Anything else with a window (a delivery slot, an inspection 10:00-15:00) is a timed block. Confirmed 2026-11-22.
- Default day times: weekday breakfast 08:00-09:00, lunch 12:15-13:15 (never shortened to 30 min), dinner 18:30-20:00. Weekends shift about 2 hours later.
- Align start times to 15 minutes. Time-block tasks back to back.

## A compound event can move in half

An event whose title names two activities ("Drinks then cook together?") is two plans in one block, and a change usually hits only one of them. Before moving it, check which half the message is about, and split it. Confirmed 2026-11-05, when a whole block was moved because one person could not make the first half. The reason a plan is one entry is convenience, not that its parts stand or fall together.

## Moving one event in a chained block

A match day or a trip is a chain of back-to-back blocks (pack, travel, meet, event, after, travel home). When one link moves:

- Keep fixed-length blocks at their length and absorb the difference in travel or buffer. A meet is an hour because that is how long it takes. Confirmed 2026-09-24.
- The chain stays continuous, so the padding goes inside the elastic block.
- Travel is the elastic one: pad it, say why in the description, and match the title (`🚗 1.5h`).

## Colours (Google Calendar colorId)

| Colour | Meaning |
| --- | --- |
| Flamingo (4) | Work, research, work admin |
| Basil (10) | Generic meals eaten alone, titled `🍽️` (a specific one `🍽️ Toasties`) |
| Sage (2) | Rest, wind-down, cycling |
| Lavender (1) | Sport and exercise |
| Banana (5) | Social with friends or family, and multi-day "where I am" blocks |
| Tomato (11) | Deadlines, milestones, must-not-miss one-offs |
| Tangerine (6) | All-day on-call or duty blocks |
| none | Personal admin, errands, reminders, notes to self |

- Any meal with other people is Banana, never Basil.
- A birthday party you attend is Banana. A bare `🎂 Name` all-day marker has no colour. Tomato only for one you genuinely cannot miss.
- Remembrance dates (an anniversary of a death): all-day, yearly, free, Tomato, with the year in the title, no 🎂 (so they stay out of the birthday fetch), and one reminder the evening before so there is time to think of something to say. Added 2026-11-08.
- A solo prep block for a social plan stays colourless. Colour marks commitments involving other people, not your own to-dos. Confirmed 2026-08-06.

## Titles

- Short and human, often one or two words. Include the person for meals and social events ("Lunch Sam").
- Context goes in brackets: "Sign contract (no rush, deadline week 8)".
- 🎂 prefix for birthdays, always naming whose.
- Match the source language rather than translating.
- Venue or address in the location field whenever known, and confirm it saved (`create_event` has silently dropped it before).
- **A special version of a recurring event says so in its title** (`🧺 Sheets`, not `🧺`). The grid shows titles, not descriptions, so a detail that lives only in the description is invisible exactly when you look for it. Confirmed 2026-11-01.
- **Evenings on call:** any social event that overlaps your on-call hours is titled `☎️ <title>`, so the grid shows that the evening comes with a phone that has to stay on. Was `(ON CALL) ` until 2026-11-22, when it ate the title on a phone screen. **Write down the actual hours of a duty.** The calendar block is all-day, but if the duty only covers the evening and night, an afternoon drink gets no prefix and the last date of the block is a free evening. Confirmed 2026-12-07.

## Descriptions

- **Only what the source actually says.** Never add an action item it did not state. An inferred "bring X" reads as fact once it is in the event. Confirmed 2026-08-30.
- **Only what you will act on**: where to go, who to ask for, what happens when. Contingency detail belongs in a note, not the event.
- **Exception, trips away: the calendar is the field guide.** Everything you might need while away (phone numbers, next trains, booking references, opening hours, wet-weather backups) goes into that step's event, because on a trip you check the calendar on your phone and may not have a laptop. Optional plans get "(if we feel like it)" in the title. Confirmed 2026-11-24.

## Standing blocks

- A generic recurring dinner block is deleted on any day with a specific dinner plan. When the specific plan is itself a series, drop the generic block on every occurrence as part of creating it. Confirmed 2026-09-30.
- **The specific dinner counts on whichever calendar it lives.** Check the shared one too. Confirmed 2026-12-08: this rule already existed, but it named the block's old title and was only ever applied to the primary calendar. **A rule written against an old title or a single calendar stops firing silently when either changes, so restate it in current terms whenever you rename something.**
- Blocks that mark the end of a working day (the ride home, a wind-down) are deleted on days away and on holiday. Confirmed 2026-12-18.
- **A multi-day all-day event means you are away for those dates**, even when its title is just a name. Before creating anything home-bound on those dates, check and ask. Its description usually says when you travel. A single all-day event is a marker (birthday, term week) and carries no such meaning. Confirmed 2026-10-18.
- **A low-priority standing social block yields to a one-off plan on the same evening**, silently, as part of the create. Only ask when the two might genuinely fit together. Confirmed 2026-10-09.
- A standing instruction from an email (a check-in on certain nights, say) is scoped by what that email actually says. Re-read it before spreading it across a term. Confirmed 2026-10-26.
- A forwarded delivery or parcel notice becomes a short colourless "Parcel" block straight after the next evening commute, with no further input. Several parcels get one event.

## Reminders

- One notification 30 minutes before timed events, the morning before for all-day ones.
- **Calendar notifications may not reach you.** Set them for the record, but anything that must land at a given moment is delivered in chat or by a message instead. Confirmed 2026-08-25.
- **The default home for any "remind me" is a calendar event**: a timed 30-minute block, not all-day. Created without being asked twice. Confirmed 2026-11-03.
- Slot by kind, not by which day looks free: work chase-ups just after lunch, personal ones (tickets, bookings, own admin) in the evening after dinner. A free-looking slot inside working hours is still working hours. Confirmed 2026-08-31.
- Colour a reminder by its topic (a work chase-up is Flamingo), unless it is a movable solo prep block.

## Avoiding duplicates

- **Precondition for every create: list that day first and look for a similar event, not an identical one.** Same people, same series, same topic or the same slot all count. If one is there, enrich it rather than creating a second. Confirmed 2026-10-19, after a one-off meeting was created on top of the weekly meeting it belonged to.
- **The duplicate check only sees this calendar.** If you also have a work calendar the MCP cannot read, "nothing similar on the day" is evidence about one calendar, not about your diary. Create as normal, but say in the report that an original may already exist there. Confirmed 2026-10-19.
- If an existing event has other attendees and you are the organiser, never edit or delete it unattended: the change emails everyone. Ask instead.

## Reading the calendar

- When reporting a date range, omit routine blocks (generic meals) unless they carry a person or context.
- To find where you are on given dates, use `fullText` search for the place name rather than paging through everything: recurring birthdays and meals bury the location blocks.

## How to respond

- If the date or start time is missing or ambiguous, ask one short question. Otherwise create and confirm in one line: title, date, time, location, plus any assumption.
- Several plans in one screenshot: create each and confirm as a short list.
- For edits or cancellations, find the event, show what will change, and wait for an okay before deleting anything.
