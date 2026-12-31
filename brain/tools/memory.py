"""Tools that search the user's memory and add to it."""

from pathlib import Path

from langchain_core.tools import tool

from brain.memory import ingest, store


@tool
def search_brain(query: str) -> str:
    """Search the user's saved documents, web pages and notes.

    Use this for every question about the user's own life, work, people, files
    or personal details ("my", "we", "I"), unless this chat already answers it.

    Args:
        query: What to look for, e.g. pricing decision October
    """
    results = store.search(query)
    if not results:
        return "Memory is empty."

    passages = [f"[source: {_label(doc.metadata)}]\n{doc.page_content}" for doc in results]
    # small models follow a reminder placed right next to the text better
    passages.append(
        "If a passage above answers the question, end with (source: its name). "
        "If none does, just say you couldn't find it in memory, with no source."
    )
    return "\n\n".join(passages)


def _label(meta: dict) -> str:
    """'handbook.pdf, page 2' for files, or the full link for web pages."""
    source = meta["source"]
    name = source if "://" in source else Path(source).name
    return f"{name}, page {meta['page']}" if "page" in meta else name


@tool
def add_to_brain(source: str) -> str:
    """Save a file, folder or web page to the user's memory.

    Use this when the user asks to add, save or learn a document or link.

    Args:
        source: A path such as ~/Documents/notes.pdf, or a URL
    """
    try:
        return ingest.add(source)
    except Exception as error:
        return f"Could not add it: {error}"


@tool
def remember(fact: str) -> str:
    """Save one short fact to the user's memory.

    Use this only when the user tells you to remember or note something.
    To answer a question, use search_brain instead.

    Args:
        fact: The fact as a full sentence, in the user's own words
    """
    return ingest.remember(fact)
