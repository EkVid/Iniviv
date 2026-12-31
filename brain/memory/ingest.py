"""Adds things to memory: load → split → embed → save."""

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from brain.memory import store
from brain.memory.loaders import FILE_TYPES, load_file, load_url

# The overlap keeps a sentence from being lost where two passages meet.
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)


def add(source: str) -> str:
    """Add a file, a folder or a web page. Returns what happened."""
    source = source.strip()
    if source.lower().startswith(("http://", "https://")):
        return _save(source, load_url(source))

    path = Path(source).expanduser().resolve()
    if path.is_dir():
        files = [f for f in sorted(path.rglob("*")) if _wanted(f, path)]
        if not files:
            raise ValueError(f"No PDF, Markdown or text files in {path}")
        return "\n".join(_try_file(f) for f in files)
    if not path.is_file():
        raise ValueError(f"Not found: {source}")
    _check_type(path.name)
    return _save(str(path), load_file(path))


def add_upload(name: str, data: bytes) -> str:
    """Add a file sent from the web page. Only its text is kept."""
    name = Path(name).name
    _check_type(name)
    with TemporaryDirectory() as folder:
        # never use the uploaded name as a path
        temp = Path(folder) / f"upload{Path(name).suffix}"
        temp.write_bytes(data)
        docs = load_file(temp)
    for doc in docs:
        doc.metadata["source"] = name
    return _save(name, docs)


def remember(fact: str) -> str:
    today = date.today().isoformat()
    source = f"note {today} {uuid4().hex[:6]}"
    doc = Document(fact, metadata={"source": source, "added": today})
    store.save(doc.metadata["source"], [doc])
    return f"Saved: {fact}"


def _save(source: str, docs: list[Document]) -> str:
    passages = splitter.split_documents(docs)
    if not passages:
        raise ValueError(f"No text found in {source} (is it a scan?)")
    for p in passages:
        p.metadata["added"] = date.today().isoformat()
    store.save(source, passages)
    return f"Added {source} ({len(passages)} passages)"


def _check_type(name: str) -> None:
    kind = Path(name).suffix
    if kind.lower() not in FILE_TYPES:
        raise ValueError(f"Can't read {kind or 'this type of'} files yet")


def _wanted(file: Path, folder: Path) -> bool:
    hidden = any(part.startswith(".") for part in file.relative_to(folder).parts)
    return file.is_file() and file.suffix.lower() in FILE_TYPES and not hidden


def _try_file(file: Path) -> str:
    # one bad file shouldn't stop the rest of the folder
    try:
        return _save(str(file), load_file(file))
    except Exception as error:
        return f"Skipped {file}: {error}"
