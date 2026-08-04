# Signal Deck (mobile app)

A Tinder-style swipe deck for the trend-scraper's output: one trending
AI-x-marketing signal per card, swipe or tap pass/save, tap the card for the
full write-up, "why it matters," a signal-strength readout, and links to
original sources.

**Live version:** published as a Claude Artifact — open it on your phone and
use the browser's "Add to Home Screen" for an app-like icon. Ask in the
Claude session that built this for the current URL, or re-run the publish
step below.

## Structure

- `index.html` / `styles.css` / `app.js` / `data.js` — the actual source,
  split into normal files so they're easy to edit.
- `fonts/` — the three self-hosted typefaces (Big Shoulders Display,
  Newsreader, IBM Plex Mono), used because the CSP that Artifacts run under
  blocks font CDNs.
- `build.js` — inlines the fonts as base64 and flattens everything into one
  file at `dist/signal-deck.html` (gitignored — regenerate, don't commit).

## Updating the cards

Edit `data.js`. Each signal needs: `ticker`, `category`, `headline`, `dek`,
`body`, `whyItMatters`, `metrics` (`reach`/`velocity`/`relevance`/
`crossPlatform`, each 0-5), and a `sources` array of `{ label, url }`. Order
in the array is the rank shown on the card ("RANK 01/05" etc).

The natural workflow: run `trend-scraper` (`../trend-scraper`) to get a
fresh ranked digest, pick the top signals, write the "why it matters" /
metrics by hand (or with `--insights`), and drop them into `data.js`.

## Rebuilding and republishing

```bash
cd mobile-app
node build.js          # writes dist/signal-deck.html
```

Then republish `dist/signal-deck.html` as a Claude Artifact (same file path
= same URL, so the link on your phone keeps working).

## Local preview

```bash
cd mobile-app
python3 -m http.server 8080
# open http://localhost:8080
```

Saved/passed state persists in `localStorage`, so reopening the app resumes
where you left off. Use the reset button on the "Dispatch Complete" screen
to replay the deck.
