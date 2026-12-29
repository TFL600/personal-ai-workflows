# Daily reminder on WhatsApp

A small script that texts you once a day in a chat of your own, keeps score when you react with 👍, and takes breaks so you do not stop noticing it. Mine tells me to floss.

There is no AI in it. Claude wrote it, and since the job needs no judgement, a plain script does it for free.

1. Install [Beeper](https://www.beeper.com), connect WhatsApp, and turn on the API under Settings, Integrations.
2. Make a WhatsApp group with only you in it. Ask Claude Code or Codex for its chat ID, or look it up through the Beeper API.
3. Copy `config.example.json` to `config.json` and fill it in.
4. Try it with `python3 daily_reminder.py --dry-run`.
5. Run it every evening with cron, launchd or Task Scheduler. For cron: `30 21 * * * BEEPER_TOKEN=... python3 /path/to/daily_reminder.py`

On a Mac, keep the folder outside iCloud: background jobs are not allowed to read files there.
