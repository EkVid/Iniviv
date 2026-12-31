import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("BRAIN_MODEL", "qwen3:8b")
EMBED_MODEL = "BAAI/bge-small-en-v1.5"

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("BRAIN_DATA", ROOT / "data")).expanduser()

os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
