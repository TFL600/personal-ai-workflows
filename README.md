# Personal AI workflows

Templates of the AI workflows I use to run my week: [Claude Code skills](https://docs.claude.com/en/docs/claude-code/skills), plus the hooks that let them learn.

**Video (5 min):** [How I organise my life with Claude Code in WhatsApp](https://youtu.be/X_ok0OctZJI)

## Start here

Give this link to your Claude and tell it what you liked:

> Read https://github.com/TFL600/personal-ai-workflows and its SETUP.md. I liked [the calendar part]. Help me set up something like it, one step at a time.

[SETUP.md](SETUP.md) walks your Claude through it: what you need, how to get your calendar rules from your own past calendar, one workflow to begin with, and the [scheduled tasks](scheduled-tasks/README.md) that make it run by itself. Start with one. A simple workflow you use beats a complex one that breaks.

## Why

I run my life from one personal Obsidian vault, kept in git. From it, AI agents help me with email, my calendar, messages, career applications, and the side projects I want to learn more about. I use these tools to organise my life and to keep me stimulated in a way that works for me, and I want to share that. I build them iteratively: as I use them, they improve. Key for me is that I can give feedback in the way that involves the least friction from my side. For me personally, that is voice messages, because that is the fastest way to get information out of my brain.

My real skills are full of personal preferences and private information, so they live in my private vault. What's here are templates to help you set up something similar and grow it yourself. I'd be really excited to hear feedback, suggested improvements, how you like using your own tools, or what you've built yourself.

## Featured workflows

These are templates written from skills I use, with the personal details taken out. The dated notes inside them are corrections I gave along the way, kept because they show how a skill grows. Swap my rules for yours.

| Workflow | What it does |
| --- | --- |
| [Weekly review](skills/weekly-review/SKILL.md) | Recaps the past week, resolves clashes, plans dinners, rest and sport for the week ahead, flags birthdays and on-call evenings, sorts the captured inbox, shows who still owes you a reply and which scheduled runs failed, and checks the to-do list. All of it is one window of flashcards answered with number keys in a few minutes. A scheduled run prepares it the day before, and a quick update picks up what changed since. |
| [Forward-to-calendar](skills/forward-to-calendar/SKILL.md) | Forward any WhatsApp message or email with a plan in it, and it becomes a calendar event in your style, with a ✅ on the forward as the only confirmation. If something is unclear, one question arrives in a separate decisions chat, and your answer can become a rule. A small script checks for new messages every hour and starts Claude only when there is one. I am testing a [local model](skills/forward-to-calendar/local-reader.md) that reads the chats, so that Claude only gets a summary of the plan. |
| [Decide chat](skills/decide-chat/SKILL.md) | Quick thoughts go into an inbox. Claude picks out the ones it can do, proposes a plan in a chat, and builds only what I agree to. I answer when I feel like it, often by voice note. |
| [News digest](skills/news-digest/SKILL.md) | A private page every Friday with the week's biggest stories: short world and home news you guess at before reading, an Our World in Data style chart, and a geography quiz. Your thumbs, notes and quiz answers on the page are folded into a taste profile before the next issue. |
| [Learning page](skills/learning-page/SKILL.md) | A page that teaches you something bit by bit and changes with your feedback: say what is wrong or missing today, and it is in the page tomorrow. |
| [London page](pages/london/README.md) | A page that teaches me London before I move there: two places a day on a map, then a quiz that brings back what I forgot. You can run it on your own laptop in a minute. My private copy has a feedback box that Claude reads every morning, so it changes as I use it. |
| [Daily reminder](scripts/daily-reminder/README.md) | A nudge on WhatsApp once a day, with a score that goes up when you react with 👍. Mine is for flossing. A plain script, so no agent and no tokens. |
| [Daily tutor](skills/daily-tutor/SKILL.md) | *I no longer run this one myself: small learning pages with a quiz and a streak replaced it.* A daily lesson in a chat on a topic you want to learn: a link to read yourself and three questions a summary cannot answer. You reply when you like, often by voice note, and get feedback the next morning with the next lesson. No reply, no new lesson. My topic is AI verification. |
| [Feedback reader](https://github.com/TFL600/feedback-reader) | Its own repo. Open any draft as a PDF, click where you want to comment, and speak. Transcription runs locally with whisper, so nothing leaves the machine. Speech-to-text on a laptop is now good enough that this is how I give feedback on drafts, and its whisper script is also how the workflows above read voice notes. |

## Supporting skills

| Skill | What it does |
| --- | --- |
| [calendar](skills/calendar/SKILL.md) | The house rules both calendar workflows follow: colours, durations, titles, reminders, a shared calendar, and the hard-won lessons about the Google Calendar MCP. |
| [decisions](skills/decisions/SKILL.md) | Asks a batch of decisions as flashcards in a small browser window, answered with number keys. Single picks, multi-selects, a whole week on one card, and cards that update from earlier answers. The weekly review is built on it. Stdlib Python, nothing leaves the machine. |
| [log](skills/log/SKILL.md) and [improving-workflows](skills/improving-workflows/SKILL.md) | The feedback loop. log is boring but very important: it lets your personal vault learn from everything you do, so your AI system feels more and more like a personal assistant that really knows you. Every session leaves a short record of what is still open and what happened outside the repo, and the next session starts by reading it. Lessons go straight into the skill where they will be used. improving-workflows reads that record in a weekly unattended run, which also tidies up small things itself and leaves one page saying what it did and what needs a yes. |
| [tomd](skills/tomd/SKILL.md) | AI agents work most naturally with clean text such as markdown, so whatever arrives (a web page, PDF, Word file, deck or spreadsheet) is converted to complete markdown first. Full text, never a summary. |

## Hooks

A hook is a small script that Claude Code runs on an event, such as a session starting or the agent finishing a reply. It can add context or an instruction to the conversation. These hooks never edit files themselves: they tell the agent what to write, and the agent does the writing.

| Hook | Event | Why |
| --- | --- | --- |
| [session-start.sh](hooks/session-start.sh) | SessionStart | Loads `log/OPEN.md` and the tail of `log/WORKLOG.md`, so every session starts knowing what is unfinished and what happened recently. |
| [log-breadcrumb.sh](hooks/log-breadcrumb.sh) | Stop | Every few turns that changed something, asks the agent to update the two log files before it stops, and to write any lesson into the skill it belongs to. This is what keeps the log current without you thinking about it. |
| [wait-for-lid.sh](hooks/wait-for-lid.sh) | UserPromptSubmit | Optional, for Mac laptops. Holds a scheduled run while the lid is closed on battery, where it would otherwise crawl along in brief background wakes and time out. Prompts you type yourself are never held. |

They need `jq`, and the repo they run in needs to be a git repository.

There used to be a fourth, which counted sessions and offered a workflow review every fifth one. I never took up the offer, so the review now simply runs once a week.

## Not everything needs an agent

The most useful lesson from running this for a few months: **if a job needs no judgement, make it a plain script.** Every agent session spends tokens on starting up before it does anything (around 70,000 in my setup), so a scheduled run that only finds out there is nothing to do is pure waste. A fixed daily reminder or a backup is a script. For work that does need judgement, let a script look first and start the agent only when there is new input: a new message in the queue, a reply to a question, a review coming up within a day. [queue-gate.py](skills/forward-to-calendar/scripts/queue-gate.py) is an example. Two things to watch: a gate only knows the inputs you told it about, and a script that dies says nothing, so have something check that they are all still alive.

## What the workflows assume

- A Google Calendar MCP (all calendar skills) and a Gmail MCP (forward-to-calendar, the weekly review's ticket check).
- A messaging app with an MCP server for the chat-based workflows. I use [Beeper](https://www.beeper.com), which bridges WhatsApp, Instagram and other networks into one desktop app with a local API and MCP server. Each skill says which tools it calls.
- Scheduled tasks in the Claude desktop app for the unattended runs (the review's pre-compute, the event queue, the digest, the tutor). They fire while the app is open and the laptop is awake.
- An explicit yes before any message goes to another person. Unattended runs only message chats with nobody but you in them.
- A vault layout like mine: an `Inbox/` folder with one file per captured item, an `Actions.md` to-do list, and `log/`, `news/` and `tutor/` folders. Rename to taste.

## Install by hand

The easy way is [SETUP.md](SETUP.md). To copy everything yourself:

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
touch log/OPEN.md log/WORKLOG.md
echo ".claude/state/" >> .gitignore
```

Then merge the `hooks` block of [settings.example.json](settings.example.json) into `.claude/settings.json`. Leave out the `UserPromptSubmit` part if you are not on a Mac laptop.

Updating from an earlier version: the hooks now take two arguments instead of three, so replace the scripts and the settings block together, and delete `improving-workflows-tick.sh`.

## Related

- [feedback-reader](https://github.com/TFL600/feedback-reader): click-to-dictate feedback on PDFs, with local whisper transcription.
- [EditComments](https://github.com/TFL600/EditComments): a macOS menu-bar app for marking up drafts with review comments, keyboard only.

MIT licence.
