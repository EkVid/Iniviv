from uuid import uuid4

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from brain.agent.graph import build_agent
from brain.agent.stream import stream


def new_chat() -> dict:
    # the checkpointer keeps one saved conversation per thread_id
    return {"configurable": {"thread_id": str(uuid4())}}


def ask_user(calls: list) -> bool:
    print("\nIniviv wants to:")
    for call in calls:
        args = ", ".join(f"{k}={v!r}" for k, v in call["args"].items())
        print(f"  {call['name']}({args})")
    try:
        return input("Allow? (y/n): ").strip().lower() in {"y", "yes"}
    except (EOFError, KeyboardInterrupt):
        print()
        return False


def sparkline(chart: dict) -> str:
    """A tiny chart made of text, e.g. ▇█▆▃▁"""
    prices = [p["price"] for p in chart["points"]][-60:]
    low, high = min(prices), max(prices)
    bars = [int((p - low) / ((high - low) or 1) * 7) for p in prices]
    return f"{chart['symbol']} " + "".join("▁▂▃▄▅▆▇█"[b] for b in bars)


def reply(agent, step, chat: dict) -> None:
    """Print the answer as it is written, stopping to ask when needed."""
    calls = None
    print("\nIniviv: ", end="", flush=True)
    for kind, data in stream(agent, step, chat):
        if kind == "text":
            print(data, end="", flush=True)
        elif kind == "chart":
            print(sparkline(data))
        elif kind == "approval":
            calls = data
    print()
    if calls:
        reply(agent, Command(resume=ask_user(calls)), chat)


def main() -> None:
    agent = build_agent()
    chat = new_chat()

    print("Chat with Iniviv. Type 'q' to stop.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.lower() == "q":
            break
        if text.lower() == "new":
            chat = new_chat()
            print("\nStarted a new conversation.")
            continue
        if not text:
            continue

        try:
            reply(agent, {"messages": [HumanMessage(text)]}, chat)
        except GraphRecursionError:
            print("\nIniviv: I got stuck, so I started a new conversation.")
            chat = new_chat()


if __name__ == "__main__":
    main()
