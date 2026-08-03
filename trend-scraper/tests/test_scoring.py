from datetime import datetime, timedelta, timezone

from trend_scraper.scoring import score_signals
from trend_scraper.sources.base import Signal


def _signal(**overrides):
    defaults = dict(
        source="reddit",
        title="AI agents are changing how marketing teams work",
        url="https://example.com/1",
        text="autonomous agentic workflows for content and campaigns",
        raw_engagement=100.0,
        comment_count=20,
        created_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )
    defaults.update(overrides)
    return Signal(**defaults)


def test_higher_engagement_ranks_first():
    low = _signal(url="low", title="Nobody noticed this AI agent launch", raw_engagement=10, comment_count=1)
    high = _signal(url="high", title="Everyone is talking about this marketing campaign", raw_engagement=500, comment_count=100)

    ranked = score_signals([low, high], keywords=["ai agent", "marketing"])

    assert ranked[0].signal.url == "high"
    assert ranked[0].composite_score > ranked[1].composite_score


def test_stale_signal_scores_lower_than_fresh_equal_engagement():
    fresh = _signal(
        url="fresh",
        title="Fresh AI agent marketing post",
        created_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    stale = _signal(
        url="stale",
        title="Stale AI agent marketing post",
        created_at=datetime.now(timezone.utc) - timedelta(hours=72),
    )

    ranked = score_signals([fresh, stale], keywords=["ai agent"])

    assert ranked[0].signal.url == "fresh"


def test_cross_platform_duplicates_are_merged_not_double_counted():
    reddit_post = _signal(source="reddit", url="reddit-url", title="Nike pulls AI ad after backlash")
    hn_post = _signal(source="hackernews", url="hn-url", title="Nike pulls AI ad after backlash")

    ranked = score_signals([reddit_post, hn_post], keywords=["ai"])

    assert len(ranked) == 1
    assert ranked[0].sources_label == "hackernews + reddit"
    assert ranked[0].cross_platform_score == 1.0


def test_relevance_rewards_keyword_matches():
    on_topic = _signal(url="on-topic", title="AI agent marketing workflow campaign")
    off_topic = _signal(url="off-topic", title="Local weather update for Tuesday", text="")

    ranked = score_signals([on_topic, off_topic], keywords=["ai agent", "marketing", "campaign"])

    assert ranked[0].signal.url == "on-topic"
    assert ranked[0].relevance_score > ranked[1].relevance_score


def test_no_signals_returns_empty_list():
    assert score_signals([]) == []
