# Let a local model read the chats

Optional, and worth proposing to anyone who connects a chat app. Without it, Claude opens the chat a forward came from, and everything it reads there goes to the AI provider, friends' voice notes included. With it, a model on the user's own computer reads the chat, and Claude only gets a short summary of the plan.

**Status:** I started testing this on 31 December 2026, side by side with my normal queue. I have not switched yet. On 30 of my past forwards, Claude got the day right 25 times from the summary alone, scored against what it had made of the full chat.

## What Claude still sees

Who, what, when and where, because that is the event. Not the rest of the conversation. Phone numbers and email addresses are masked by the script.

## What it needs

- [Ollama](https://ollama.com) with a model that fits in memory. I use `gemma4:12b` (a 7.7 GB download) on a Mac with 18 GB. In early tests a smaller one (`gemma3:4b`) did clearly worse.
- Whisper on the same computer for voice notes, see [feedback-reader](https://github.com/TFL600/feedback-reader).
- The computer awake, with the chat app open. A forward takes about 25 seconds.

## How it fits together

Claude never calls the local model. A plain script does, and it calls Claude last:

1. A timer starts the script, which looks for new forwards.
2. The script finds the original chat through the chat app's local API, takes the messages around the forward, and transcribes nearby voice notes on the computer.
3. It asks the local model for **quotes** about the plan, and drops any quote that is not word for word in the chat.
4. It asks the local model to **rewrite** those quotes as a neutral summary, with the day and time words left exactly as written.
5. It checks the summary against the quotes: every quoted word, number, sent date and name has to be in them. If not, Claude gets the checked quotes instead.
6. It starts Claude without tools (`claude -p --tools ""`) and gives it only the summary. Claude works out the date and applies the calendar rules.

So the user forwards one message, and no longer needs to add screenshots or voice notes for context.

## Setting it up with someone

1. Ask which chats Claude may read directly. Chats with only themselves in them are usually fine. Keep that as an **access list**, not a block list: a new chat is then private by default. The queue chat is the exception, because the forwards in it are friends' messages.
2. Ask whether any chat should never be opened, not even by the local model, and enforce it in the script that reads chats. A line in a prompt is not enough.
3. Test on their own past forwards, and compare with what Claude made of the full chat at the time. Do not score against the calendar, because people edit events later.
4. Run it next to the normal queue for a week or two, without letting it touch the calendar. Then they decide.
5. On the switch, take the chat tools away from the Claude run that makes the events. Otherwise it can still open the chats.

## What went wrong in my tests

- **With nothing to go on, the model made up a whole plan.** Stop when there are no quotes, and always check the summary.
- **Sent dates in front of each message** were copied as the date of the plan. Put them as a heading above each day's messages.
- **"Describe the plan without the date"** made it drop words such as "tomorrow". Never tell it to leave a date out.
- **"Do not copy" was ignored** while it was picking quotes. Pick first, rewrite in a second step.
- **Small models are poor at working out dates.** Let them pass on "next Friday" and the sent date, and leave the reasoning to Claude.
- Keep the chat text and the quotes out of git and cloud folders, and out of the logs.
