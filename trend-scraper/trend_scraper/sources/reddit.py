from datetime import datetime, timezone

import requests

from .. import config
from .base import Fetcher, Signal


class RedditFetcher(Fetcher):
    """Pulls rising/top posts from a list of subreddits via Reddit's public
    read-only JSON endpoints (no OAuth needed for light, infrequent polling).

    For anything beyond occasional personal use, register a Reddit "script"
    app at https://www.reddit.com/prefs/apps and switch this to OAuth2 -
    the public endpoints are rate-limited and can be throttled without
    notice.
    """

    name = "reddit"

    def __init__(self, subreddits: list[str] | None = None, listing: str = "rising", limit: int = 15):
        self.subreddits = subreddits or config.DEFAULT_SUBREDDITS
        self.listing = listing
        self.limit = limit
        self.session = requests.Session()
        self.session.headers["User-Agent"] = config.REDDIT_USER_AGENT

    def fetch(self, keywords: list[str]) -> list[Signal]:
        signals: list[Signal] = []
        for subreddit in self.subreddits:
            url = f"https://www.reddit.com/r/{subreddit}/{self.listing}.json"
            try:
                resp = self.session.get(
                    url,
                    params={"limit": self.limit},
                    timeout=config.REQUEST_TIMEOUT_SECONDS,
                )
                resp.raise_for_status()
            except requests.RequestException as exc:
                print(f"[reddit] skipping r/{subreddit}: {exc}")
                continue

            for child in resp.json().get("data", {}).get("children", []):
                post = child.get("data", {})
                if post.get("stickied"):
                    continue
                signals.append(
                    Signal(
                        source=self.name,
                        title=post.get("title", ""),
                        url=f"https://www.reddit.com{post.get('permalink', '')}",
                        text=post.get("selftext", ""),
                        author=post.get("author", ""),
                        raw_engagement=float(post.get("score", 0)),
                        comment_count=int(post.get("num_comments", 0)),
                        created_at=datetime.fromtimestamp(
                            post.get("created_utc", 0), tz=timezone.utc
                        ),
                        extra={"subreddit": subreddit},
                    )
                )
        return signals
