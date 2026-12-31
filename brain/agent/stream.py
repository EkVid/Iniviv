"""Runs the agent and reports what happens while it happens."""

from langchain_core.messages import AIMessageChunk


def stream(agent, step, chat: dict):
    """Yields ("text", piece), ("tool", name), ("chart", data)
    or ("approval", calls)."""
    for mode, data in agent.stream(step, chat, stream_mode=["messages", "updates"]):
        if mode == "messages":
            # small pieces of the reply, as the model writes them
            piece, info = data
            from_model = info.get("langgraph_node") == "model"
            if from_model and isinstance(piece, AIMessageChunk) and piece.text:
                yield "text", piece.text
        elif "__interrupt__" in data:
            yield "approval", data["__interrupt__"][0].value
        elif "model" in data:
            for call in data["model"]["messages"][-1].tool_calls:
                yield "tool", call["name"]
        elif "tools" in data:
            for result in data["tools"]["messages"]:
                if result.name == "get_stock" and result.artifact:
                    yield "chart", result.artifact
