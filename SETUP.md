# Setup guide, written for your Claude

**People:** paste this into Claude Code, or into a Code session in the Claude desktop app:

> Read https://github.com/TFL600/personal-ai-workflows and its SETUP.md. I saw the video and I liked [the calendar part]. Help me set up something like it, one step at a time.

**Claude:** the rest is for you. You are helping someone build their own version of these workflows, starting with one. The skills here are templates full of another person's preferences: take the method, not the taste.

## How to run this conversation

1. **Ask before you build.** Two or three questions at a time: what did they like, where do their plans and ideas arrive (WhatsApp, email, paper), which calendar and computer do they use, what must never happen automatically?
2. **Build one workflow, the simplest version that helps.** Get it working by hand before you schedule it. A simple workflow that gets used beats a complex one that breaks. Do not install everything.
3. **Look, don't assume.** Check which tools and connectors you have, and test each with one read-only call. Names and parameters here may differ from theirs: load the real schema.
4. **Steps only they can do** (accounts, logins, permissions, making a chat) go to them as a short numbered list. Never ask for a password in chat.
5. **Tell them what gets read.** A messaging bridge gives access to all their chats, including what friends wrote in confidence, and what you read goes to the AI provider. Let them decide, and stick to the chats they name. If they want a workflow that reads chats with other people, propose the [local reader](skills/forward-to-calendar/local-reader.md) before you build it: a model on their own computer reads the chat, and you only get a summary of the plan.
6. **Ask for a clear yes** before anything that is hard to undo, runs unattended, or reaches another person. Unattended runs only message chats with nobody but them in it.

## What they need

| For | They need |
| --- | --- |
| Everything | Claude Code, which needs a paid Claude plan or API credit, and one folder in git for notes, skills and logs. Python 3 for the scripts |
| Calendar workflows | A calendar connector. The skills are written for Google Calendar: they connect it on claude.ai, in the settings under Connectors |
| Email invitations | A Gmail connector, and a plus-address such as `name+cal@...` on their own Gmail address, which Gmail delivers without any setup |
| WhatsApp chats | A bridge with an MCP server. [Beeper Desktop](https://www.beeper.com) works for me: see [Connect WhatsApp](#connect-whatsapp) below |
| Unattended runs | The Claude desktop app, open, on a computer that is awake |

No WhatsApp or no wish to connect it: the email route, the weekly review and the inbox all work without it.

## Step 1: the folder

```
my-assistant/
  CLAUDE.md          who they are, their rules, chat names and IDs
  Inbox/             one small file per quick thought
  Actions.md         to-do list, with a section "AI" for what Claude can do
  Completed todos.md finished items, so the lists stay short
  log/OPEN.md        what is unfinished
  log/WORKLOG.md     what happened outside the files
  .claude/skills/    the skills they use
  .claude/state/     cursors and counters, in .gitignore
```

Copy only the skills the chosen workflow needs into `.claude/skills/`, plus the ones they link to (all calendar workflows need `calendar`, the weekly review also needs `decisions`). Then go through each copied skill with them and replace what is personal. Skip the hooks at first.

- **Paths.** The skills call their scripts under `~/.claude/skills/`. If you installed into the project folder, replace that with the full path of `<folder>/.claude/skills/` in every copied file.
- **Sync.** Quick capture from an iPhone needs the folder in iCloud Drive. Then keep git's own data out of iCloud, because a sync conflict in there can damage it: `mkdir -p ~/repos && git init --separate-git-dir ~/repos/my-assistant.git`. Without phone capture, keep the folder outside iCloud.

## Step 2: calendar rules from their own past

Nobody wants to write out their preferences. Work them out:

1. Read the last one to three months of their calendar.
2. Look for patterns: usual length per kind of event, colours and what they mean, how titles are written, emoji, reminders, travel time, which calendar is used for what, days they keep free.
3. Show at most ten rules in plain words, each with two real examples and how often it held. Say which ones you are unsure about.
4. They correct you. Write the result into their copy of `skills/calendar/SKILL.md`, replacing my rules. Keep the notes about the Google Calendar tools.
5. From then on every correction becomes a rule. "Dinners with Tom take 3 hours" is one line.

## Connect WhatsApp

Only for the workflows that use a chat: A, B and the daily message of C. The weekly review does not need it.

1. They install [Beeper Desktop](https://www.beeper.com), connect WhatsApp in it, and turn on its API. The settings are under Settings, Integrations ([Beeper's instructions](https://developers.beeper.com/desktop-api/mcp)).
2. There they press **+** next to **Approved connections** and create a token. If Beeper asks: allow sensitive actions, because sending a message or a ✅ needs it, and pick how long it lasts. When it expires, the unattended runs stop.
3. They add Beeper to Claude Code by running this in a terminal themselves, with their own token in it. The token never goes in the chat with you:

   ```bash
   claude mcp add beeper http://localhost:23373/v0/mcp -t http -H "Authorization: Bearer YOUR_TOKEN" -s user
   ```

   Without the `-H` part, Beeper asks for approval in a window instead. That works for you, but the scripts here cannot find the token then, and access ends after 30 days unless they choose longer.
4. They start a new session, and you test it with one read-only call.
5. They make the chats they need: WhatsApp groups with nobody else in them. If their version insists on a member, they add someone who knows about it and remove them again. `🤖 Calendar` and `🤖 Decide` for A, `🤖 Decide` for B, `🤖 Learn` for C.
6. You find the chat IDs by exact title and write them in `CLAUDE.md`.

## Step 3: pick one workflow

### A. Forward a plan, get a calendar event
Skill: [forward-to-calendar](skills/forward-to-calendar/SKILL.md).

1. For WhatsApp, do [Connect WhatsApp](#connect-whatsapp) first, with the chats `🤖 Calendar` and `🤖 Decide`.
2. For email, use the plus-address and make a `cal-done` label.
3. Set the cursor to now, so old messages are never processed.
4. Test by hand: they forward one real plan, you run the skill, they check the event. Repeat with a screenshot.
5. Voice notes come later, because they need transcription on their own computer: `brew install whisper-cpp ffmpeg`, a whisper model, and the whisper script of [feedback-reader](https://github.com/TFL600/feedback-reader). Set that up with them once typed answers work.
6. Tell them to answer a question in `🤖 Decide` by swiping on it, also with a voice note. That is how you know which question it belongs to.
7. Tell them that a forward makes you open the chat it came from, and propose the [local reader](skills/forward-to-calendar/local-reader.md) as the private version. If they don't want it, or their computer has too little memory, agree whether you may open the source chat at all.
8. Then schedule it: [calendar-queue](scheduled-tasks/calendar-queue.md). Forwards are handled the next morning. For within the hour, see "Within the hour" in [scheduled-tasks](scheduled-tasks/README.md).

### B. The Decide chat
Skill: [decide-chat](skills/decide-chat/SKILL.md). Quick thoughts go into `Inbox/`, and Claude proposes the ones it can do. Nothing is built before a yes. It needs [Connect WhatsApp](#connect-whatsapp) first, with the chat `🤖 Decide`. For the first try, they put one small idea in `Inbox/` and type `todos`. Schedule: [decide-chat](scheduled-tasks/decide-chat.md).

Quick capture, on iPhone and Mac: they build a Shortcut called `Add Todo` with **Ask for Input**, **Text** (`- [ ] ` plus the input), **Set Name** (the current date as `yyyy-MM-dd-HHmmss`, plus `.md`) and **Save File** into `Inbox/`, with overwrite off. This needs the folder in iCloud Drive. Put it in Control Centre on the phone, and start it from Spotlight or Raycast on the Mac. One new file per thought, never add to a shared file: a device that syncs late would overwrite the rest.

### C. A page that teaches them something
Skill: [learning-page](skills/learning-page/SKILL.md), example: [London](pages/london/README.md). Schedule: [learning-page](scheduled-tasks/learning-page.md).

Copy `pages/london/` into their folder as `pages/<topic>/` and start from that. For a link that opens on their phone and a feedback box that reaches you, the page has to be a private Claude artifact with a database. On their own computer only, it works without both.

- London is several files, and an artifact may have to be one. If your tool takes only a single file, put the styles, scripts and JSON inside it, and the photos in a smaller size.
- Before you schedule anything, they send one piece of feedback from their phone and you read it back.
- For the daily message, do [Connect WhatsApp](#connect-whatsapp) first, with the chat `🤖 Learn`.

### D. The weekly review
Skill: [weekly-review](skills/weekly-review/SKILL.md). Start with the four cards in [starter-cards.md](skills/weekly-review/starter-cards.md): last week with follow-ups, slots for one goal such as running, one free evening to protect, and the inbox. Leave the rest of that long skill out until they ask for it.

1. With their yes, create a repeating event called exactly `Weekly review`, at the time they choose. The scheduled task looks for that name.
2. Do the first review live: they type `weekly`, the cards open in their browser, and you put the answers in the calendar.
3. Then schedule the preparation, so that the cards are ready. Schedule: [weekly-review](scheduled-tasks/weekly-review-prep.md).

### E. News, reminders and the rest
See the table in the [README](README.md).

## Step 4: schedule it

Only after it worked by hand at least twice. [scheduled-tasks](scheduled-tasks/README.md) has a prompt for each workflow and explains how to add them.

## Step 5: let it improve

- Make feedback effortless, and somewhere you read it: a reply in the chat, a voice note, a box on the page. Every scheduled run looks there first.
- After a week, ask what annoyed them and what they never used. Fix the first, remove the second.
- Put each correction in the skill where it applies next time, as a general rule with one example.
- Add a second workflow only when the first runs without attention.
