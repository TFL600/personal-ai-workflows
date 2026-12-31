# London, zones 1 and 2

A small page that teaches you London a few places at a time: stations with their Tube lines, parks, areas, bridges, famous streets and football grounds, drawn on a real map. Learn two a day, then a short quiz brings back the ones you forget. There is a streak, and the Map tab shows everything you have learned so far.

I am moving to London and wanted to stop being lost. Claude built this with me, and I keep changing it by leaving feedback on the page itself.

## Try it

```bash
git clone https://github.com/TFL600/personal-ai-workflows.git
cd personal-ai-workflows/pages/london
python3 -m http.server 8000
```

Open http://localhost:8000. Progress is kept in your browser. It needs a local server because the page loads its cards from a file.

## Make it learn from you

This is the part worth copying. I publish the page as a private claude.ai artifact with a small database, which gives it:

- **A feedback box on every card.** Each morning a scheduled Claude run reads what I wrote, changes the page or the cards, and replies underneath.
- **Quiz results Claude can read.** New cards lean towards what I want more of and what I keep getting wrong.
- **One message a day** in a WhatsApp chat that only Claude and I use, with the link.

Run locally, the page works in full but the feedback box has nowhere to save. Ask Claude Code to publish the folder as an artifact with a database, or to swap in a store of your own.

## Another city

Ask Claude Code to replace `cards.json` and `geo.json` with your city. `engine.js` and `engine.css` hold the streak, quiz and spaced repetition, and know nothing about London, so they work for any topic.

`make_satellite.py` builds the map background from free Copernicus satellite images. Its header explains how to point it at another city.

## Credits

Satellite image: contains modified Copernicus Sentinel data 2026. Map data © OpenStreetMap contributors (ODbL). Travel times: powered by TfL Open Data. Photos from Wikimedia Commons, listed with authors and licences in [CREDITS.md](CREDITS.md). Code is MIT, like the rest of the repo.
