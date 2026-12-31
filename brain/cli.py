from langchain_core.messages import HumanMessage, SystemMessage

from brain.llm import get_llm

SYSTEM_PROMPT = "You are a helpful personal assistant. Keep answers short."


def main() -> None:
    llm = get_llm()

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

        messages.append(HumanMessage(text))
        reply = llm.invoke(messages)
        messages.append(reply)
        print(f"\nIniviv: {reply.content}")


if __name__ == "__main__":
    main()
