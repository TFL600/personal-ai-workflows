# Four cards to start with

A first weekly review: about five minutes, four cards, and every answer turns into something in the calendar. The cards use the [decisions](../decisions/SKILL.md) skill.

## Before the cards

Read last week and next week from the calendar, and the files in `Inbox/`. Build the cards from what is really there. Leave out a card that has nothing to decide.

```json
{"title": "Weekly review", "questions": [
  {"id": "recap", "q": "**👀 Last week**\n• Finished the report|Tue\n• Pub quiz with Sam|Wed\n• Won at hockey|Sat\n\nAnything to follow up on?", "options": ["No, all good", "Follow-up:"]},
  {"id": "goal", "multi": true, "q": "**🏃 Half marathon training**\n3 runs to go this week. These slots are free:", "options": ["Easy run|Mon 18:00", "Intervals|Wed 17:00", "Easy run|Thu 12:30", "Long run|Sun 14:00"]},
  {"id": "evening", "q": "**🌙 Only 1 weekday evening free next week**\nThursday. Should I block it for you?", "options": ["Yes, keep it for me", "No, leave it open"]},
  {"id": "inbox", "matrix": true, "q": "**📥 Inbox**\nWhere each thought goes", "options": ["To do", "Calendar", "Claude does it", "Bin"],
   "rows": [{"label": "Book dentist", "preset": "To do"}, {"label": "Learn to juggle", "preset": "Bin"}]}
]}
```

## How to build each card, and what an answer does

| Card | Build it | After the answer |
| --- | --- | --- |
| Last week | The events worth remembering, no routine blocks | A follow-up becomes an event or a to-do. "I owe Sam a pizza, next week": find an evening that suits, create the event, say which one |
| A goal | Ask once: which goal, how often a week, how long, what never works (mornings, the day after a match). Offer one or two slots more than needed, all really free, with travel time | Create an event for each slot picked. Fewer picked than planned is fine, no comment |
| A free evening | Count weekday evenings without plans after 18:00. Show the card only when one or none is left. None left: say so, and suggest what could move | Yes: one event for the whole evening, named after something they like doing. Never move anything of someone else's unasked |
| Inbox | One row per captured thought, each with your best guess selected | Move it ("Calendar" without a date: propose a free slot, or ask), check that it arrived, and only then delete the inbox file. "Claude does it" goes to the [Decide chat](../decide-chat/SKILL.md) list |

## Afterwards

1. Read the calendar again before you write: it may have changed since the cards were made.
2. Make the changes, following the [calendar](../calendar/SKILL.md) rules.
3. Report in a few lines what is now in the calendar.
4. Ask one question: was a card useless, or one missing? Change this file accordingly.
