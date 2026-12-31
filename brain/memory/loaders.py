"""Reads files and web pages into plain text."""

from pathlib import Path

from langchain_core.documents import Document

FILE_TYPES = {".pdf", ".md", ".txt"}


def load_file(path: Path) -> list[Document]:
    source = str(path)
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        # one Document per page, so answers can cite the page number
        return [
            Document(page.extract_text(), metadata={"source": source, "page": n})
            for n, page in enumerate(PdfReader(path).pages, start=1)
        ]
    text = path.read_text(encoding="utf-8", errors="replace")
    return [Document(text, metadata={"source": source})]


def load_url(url: str) -> list[Document]:
    import trafilatura

    html = trafilatura.fetch_url(url)
    # extract() keeps the article and drops menus, ads and footers
    text = trafilatura.extract(html, include_comments=False) if html else None
    if not text:
        raise ValueError(f"Could not read any text from {url}")
    return [Document(text, metadata={"source": url})]
