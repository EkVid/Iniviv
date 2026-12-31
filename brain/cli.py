from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.errors import GraphRecursionError

from brain.agent.graph import build_agent

SYSTEM_PROMPT = "You are a helpful personal assistant. Keep answers short."


def main() -> None:
    agent = build_agent()

    # The model remembers nothing between calls. This list IS its memory:
    # we add every message to it and send the whole list each time.
    messages = [SystemMessage(SYSTEM_PROMPT)]

    print("Chat with Iniviv. Type 'q' to stop.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if text.lower() == "q":
            break
        if not text:
            continue

        try:
            result = agent.invoke({"messages": messages + [HumanMessage(text)]})
        except GraphRecursionError:
            print("\nIniviv: I got stuck on that one. Try asking another way.")
            continue
        messages = result["messages"]
        print(f"\nIniviv: {messages[-1].content}")


if __name__ == "__main__":
    main()
