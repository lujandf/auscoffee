from . import config
from .scoring import ScoredSignal, score_signals
from .sources.base import Fetcher
from .sources.hackernews import HackerNewsFetcher
from .sources.reddit import RedditFetcher
from .sources.twitter import TwitterFetcher


def default_fetchers() -> list[Fetcher]:
    return [RedditFetcher(), HackerNewsFetcher(), TwitterFetcher()]


def find_trending_signals(
    top_n: int = 5,
    keywords: list[str] | None = None,
    fetchers: list[Fetcher] | None = None,
) -> list[ScoredSignal]:
    """Run every configured fetcher, score + dedupe the results, and return
    the top_n signals. A fetcher that fails or has no credentials just
    contributes zero signals rather than aborting the whole run.
    """
    keywords = keywords or config.DEFAULT_KEYWORDS
    fetchers = fetchers or default_fetchers()

    all_signals = []
    for fetcher in fetchers:
        all_signals.extend(fetcher.fetch(keywords))

    ranked = score_signals(all_signals, keywords)
    return ranked[:top_n]
