"""The vector database: saves passages and finds them by meaning."""

from functools import cache
from threading import Lock

from brain.config import DATA_DIR, EMBED_MODEL


_loading = Lock()


def get_store():
    with _loading:  # two web requests could ask for it at the same moment
        return _open_store()


@cache  # loading takes a few seconds, so do it once and only when needed
def _open_store():
    from chromadb.config import Settings
    from langchain_chroma import Chroma
    from langchain_huggingface import HuggingFaceEmbeddings

    embeddings = _load_embeddings(HuggingFaceEmbeddings)
    return Chroma(
        collection_name="brain",
        embedding_function=embeddings,
        persist_directory=str(DATA_DIR / "chroma"),
        collection_configuration={"hnsw": {"space": "cosine"}},
        client_settings=Settings(anonymized_telemetry=False, is_persistent=True),
    )


def _load_embeddings(HuggingFaceEmbeddings):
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
