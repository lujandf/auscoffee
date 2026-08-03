# trend-scraper

A small bot that scans Reddit, Hacker News, and X/Twitter for signals
relevant to an AI-and-marketing beat, scores them by engagement, velocity
(how fast they're rising, not just how big), topical relevance, and
cross-platform confirmation, and prints a ranked top-N list.

## Why these sources / this scoring

- **Reddit** and **Hacker News** are free and keyless (read-only public
  endpoints), so the tool works out of the box.
- **X/Twitter** requires a developer bearer token - the platform no longer
  offers free programmatic search. Without `TWITTER_BEARER_TOKEN` set, that
  source is skipped and the rest of the pipeline still runs.
- A raw upvote count rewards old, already-viral posts. **Velocity**
  (engagement / age) surfaces things that are rising *right now*, which is
  what "trending" actually means.
- **Cross-platform** signals (the same story showing up on both Reddit and
  HN, near-duplicate titles get merged) get a bonus - that's a much stronger
  signal than one big post on one subreddit.

## Setup

```bash
cd trend-scraper
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in TWITTER_BEARER_TOKEN if you have one
```

## Usage

```bash
python -m trend_scraper.cli --top 5
python -m trend_scraper.cli --top 5 --format json
python -m trend_scraper.cli --top 5 --keywords "ai agent" "brand safety" "creator economy"

# Optional: have Claude write a one-line "why this matters for a marketer"
# note per signal. Requires ANTHROPIC_API_KEY and `pip install anthropic`.
python -m trend_scraper.cli --top 5 --insights
```

## Running it on a schedule

This is a script, not a long-running service - point cron or a CI job at it:

```cron
# Every morning at 8am
0 8 * * * cd /path/to/trend-scraper && .venv/bin/python -m trend_scraper.cli --top 5 >> digest.md
```

Or as a GitHub Actions scheduled workflow that commits `digest.md` or posts
to Slack - happy to wire that up if useful.

## Customizing what it looks for

- `trend_scraper/config.py` - subreddit list, keyword list, and scoring
  weights. This is the file to edit to shift the bot's beat (e.g. drop
  `r/SaaS`, add `r/GrowthHacking`, weight `velocity` higher to favor
  breaking-news-style signals over steady discourse).
- `trend_scraper/sources/` - add a new file + `Fetcher` subclass here to
  plug in another platform (e.g. LinkedIn, TikTok's research API, a
  newsletter RSS feed). Each fetcher just needs a `fetch(keywords) ->
  list[Signal]` method.

## Known limitations

- Reddit's public JSON endpoints are unauthenticated and rate-limited;
  for heavy/production use, switch `RedditFetcher` to OAuth2 (register an
  app at https://www.reddit.com/prefs/apps).
- X's recent-search API only covers the last ~7 days and needs a paid
  developer tier for meaningful volume.
- Dedup is title-similarity based (no embeddings), so it will miss
  duplicates that are worded very differently but are about the same
  event - good enough for a daily digest, not a research-grade tool.

## Tests

```bash
pip install pytest
pytest
```

Tests cover the scoring/dedup logic against mocked signals and need no
network access or API keys.
