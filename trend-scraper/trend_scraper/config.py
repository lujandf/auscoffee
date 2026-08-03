"""Default configuration for the trend scraper.

Everything here can be overridden with CLI flags (see cli.py --help) or
by editing this file directly for a permanent change.
"""
import os

from dotenv import load_dotenv

load_dotenv()

# Subreddits worth polling for an AI-marketing audience. "top"/"t=day" style
# listings surface what's currently rising, not just all-time classics.
DEFAULT_SUBREDDITS = [
    "marketing",
    "artificial",
    "ArtificialInteligence",
    "OpenAI",
    "singularity",
    "socialmedia",
    "PromptEngineering",
    "SaaS",
    "Entrepreneur",
]

# Search terms used against Hacker News (Algolia) and to build the Reddit
# relevance score. Edit this list to steer the bot toward your beat.
DEFAULT_KEYWORDS = [
    "ai marketing", "generative ai", "ai agent", "agentic", "llm",
    "chatgpt", "claude", "gemini", "prompt", "content creation",
    "creator economy", "brand", "viral", "campaign", "influencer",
    "automation", "workflow", "future of work", "ai slop",
    "authenticity", "seo", "geo", "personalization",
]

# Composite score weights. Must not need to sum to 1; they're relative.
WEIGHTS = {
    "engagement": 0.45,   # raw upvotes/points/likes, log-scaled
    "velocity": 0.20,     # engagement per hour since posting
    "relevance": 0.25,    # keyword overlap with DEFAULT_KEYWORDS
    "cross_platform": 0.10,  # bonus for signals that show up on 2+ sources
}

REDDIT_USER_AGENT = os.getenv(
    "REDDIT_USER_AGENT", "trend-scraper/1.0 (contact: set REDDIT_USER_AGENT in .env)"
)
TWITTER_BEARER_TOKEN = os.getenv("TWITTER_BEARER_TOKEN", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

REQUEST_TIMEOUT_SECONDS = 15
