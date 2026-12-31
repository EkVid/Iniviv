from uuid import uuid4

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from brain.agent.graph import build_agent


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
            result = agent.invoke({"messages": [HumanMessage(text)]}, chat)
            while "__interrupt__" in result:
                answer = ask_user(result["__interrupt__"][0].value)
                result = agent.invoke(Command(resume=answer), chat)
        except GraphRecursionError:
            print("\nIniviv: I got stuck, so I started a new conversation.")
            chat = new_chat()
            continue
        print(f"\nIniviv: {result['messages'][-1].content}")


if __name__ == "__main__":
    main()
