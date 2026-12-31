# which model to use
from langchain_ollama import ChatOllama

from brain.config import MODEL_NAME


def get_llm() -> ChatOllama:
    # temperature=0 makes answers more consistent, which helps when the model
    # has to pick the right tool. reasoning=False skips Qwen's long "thinking"
    # step so replies come back faster
    return ChatOllama(model=MODEL_NAME, temperature=0, reasoning=False)
