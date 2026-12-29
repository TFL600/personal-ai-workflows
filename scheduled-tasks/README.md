# Scheduled tasks

Prompts for the unattended runs. In a session of the Claude desktop app, ask: "Make a scheduled task from this file, daily at 07:45, in my assistant folder." Claude fills in the `<...>` parts first.

| Task | When | What it does |
| --- | --- | --- |
| [calendar-queue](calendar-queue.md) | Daily, early | Turns forwarded messages and emails into calendar events |
| [decide-chat](decide-chat.md) | Daily, early | Builds what was agreed. On Wednesdays it reports and asks |
| [learning-page](learning-page.md) | Daily, early | Reads feedback, improves the page, adds cards, sends the link |
| [weekly-review-prep](weekly-review-prep.md) | Daily, early | Prepares the review when there is one within 24 hours |
| [news-digest](news-digest.md) | Fridays, 16:00 | Writes the week's issue and sends the link |

## Good to know

- They run only while the desktop app is open and the computer is awake. A missed run starts at the next wake.
- Do one run by hand while the person watches ("Run now"), and choose "always allow" for the tools it needs: calendar, messages, email. An unattended run cannot answer a permission question.
- A run that finds nothing to do still costs tokens. When several tasks run each morning, combine them: one task runs a small script that decides which have work, then does only those.
- Every prompt says what to do on failure, and never lets a run message another person.

## Within the hour

A forwarded plan is normally handled the next morning. To have it in the calendar within the hour, let a timer run [queue-gate.py](../skills/forward-to-calendar/scripts/queue-gate.py). It checks the chat without using tokens, and starts Claude only when there is a new message. Try it first with `--dry-run`, after one run of the skill by hand. Replace `~/my-assistant` with your real folder:

```bash
S=~/my-assistant/.claude/skills/forward-to-calendar/scripts
export QUEUE_VAULT=~/my-assistant
export QUEUE_FETCH="python3 \"$S/beeper.py\" call list_messages '{\"chatID\": \"<calendar chat ID>\"}'"
export DECIDE_FETCH="python3 \"$S/beeper.py\" call list_messages '{\"chatID\": \"<decide chat ID>\"}'"
python3 "$S/queue-gate.py" --dry-run
```

Put those lines, without `--dry-run`, in `queue-check.sh` in your folder. For the timer I use [Hammerspoon](https://www.hammerspoon.org), because background agents of macOS cannot read a folder in iCloud. In `~/.hammerspoon/init.lua`:

```lua
queueTimer = hs.timer.doEvery(3600, function()
  queueTask = hs.task.new("/bin/bash", nil, { os.getenv("HOME") .. "/my-assistant/queue-check.sh" })
  queueTask:start()
end)
```

The script finds Beeper's token if you added Beeper to Claude Code with a token ([Connect WhatsApp](../SETUP.md#connect-whatsapp)). Otherwise put `export BEEPER_TOKEN=...` in `queue-check.sh`, and add that file to `.gitignore`.

It uses `claude -p`, which has its own login: run `claude` once in a terminal and sign in. If `claude` is not found, set `CLAUDE_BIN` to its full path.
