from datetime import datetime, timezone

import requests

from .. import config
from .base import Fetcher, Signal


class HackerNewsFetcher(Fetcher):
    """Uses the free, keyless Algolia-backed HN Search API to find posts
    matching the keyword list, sorted by recent activity. HN skews toward
    tech/builder audiences, which is a useful cross-check against Reddit
    for "is this actually a signal or just a subreddit bubble" questions.
    """

    name = "hackernews"

    def __init__(self, hits_per_keyword: int = 10, hours_back: int = 72):
        self.hits_per_keyword = hits_per_keyword
        self.hours_back = hours_back

    def fetch(self, keywords: list[str]) -> list[Signal]:
        signals: list[Signal] = []
        seen_ids: set[str] = set()
        cutoff_epoch = int(datetime.now(timezone.utc).timestamp()) - self.hours_back * 3600

        for keyword in keywords:
            try:
                resp = requests.get(
                    "https://hn.algolia.com/api/v1/search_by_date",
                    params={
                        "query": keyword,
                        "tags": "story",
                        "numericFilters": f"created_at_i>{cutoff_epoch}",
                        "hitsPerPage": self.hits_per_keyword,
                    },
                    timeout=config.REQUEST_TIMEOUT_SECONDS,
                )
                resp.raise_for_status()
            except requests.RequestException as exc:
                print(f"[hackernews] skipping keyword '{keyword}': {exc}")
                continue

            for hit in resp.json().get("hits", []):
                object_id = hit.get("objectID")
                if object_id in seen_ids:
                    continue
                seen_ids.add(object_id)
                signals.append(
                    Signal(
                        source=self.name,
                        title=hit.get("title") or hit.get("story_title") or "",
                        url=hit.get("url") or f"https://news.ycombinator.com/item?id={object_id}",
                        text=hit.get("story_text") or "",
                        author=hit.get("author", ""),
                        raw_engagement=float(hit.get("points") or 0),
                        comment_count=int(hit.get("num_comments") or 0),
                        created_at=datetime.fromtimestamp(
                            hit.get("created_at_i", 0), tz=timezone.utc
                        ),
                        extra={"matched_keyword": keyword},
                    )
                )
        return signals
