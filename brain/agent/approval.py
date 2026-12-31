"""Decides which tool calls need the user's OK first."""

from urllib.parse import urlsplit

from langchain_core.messages import HumanMessage

ALWAYS_SAFE = {
    "open_youtube",
    "open_app",
    "search_brain",
    "get_news",
    "get_stock",
    "notion_search",
    "notion_fetch",
}

# exact links that open without asking; add your own favourites here
TRUSTED_LINKS = {"gmail.com", "mail.google.com"}


def needs_approval(call: dict, messages: list) -> bool:
    if call["name"] in ALWAYS_SAFE:
        return False
    if call["name"] in {"open_url", "read_url"}:
        url = call["args"].get("url", "")
        return normalize(url) not in TRUSTED_LINKS and not typed_by_user(url, messages)
    if call["name"] == "add_to_brain":
        return not typed_by_user(call["args"].get("source", ""), messages)
    return True


def typed_by_user(url: str, messages: list) -> bool:
    typed = {
        normalize(word)
        for m in messages
        if isinstance(m, HumanMessage)
        for word in m.text.split()
    }
    link = normalize(url)
    return bool(link) and link in typed


def normalize(url: str) -> str:
    url = url.strip("\"'<>()[],.!?; ")
    if "://" not in url:
        url = "https://" + url
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    host = parts.netloc.lower().removeprefix("www.")
    rest = url.split("://", 1)[1][len(parts.netloc):]
    return host + rest.rstrip("/")
