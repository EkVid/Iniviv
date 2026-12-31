"""The web version of the chat: python -m brain.server"""

import json
from threading import Lock

from flask import Flask, Response, jsonify, request
from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from brain.agent.graph import build_agent
from brain.agent.stream import stream
from brain.config import ROOT
from brain.memory import ingest, store

PORT = 5050
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}

# static_folder is the built React page
app = Flask(__name__, static_folder=ROOT / "web" / "dist", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB per upload
agent = build_agent()
lock = Lock()  # one request at a time, since there is only one model


@app.before_request
def only_our_page():
    """Stop other websites you visit from talking to your assistant."""
    if request.host not in ALLOWED_HOSTS:
        return jsonify(error="Unknown host"), 403
    # browsers don't let another website add this header without permission
    if request.method != "GET" and request.headers.get("X-Iniviv") != "1":
        return jsonify(error="Missing X-Iniviv header"), 403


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
    return live({"messages": [HumanMessage(text)]}, chat_id, answering=False)


@app.post("/api/approve")
def approve():
    data = request.get_json()
    chat_id = str(data.get("chat_id", ""))
    # only a real true counts as yes
    return live(Command(resume=data.get("allow") is True), chat_id, answering=True)


@app.get("/api/memory")
def list_memory():
    return jsonify(store.list_sources())


@app.post("/api/memory/link")
def add_link():
    url = str(request.get_json().get("url", "")).strip()
    if "://" not in url:
        url = "https://" + url
    if not url.lower().startswith(("http://", "https://")):
        return jsonify(error="Only http and https links work"), 400
    return save(ingest.add, url)


@app.post("/api/memory/file")
def add_file():
    file = request.files.get("file")
    if not file or not file.filename:
        return jsonify(error="No file was sent"), 400
    return save(ingest.add_upload, file.filename, file.read())


@app.delete("/api/memory")
def remove_memory():
    count = store.remove(str(request.get_json().get("source", "")))
    return (jsonify(removed=count), 200) if count else (jsonify(error="Not found"), 404)


@app.errorhandler(413)
def too_big(_):
    return jsonify(error="That file is over 50 MB"), 413


def save(add, *args):
    try:
        return jsonify(message=add(*args))
    except Exception as error:
        return jsonify(error=str(error)), 422


def config(chat_id: str) -> dict:
    return {"configurable": {"thread_id": chat_id}}


def waiting(chat_id: str) -> bool:
    return bool(agent.get_state(config(chat_id)).interrupts)


def live(step, chat_id: str, answering: bool) -> Response:
    """Send events to the page as they happen, one JSON object per line."""

    def lines():
        with lock:
            for event in events(step, chat_id, answering):
                yield json.dumps(event) + "\n"

    return Response(lines(), mimetype="application/x-ndjson")


def events(step, chat_id: str, answering: bool):
    if waiting(chat_id) != answering:
        text = "Nothing is waiting for approval" if answering else "Choose Allow or Deny first"
        yield {"type": "error", "text": text}
        return
    try:
        for kind, data in stream(agent, step, config(chat_id)):
            if kind == "approval":
                data = [{"name": c["name"], "args": c["args"]} for c in data]
            yield {"type": kind, kind: data}
    except GraphRecursionError:
        agent.checkpointer.delete_thread(chat_id)
        yield {"type": "error", "text": "I got stuck, so I cleared this conversation."}
    except Exception as error:
        app.logger.exception("The agent failed")
        yield {"type": "error", "text": f"{error} (is Ollama running?)"}


if __name__ == "__main__":
    print(f"Iniviv is at http://127.0.0.1:{PORT}")
    app.run(host="127.0.0.1", port=PORT)
