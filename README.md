# Personal AI workflows

Templates of the AI workflows I use to run my week: [Claude Code skills](https://docs.claude.com/en/docs/claude-code/skills), plus the hooks that let them learn.

## Why

I run my life from one personal Obsidian vault, kept in git. From it, AI agents help me with email, my calendar, messages, career applications, and the side projects I want to learn more about. I use these tools to organise my life and to keep me stimulated in a way that works for me, and I want to share that. I build them iteratively: as I use them, they improve. Key for me is that I can give feedback in the way that involves the least friction from my side. For me personally, that is voice messages, because that is the fastest way to get information out of my brain.

My real skills are full of personal preferences and private information, so they live in my private vault. What's here are templates to help you set up something similar and grow it yourself. I'd be really excited to hear feedback, suggested improvements, how you like using your own tools, or what you've built yourself.

## Featured workflows

These are close copies of skills I use every day, with the personal details taken out. The dated notes inside them are corrections I gave along the way, kept because they show how a skill grows. Swap my rules for yours.

| Workflow | What it does |
| --- | --- |
| [Weekly review](skills/weekly-review/SKILL.md) | Recaps the past week, resolves clashes, plans dinners, rest and sport for the week ahead, flags birthdays and on-call evenings, sorts the captured inbox and checks the to-do list. All of it is one window of flashcards answered with number keys in a few minutes, pre-computed the day before by a scheduled run so it opens instantly. |
| [Forward-to-calendar](skills/forward-to-calendar/SKILL.md) | Forward any WhatsApp message or email with a plan in it, and it becomes a calendar event in your style. A daily run creates the events unattended and reports back in the chat. Reply to the report to correct it, and the correction can become a rule. |
| [News digest](skills/news-digest/SKILL.md) | An every-other-day private page: short world and home news you guess at before reading, an Our World in Data style chart, a lesson about a city, and a quiz. Your thumbs, notes and quiz answers on the page are folded into a taste profile before the next issue. |
| [Daily tutor](skills/daily-tutor/SKILL.md) | A daily lesson in a chat on a topic you want to learn: a link to read yourself and three questions a summary cannot answer. You reply when you like, often by voice note, and get feedback the next morning with the next lesson. No reply, no new lesson. My topic is AI verification. |
| [Feedback reader](https://github.com/TFL600/feedback-reader) | Its own repo. Open any draft as a PDF, click where you want to comment, and speak. Transcription runs locally with whisper, so nothing leaves the machine. Speech-to-text on a laptop is now good enough that this is how I give feedback on drafts, and its whisper script is also how the workflows above read voice notes. |

## Supporting skills

| Skill | What it does |
| --- | --- |
| [calendar](skills/calendar/SKILL.md) | The house rules both calendar workflows follow: colours, durations, titles, reminders, a shared calendar, and the hard-won lessons about the Google Calendar MCP. |
| [decisions](skills/decisions/SKILL.md) | Asks a batch of decisions as flashcards in a small browser window, answered with number keys. Single picks, multi-selects, a whole week on one card, and cards that update from earlier answers. The weekly review is built on it. Stdlib Python, nothing leaves the machine. |
| [log](skills/log/SKILL.md) and [improving-workflows](skills/improving-workflows/SKILL.md) | The feedback loop. log is boring but very important: it lets your personal vault learn from everything you do, so your AI system feels more and more like a personal assistant that really knows you. Every session leaves a short record of what is still open, what happened outside the repo and what was learned, and the next session starts by reading it. improving-workflows reads that record every few sessions and proposes what should become a skill next. |
| [tomd](skills/tomd/SKILL.md) | AI agents work most naturally with clean text such as markdown, so whatever arrives (a web page, PDF, Word file, deck or spreadsheet) is converted to complete markdown first. Full text, never a summary. |

## Hooks

A hook is a small script that Claude Code runs on an event, such as a session starting or the agent finishing a reply. It can add context or an instruction to the conversation. These hooks never edit files themselves: they tell the agent what to write, and the agent does the writing.

| Hook | Event | Why |
| --- | --- | --- |
| [session-start.sh](hooks/session-start.sh) | SessionStart | Loads `log/OPEN.md` and the tail of `log/WORKLOG.md`, so every session starts knowing what is unfinished and what happened recently. |
| [log-breadcrumb.sh](hooks/log-breadcrumb.sh) | Stop | Every few turns that changed something, asks the agent to update the three log files before it stops. This is what keeps the log current without you thinking about it. |
| [improving-workflows-tick.sh](hooks/improving-workflows-tick.sh) | SessionStart | Counts sessions and every fifth one asks the agent to offer an improving-workflows review at a natural break. |

They need `jq`, and the repo they run in needs to be a git repository.

## What the workflows assume

- A Google Calendar MCP (all calendar skills) and a Gmail MCP (forward-to-calendar, the weekly review's ticket check).
- A messaging app with an MCP server for the chat-based workflows. I use [Beeper](https://www.beeper.com), which bridges WhatsApp, Instagram and other networks into one desktop app with a local API and MCP server. Each skill says which tools it calls.
- Scheduled tasks in the Claude desktop app for the unattended runs (the review's pre-compute, the event queue, the digest, the tutor). They fire while the app is open and the laptop is awake.
- A vault layout like mine: an `Inbox/` folder with one file per captured item, an `Actions.md` to-do list, and `log/`, `news/` and `tutor/` folders. Rename to taste.

## Install

```bash
git clone https://github.com/TFL600/personal-ai-workflows.git
mkdir -p ~/.claude/skills
cp -R personal-ai-workflows/skills/* ~/.claude/skills/
```

Or symlink single skills into `~/.claude/skills/` to keep them updatable with `git pull`.

For the hooks, in the repo or vault where you want them:

```bash
mkdir -p .claude/hooks log
cp personal-ai-workflows/hooks/*.sh .claude/hooks/
touch log/OPEN.md log/WORKLOG.md log/NARRATIVE.md
echo ".claude/state/" >> .gitignore
```

Then merge the `hooks` block of [settings.example.json](settings.example.json) into `.claude/settings.json`.

## Related

- [feedback-reader](https://github.com/TFL600/feedback-reader): click-to-dictate feedback on PDFs, with local whisper transcription.
- [EditComments](https://github.com/TFL600/EditComments): a macOS menu-bar app for marking up drafts with review comments, keyboard only.

MIT licence.
