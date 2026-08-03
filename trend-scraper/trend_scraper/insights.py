"""Optional: ask Claude for a one-line "why this matters for a marketer"
note on each top signal. Only runs if ANTHROPIC_API_KEY is set and the
`anthropic` package is installed - neither is required for the core
scraper to work.
"""
from . import config
from .scoring import ScoredSignal


def add_marketing_takes(scored_signals: list[ScoredSignal]) -> dict[int, str]:
    """Returns {index_in_list: one_liner}. Empty dict if unavailable."""
    if not config.ANTHROPIC_API_KEY or not scored_signals:
        return {}

    try:
        import anthropic
    except ImportError:
        print("[insights] `anthropic` package not installed - skipping. `pip install anthropic` to enable.")
        return {}

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    bullet_list = "\n".join(
        f"{i+1}. [{s.sources_label}] {s.signal.title}" for i, s in enumerate(scored_signals)
    )
    prompt = (
        "For each numbered trending item below, write exactly one sentence "
        "on why it matters for a marketing professional who specializes in "
        "AI, framed around the cultural or workflow shift it signals. "
        "Reply with numbered lines only, no preamble.\n\n" + bullet_list
    )

    try:
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception as exc:  # network/auth errors shouldn't break the CLI
        print(f"[insights] skipped: {exc}")
        return {}

    text = "".join(block.text for block in response.content if hasattr(block, "text"))
    takes: dict[int, str] = {}
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or "." not in line:
            continue
        prefix, _, rest = line.partition(".")
        if prefix.strip().isdigit():
            takes[int(prefix.strip()) - 1] = rest.strip()
    return takes
