import argparse
import json
import sys

from . import config
from .aggregator import find_trending_signals


def _to_json(scored_signals) -> str:
    payload = []
    for s in scored_signals:
        payload.append(
            {
                "title": s.signal.title,
                "url": s.signal.url,
                "sources": s.sources_label,
                "author": s.signal.author,
                "age_hours": round(s.signal.age_hours(), 1),
                "raw_engagement": s.signal.raw_engagement,
                "comment_count": s.signal.comment_count,
                "composite_score": s.composite_score,
                "scores": {
                    "engagement": s.engagement_score,
                    "velocity": s.velocity_score,
                    "relevance": s.relevance_score,
                    "cross_platform": s.cross_platform_score,
                },
            }
        )
    return json.dumps(payload, indent=2)


def _to_markdown(scored_signals, takes: dict) -> str:
    lines = ["# Top trending signals", ""]
    for i, s in enumerate(scored_signals, start=1):
        lines.append(f"## {i}. {s.signal.title}")
        lines.append(
            f"- **Source(s):** {s.sources_label}  |  **Age:** {s.signal.age_hours():.1f}h  "
            f"|  **Score:** {s.composite_score}"
        )
        lines.append(f"- **Link:** {s.signal.url}")
        take = takes.get(i - 1)
        if take:
            lines.append(f"- **Why it matters:** {take}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Scan Reddit, Hacker News, and X for AI-marketing-relevant trending signals."
    )
    parser.add_argument("--top", type=int, default=5, help="Number of signals to return (default: 5)")
    parser.add_argument(
        "--keywords", nargs="*", default=None, help="Override the default keyword list"
    )
    parser.add_argument(
        "--format", choices=["markdown", "json"], default="markdown", help="Output format"
    )
    parser.add_argument(
        "--insights",
        action="store_true",
        help="Ask Claude for a one-line 'why it matters' note per signal (requires ANTHROPIC_API_KEY)",
    )
    args = parser.parse_args(argv)

    keywords = args.keywords or config.DEFAULT_KEYWORDS
    scored = find_trending_signals(top_n=args.top, keywords=keywords)

    if not scored:
        print("No signals found. Check network access and source credentials.", file=sys.stderr)
        return 1

    takes = {}
    if args.insights:
        from .insights import add_marketing_takes

        takes = add_marketing_takes(scored)

    if args.format == "json":
        print(_to_json(scored))
    else:
        print(_to_markdown(scored, takes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
