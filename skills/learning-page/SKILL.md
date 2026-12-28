---
name: learning-page
description: Builds and maintains a small page that teaches the user something they are interested in, with a few new cards a day, a quiz and a streak. Every day it reads the user's feedback, fixes and improves the page, adds cards and sends the link in a chat. Use when the user wants to learn a topic bit by bit, or gives feedback on a learning page.
---

# Learning page

Two new things a day, a short quiz, and a message with the link. What keeps it alive is the feedback: a mistake or an idea typed today is in the page tomorrow.

The [London page](https://github.com/TFL600/personal-ai-workflows/tree/main/pages/london) is a working example. Its `engine.js` and `engine.css` hold the streak, the quiz with spaced repetition and the feedback box, and can be reused for another topic.

## Set up

1. Ask what they want to learn, why, what they know already, and how many minutes a day they have.
2. Start with 10 to 15 cards and one kind of quiz question. Let them try it before you add more.
3. Decide where it lives:
	- **As a private Claude artifact with a database**, if your tools offer that. Then it opens on the phone, and progress and feedback are saved where you can read them. Read the tool's own guide first, and test that feedback typed on the phone really arrives before you promise it. `engine.js` keeps one document per person:

	| Document | Holds | Written by |
	| --- | --- | --- |
	| `progress/<person>` | What they learned and how the quiz goes | The page |
	| `feedback/<person>` | `{items: [{kind, text, at, tab, card}]}` | The page, read by you every day |
	| `replies/<person>` | `{items: {"<at of the feedback>": "<your answer>"}}`, shown under it | You |
	| `cards/<id>` | New cards, same fields as in `cards.json`, plus `order` | You |

	- **On their own computer**, opened in a browser. Progress is saved in that browser only and the feedback box reaches nobody, so feedback comes through the chat.
4. Either way, they can also just reply in the chat, for example `🤖 Learn`.

## The daily run

1. **Read feedback** since the last run, from the page's database and from replies in the chat. Keep the time of the last item read in `.claude/state/learning-page.json`.
2. **Act on it now.** A mistake is fixed. An idea is built if it is small, and otherwise gets an answer. Then ask what would have prevented the mistake, and add that to **Learned**.
3. **Add cards** when fewer than 6 unseen ones are left. Follow what they get wrong and what they ask about.
4. **Check before publishing.** Open the page and click through one card and one question. Look at every new photo, and check every fact at a source.
5. **Send one short message** with the link and a reason to click. If feedback was handled, say so: "Fixed the Holland Park photo. Today: the bridges you asked for." Then set a chat reminder one minute ahead: a message from their own account raises no notification.

## Learned

- **Look at every photo.** The first photo for Holland Park was the lead image of its encyclopedia page: an embassy building nearby. A picture that comes with the right name can still show the wrong thing.
- **One message a day, not one per page.**
- **Extra work today should count for tomorrow.** Otherwise a busy day breaks the streak, and then they stop.

## Sharing it

Sending the link to a friend is the user's own decision and their own message. Give each person their own progress. Keep private things, such as friends' addresses, out of the page.
