import math
from dataclasses import dataclass, field
from difflib import SequenceMatcher

from . import config
from .sources.base import Signal


def _keyword_relevance(text: str, keywords: list[str]) -> float:
    """Fraction-style score: how many distinct keywords appear, weighted
    slightly by how many times. Capped so one keyword spammed repeatedly
    can't dominate a signal that's just broadly on-topic.
    """
    if not text:
        return 0.0
    haystack = text.lower()
    hits = 0.0
    for kw in keywords:
        count = haystack.count(kw.lower())
        if count:
            hits += 1 + min(count - 1, 2) * 0.25
    return hits / max(len(keywords), 1)


def _title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


@dataclass
class ScoredSignal:
    signal: Signal
    engagement_score: float
    velocity_score: float
    relevance_score: float
    cross_platform_score: float
    composite_score: float
    also_seen_on: list[str] = field(default_factory=list)

    @property
    def sources_label(self) -> str:
        sources = [self.signal.source] + self.also_seen_on
        return " + ".join(sorted(set(sources)))


def score_signals(signals: list[Signal], keywords: list[str] | None = None) -> list[ScoredSignal]:
    """Dedupe near-identical titles across sources, score each surviving
    signal on engagement / velocity / topical relevance / cross-platform
    confirmation, and return them ranked highest score first.
    """
    keywords = keywords or config.DEFAULT_KEYWORDS
    weights = config.WEIGHTS

    # --- dedupe: merge signals whose titles are near-duplicates ---
    merged: list[tuple[Signal, list[str]]] = []
    for sig in signals:
        placed = False
        for existing_sig, seen_sources in merged:
            if _title_similarity(existing_sig.title, sig.title) > 0.82:
                if sig.source not in seen_sources and sig.source != existing_sig.source:
                    seen_sources.append(sig.source)
                # Keep whichever copy has more engagement as the canonical one.
                if sig.raw_engagement > existing_sig.raw_engagement:
                    idx = merged.index((existing_sig, seen_sources))
                    merged[idx] = (sig, seen_sources)
                placed = True
                break
        if not placed:
            merged.append((sig, []))

    scored: list[ScoredSignal] = []
    for sig, also_seen_on in merged:
        engagement = math.log10(sig.raw_engagement + sig.comment_count + 1)
        velocity = engagement / math.log10(sig.age_hours() + 2)
        relevance = _keyword_relevance(f"{sig.title} {sig.text}", keywords)
        cross_platform = 1.0 if also_seen_on else 0.0

        composite = (
            weights["engagement"] * engagement
            + weights["velocity"] * velocity
            + weights["relevance"] * relevance * 10  # scale to be comparable
            + weights["cross_platform"] * cross_platform * 10
        )

        scored.append(
            ScoredSignal(
                signal=sig,
                engagement_score=round(engagement, 3),
                velocity_score=round(velocity, 3),
                relevance_score=round(relevance, 3),
                cross_platform_score=cross_platform,
                composite_score=round(composite, 3),
                also_seen_on=also_seen_on,
            )
        )

    scored.sort(key=lambda s: s.composite_score, reverse=True)
    return scored
