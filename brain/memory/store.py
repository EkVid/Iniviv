"""The vector database: saves passages and finds them by meaning."""

from functools import cache
from threading import Lock

from brain.config import DATA_DIR, EMBED_MODEL

FOLDER = DATA_DIR / "chroma"

_lock = Lock()  # two web requests could ask for the store at the same moment
_store = None
_opened_at = None


def get_store():
    """The database, reopened if another program has changed it."""
    global _store, _opened_at
    with _lock:
        if _store is None or _last_change() != _opened_at:
            _store = _open_store()
            _opened_at = _last_change()
        return _store


def _last_change():
    file = FOLDER / "chroma.sqlite3"
    return file.stat().st_mtime_ns if file.exists() else None


def _open_store():
    from chromadb.api.shared_system_client import SharedSystemClient
    from chromadb.config import Settings
    from langchain_chroma import Chroma

    SharedSystemClient.clear_system_cache()  # or Chroma returns its old copy
    return Chroma(
        collection_name="brain",
        embedding_function=_load_embeddings(),
        persist_directory=str(FOLDER),
        collection_configuration={"hnsw": {"space": "cosine"}},
        client_settings=Settings(anonymized_telemetry=False, is_persistent=True),
    )


@cache  # loading takes a few seconds, so do it once and only when needed
def _load_embeddings():
    from langchain_huggingface import HuggingFaceEmbeddings
    from transformers.utils import logging

    logging.disable_progress_bar()

    # turns text into a list of numbers that captures its meaning
    def load(offline: bool):
        return HuggingFaceEmbeddings(
            model_name=EMBED_MODEL,
            model_kwargs={"local_files_only": offline},
            encode_kwargs={"normalize_embeddings": True},
            # this model works best when questions start with this text
            query_encode_kwargs={
                "normalize_embeddings": True,
                "prompt": "Represent this sentence for searching relevant passages: ",
            },
        )

    try:
        return load(offline=True)
    except OSError:
        print("Downloading the embedding model (first time only)...")
        return load(offline=False)


def save(source: str, passages: list) -> None:
    """Save a source's passages, replacing any older version of it."""
    store = get_store()
    old = set(store.get(where={"source": source}, include=[])["ids"])
    ids = [f"{source}#{i}" for i in range(len(passages))]
    # Chroma limits how much it takes at once, so save big documents in parts
    for i in range(0, len(ids), 1000):
        store.add_documents(passages[i : i + 1000], ids=ids[i : i + 1000])

    leftover = list(old - set(ids))
    if leftover:
        store.delete(ids=leftover)


def search(query: str, k: int = 4) -> list:
    return get_store().similarity_search(query, k=k)


def list_sources() -> list[dict]:
    """Everything saved, newest first, with a short preview of each."""
    rows = get_store().get(include=["metadatas", "documents"])
    sources = {}
    for meta, text in zip(rows["metadatas"], rows["documents"]):
        name = meta["source"]
        if name not in sources:
            sources[name] = {
                "source": name,
                "added": meta.get("added", ""),
                "preview": text[:200],
                "passages": 0,
            }
        sources[name]["passages"] += 1
    return sorted(sources.values(), key=lambda s: s["added"], reverse=True)


def remove(source: str) -> int:
    ids = get_store().get(where={"source": source}, include=[])["ids"]
    if ids:
        get_store().delete(ids=ids)
    return len(ids)
