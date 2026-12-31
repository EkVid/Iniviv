"""The vector database: saves passages and finds them by meaning."""

from functools import cache

from brain.config import DATA_DIR, EMBED_MODEL


@cache  # loading takes a few seconds, so do it once and only when needed
def get_store():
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
    store.add_documents(passages, ids=ids)

    leftover = list(old - set(ids))
    if leftover:
        store.delete(ids=leftover)


def search(query: str, k: int = 4) -> list:
    return get_store().similarity_search(query, k=k)


def list_sources() -> dict:
    """Each source and how many passages it has."""
    counts = {}
    for meta in get_store().get(include=["metadatas"])["metadatas"]:
        counts[meta["source"]] = counts.get(meta["source"], 0) + 1
    return counts


def remove(source: str) -> int:
    ids = get_store().get(where={"source": source}, include=[])["ids"]
    if ids:
        get_store().delete(ids=ids)
    return len(ids)
