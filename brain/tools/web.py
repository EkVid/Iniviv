"""Tools that open things in the browser."""

import webbrowser
from urllib.parse import urlencode

from langchain_core.tools import tool

from brain.memory.loaders import load_url

MAX_TEXT = 30_000  # about 7,000 tokens, so one page can't fill the model's memory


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


@tool
def read_url(url: str) -> str:
    """Read the text of a web page, without opening or saving it.

    Use this when the user gives a link and asks about it, wants a summary,
    or pastes a link on its own.

    Args:
        url: The link the user gave
    """
    if "://" not in url:
        url = "https://" + url
    if not url.lower().startswith(("http://", "https://")):
        return "Only http and https links can be read."
    try:
        text = load_url(url)[0].page_content
    except Exception as error:
        return f"{error}. If the user gave this link, try read_in_chrome now."
    return page_result(url, text)


def page_result(url: str, text: str) -> str:
    if len(text) > MAX_TEXT:
        text = text[:MAX_TEXT] + (
            "\n[The page continues. Answer from the part above first. Then add that "
            "you read only the first part, and can save the page to search all of it.]"
        )
    return f"[page: {url}]\n{text}"
