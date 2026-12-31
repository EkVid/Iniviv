"""Today's headlines, from the free RSS feeds of several news sites."""

import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Literal

import requests
from langchain_core.tools import tool
from lxml import etree

CNBC = "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id="
FEEDS = {
    "major": {
        "BBC": "https://feeds.bbci.co.uk/news/rss.xml",
        "CBC": "https://www.cbc.ca/webfeed/rss/rss-topstories",
        "NPR": "https://feeds.npr.org/1001/rss.xml",
    },
    "finance": {
        "WSJ Markets": "https://feeds.content.dowjones.io/public/rss/RSSMarketsMain",
        "CNBC": CNBC + "100003114",
        "CNBC Markets": CNBC + "15839069",
        "BBC Business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    },
}
PER_SITE = 6


@tool
def get_news(topic: Literal["major", "finance"]) -> str:
    """Get today's news headlines.

    Use this for any question about current news. Never answer news from memory.

    Args:
        topic: "finance" for the stock market, stocks, the economy, business or
            money. "major" for everything else.
    """
    feeds = FEEDS[topic]
    # front pages are always current, but the finance feeds also hold old stories
    any_age = topic == "major"
    with ThreadPoolExecutor() as pool:
        sites = list(pool.map(lambda f: _read_feed(*f, any_age), feeds.items()))
    stories = [story for site in sites for story in site]
    if not stories:
        return "Could not reach any news site. Check the internet connection."

    return "\n".join(stories) + (
        "\n\nPick the 5 most important stories. Stories that several sites report "
        "matter most, and mention each only once. Write one short line for each, "
        "ending with its link written as [site](link). Use only what is above."
    )


def _read_feed(site: str, url: str, any_age: bool) -> list[str]:
    try:
        response = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
        parser = etree.XMLParser(resolve_entities=False, no_network=True, recover=True)
        items = etree.fromstring(response.content, parser).findall(".//item")
    except Exception:
        return []  # one broken site shouldn't stop the others

    stories = []
    for item in items:
        if any_age or _is_recent(item.findtext("pubDate")):
            title = _clean(item.findtext("title"))
            about = _clean(item.findtext("description"))[:200]
            link = (item.findtext("link") or "").strip().split("?")[0]
            stories.append(f"- {title}. {about} [{site}]({link})")
    return stories[:PER_SITE]


def _is_recent(published: str | None) -> bool:
    try:
        when = parsedate_to_datetime(published)
    except (TypeError, ValueError):
        return False
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) - when < timedelta(days=2)


def _clean(text: str | None) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", text or "")).split())
