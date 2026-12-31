# agent loop

from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from brain.llm import get_llm
from brain.tools.web import open_youtube

TOOLS = [open_youtube]


def build_agent():
    llm = get_llm().bind_tools(TOOLS)

    # MessagesState adds the returned message to the conversation for us.
    def call_model(state: MessagesState):
        return {"messages": [llm.invoke(state["messages"])]}

    def next_step(state: MessagesState):
        if state["messages"][-1].tool_calls:
            return "tools"
        return END

    graph = StateGraph(MessagesState)
    graph.add_node("model", call_model)
    graph.add_node("tools", ToolNode(TOOLS))  # Node 2: runs the requested tool

    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", next_step, ["tools", END])
    graph.add_edge("tools", "model")  # give the result back to the model

    # Stop after 10 steps
    return graph.compile().with_config(recursion_limit=10)
