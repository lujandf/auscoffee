from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Signal:
    """One candidate trending item, normalized across sources."""

    source: str            # "reddit" | "hackernews" | "x"
    title: str
    url: str
    text: str = ""          # body/selftext/tweet text, for relevance matching
    author: str = ""
    raw_engagement: float = 0.0   # upvotes / points / (likes+retweets)
    comment_count: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    extra: dict = field(default_factory=dict)

    def age_hours(self) -> float:
        now = datetime.now(timezone.utc)
        created = self.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        return max((now - created).total_seconds() / 3600.0, 0.01)


class Fetcher:
    """Base interface every source adapter implements."""

    name = "base"

    def fetch(self, keywords: list[str]) -> list[Signal]:
        raise NotImplementedError
