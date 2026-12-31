import os

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME = os.getenv("BRAIN_MODEL", "qwen3:8b")
