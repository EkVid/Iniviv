"""Tools that open things in the browser."""

import webbrowser
from urllib.parse import urlencode

from langchain_core.tools import tool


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

    if not webbrowser.open(url):
        return "Could not open the browser."
    return f"Opened {url}"
