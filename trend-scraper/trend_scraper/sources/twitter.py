from datetime import datetime, timezone

import requests

from .. import config
from .base import Fetcher, Signal


class TwitterFetcher(Fetcher):
    """Uses X's official API v2 recent-search endpoint.

    X does not have a free, keyless way to read search/trends anymore -
    you need a developer account and a bearer token (the Basic tier is
    the realistic minimum for recent-search as of 2026). Set
    TWITTER_BEARER_TOKEN in .env. If it's unset, this fetcher no-ops so
    the rest of the pipeline (Reddit + HN) still runs.
    """

    name = "x"

    def __init__(self, max_results_per_query: int = 25):
        self.bearer_token = config.TWITTER_BEARER_TOKEN
        self.max_results_per_query = max_results_per_query

    def fetch(self, keywords: list[str]) -> list[Signal]:
        if not self.bearer_token:
            print("[x] TWITTER_BEARER_TOKEN not set - skipping X/Twitter source.")
            return []

        signals: list[Signal] = []
        headers = {"Authorization": f"Bearer {self.bearer_token}"}

        # Group keywords into a handful of OR-queries to stay well under the
        # 512-char query limit and the tier's request-rate budget.
        batches = [keywords[i : i + 5] for i in range(0, len(keywords), 5)]

        for batch in batches:
            query = "(" + " OR ".join(f'"{kw}"' for kw in batch) + ") -is:retweet lang:en"
            try:
                resp = requests.get(
                    "https://api.x.com/2/tweets/search/recent",
                    headers=headers,
                    params={
                        "query": query,
                        "max_results": self.max_results_per_query,
                        "tweet.fields": "created_at,public_metrics,author_id",
                    },
                    timeout=config.REQUEST_TIMEOUT_SECONDS,
                )
                resp.raise_for_status()
            except requests.RequestException as exc:
                print(f"[x] skipping query batch {batch}: {exc}")
                continue

            for tweet in resp.json().get("data", []):
                metrics = tweet.get("public_metrics", {})
                engagement = (
                    metrics.get("like_count", 0)
                    + metrics.get("retweet_count", 0) * 2
                    + metrics.get("quote_count", 0) * 2
                )
                created_raw = tweet.get("created_at")
                created_at = (
                    datetime.strptime(created_raw, "%Y-%m-%dT%H:%M:%S.%fZ").replace(tzinfo=timezone.utc)
                    if created_raw
                    else datetime.now(timezone.utc)
                )
                tweet_id = tweet.get("id")
                signals.append(
                    Signal(
                        source=self.name,
                        title=tweet.get("text", "")[:120],
                        url=f"https://x.com/i/web/status/{tweet_id}",
                        text=tweet.get("text", ""),
                        author=str(tweet.get("author_id", "")),
                        raw_engagement=float(engagement),
                        comment_count=int(metrics.get("reply_count", 0)),
                        created_at=created_at,
                    )
                )
        return signals
