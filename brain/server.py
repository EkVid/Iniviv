"""The web version of the chat: python -m brain.server"""

from threading import Lock

from flask import Flask, jsonify, request
from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from brain.agent.graph import build_agent
from brain.config import ROOT

PORT = 5050
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}

# static_folder is the built React page
app = Flask(__name__, static_folder=ROOT / "web" / "dist", static_url_path="")
agent = build_agent()
lock = Lock()  # one request at a time, since there is only one model


@app.before_request
def only_our_page():
    """Stop other websites you visit from talking to your assistant."""
    if request.host not in ALLOWED_HOSTS:
        return jsonify(error="Unknown host"), 403
    # browsers don't let another website send JSON here without permission
    if request.method == "POST" and not request.is_json:
        return jsonify(error="Send JSON"), 415


@app.get("/")
def page():
    if not (ROOT / "web" / "dist" / "index.html").exists():
        return "Build the page first: cd web && npm install && npm run build", 503
    return app.send_static_file("index.html")


@app.post("/api/chat")
def chat():
    data = request.get_json()
    text, chat_id = str(data.get("text", "")).strip(), str(data.get("chat_id", ""))
    if not text or not chat_id:
        return jsonify(error="text and chat_id are required"), 400
    with lock:
        if waiting(chat_id):
            return jsonify(error="Answer the approval question first"), 409
        return run({"messages": [HumanMessage(text)]}, chat_id)


@app.post("/api/approve")
def approve():
    data = request.get_json()
    chat_id = str(data.get("chat_id", ""))
    with lock:
        if not chat_id or not waiting(chat_id):
            return jsonify(error="Nothing is waiting for approval"), 409
        # only a real true counts as yes
        return run(Command(resume=data.get("allow") is True), chat_id)


def config(chat_id: str) -> dict:
    return {"configurable": {"thread_id": chat_id}}


def waiting(chat_id: str) -> bool:
    return bool(agent.get_state(config(chat_id)).interrupts)


def run(step, chat_id: str):
    try:
        result = agent.invoke(step, config(chat_id))
    except GraphRecursionError:
        agent.checkpointer.delete_thread(chat_id)
        return jsonify(type="reply", text="I got stuck, so I cleared this conversation.")
    except Exception as error:
        app.logger.exception("The agent failed")
        return jsonify(error=f"{error} (is Ollama running?)"), 502

    if "__interrupt__" in result:
        calls = result["__interrupt__"][0].value
        actions = [{"name": c["name"], "args": c["args"]} for c in calls]
        return jsonify(type="approval", actions=actions)
    return jsonify(type="reply", text=result["messages"][-1].text)


if __name__ == "__main__":
    print(f"Iniviv is at http://127.0.0.1:{PORT}")
    app.run(host="127.0.0.1", port=PORT)
