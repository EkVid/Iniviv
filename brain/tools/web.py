"""Tools that open things in the browser."""

import webbrowser
from urllib.parse import urlencode

from langchain_core.tools import tool


def _open(url: str) -> str:
    if not webbrowser.open(url):
        return "Could not open the browser."
    return f"Opened {url}"


@tool
def open_youtube(query: str = "") -> str:
    """Open YouTube in the user's browser.

    Use this when the user wants to watch or search something on YouTube.

    Args:
        query: What to search for. Leave empty to open the YouTube home page.
    """
    url = "https://www.youtube.com"
    if query:
        url += "/results?" + urlencode({"search_query": query})

    return _open(url)


@tool
def open_url(url: str) -> str:
    """Open a website in the user's browser.

    Use this when the user wants to open or visit a website other than YouTube.
    Also use this for "my email" or Gmail, with https://mail.google.com

    Args:
        url: The web address, e.g. https://github.com
    """
    if "://" not in url:
        url = "https://" + url
    if not url.lower().startswith(("http://", "https://")):
        return "Only http and https links can be opened."

    return _open(url)
