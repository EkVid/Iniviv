"""Connects your own apps through MCP.

python -m brain.connections add notion      sign in (opens your browser)
python -m brain.connections list
python -m brain.connections remove notion
"""

import argparse
import asyncio
import json
import logging
import warnings
from threading import Thread

from fastmcp import Client
from fastmcp.client.auth import OAuth
from key_value.aio.stores.keyring import KeyringStore
from langchain_core.tools import StructuredTool

from brain.config import DATA_DIR

# The apps we support, and which of their tools the model may use. Small models
# get confused by long lists, so pick a few and describe them in plain words.
# Tools that change things must stay out of ALWAYS_SAFE in agent/approval.py.
APPS = {
    "notion": {
        "url": "https://mcp.notion.com/mcp",
        "tools": {
            "notion-search": {
                "args": ["query"],
                "description": "Search the user's Notion workspace. "
                "Use this when the user mentions Notion.",
            },
            "notion-fetch": {
                "args": ["id"],
                "description": "Read a whole Notion page. "
                "Pass the id or url that notion_search returned.",
            },
        },
    },
}

CONNECTED_FILE = DATA_DIR / "connections.json"  # names only, no passwords
MAX_TEXT = 12_000  # keeps a huge page from filling the model's memory

# we show our own short messages instead of the libraries' long ones
logging.getLogger("mcp").setLevel(logging.CRITICAL)
logging.getLogger("fastmcp").setLevel(logging.CRITICAL)
warnings.filterwarnings("ignore", message="A configured store is unstable")

# MCP is asynchronous and our agent is not, so MCP gets its own thread.
_loop = asyncio.new_event_loop()
Thread(target=_loop.run_forever, daemon=True).start()


def run(work, timeout: float):
    return asyncio.run_coroutine_threadsafe(work, _loop).result(timeout)


class SavedSignIn(OAuth):
    """Uses the saved sign-in, and never opens a browser in the middle of a chat."""

    async def redirect_handler(self, authorization_url: str) -> None:
        raise RuntimeError("the sign-in has expired")


def connect(name: str, sign_in: bool = False) -> Client:
    auth = (OAuth if sign_in else SavedSignIn)(
        client_name="Iniviv",
        token_storage=KeyringStore(service_name=f"iniviv-{name}"),  # Mac Keychain
    )
    return Client(APPS[name]["url"], auth=auth, timeout=60)


def connected() -> list[str]:
    names = json.loads(CONNECTED_FILE.read_text()) if CONNECTED_FILE.exists() else []
    return [name for name in names if name in APPS]


def load_tools() -> list:
    """The chosen tools from every connected app. Skips apps that don't answer."""
    tools = []
    for name in connected():
        try:
            tools += run(_get_tools(name, connect(name)), timeout=30)
        except Exception as error:
            print(f"{name} is not available: {_reason(name, error)}")
    return tools


async def _get_tools(name: str, client: Client) -> list:
    async with client:
        offered = await client.list_tools()
    chosen = APPS[name]["tools"]
    return [_wrap(name, client, t, chosen[t.name]) for t in offered if t.name in chosen]


def _wrap(name: str, client: Client, tool, chosen: dict) -> StructuredTool:
    """Turn an MCP tool into one our agent can use, like the ones in brain/tools."""

    async def call(args: dict) -> str:
        async with client:
            result = await client.call_tool(tool.name, args)
        text = "\n".join(c.text for c in result.content if c.type == "text")
        if len(text) > MAX_TEXT:
            text = text[:MAX_TEXT] + "\n[The rest was cut off because it is too long.]"
        return text or "It returned nothing."

    def call_and_wait(**args) -> str:
        try:
            return run(call(args), timeout=90)
        except Exception as error:
            return f"{name} did not work: {_reason(name, error)}"

    # leave out optional arguments, which is easier for a small model
    schema = tool.input_schema
    needed = sorted({*chosen["args"], *schema.get("required", [])})
    schema = {
        **schema,
        "properties": {k: schema["properties"][k] for k in needed},
        "required": needed,
    }
    return StructuredTool(
        name=tool.name.replace("-", "_"),
        description=chosen["description"],
        args_schema=schema,
        func=call_and_wait,
    )


def _reason(name: str, error: Exception) -> str:
    text = str(error) or type(error).__name__
    return f"{text}. To sign in again: python -m brain.connections add {name}"


def add(name: str) -> None:
    print(f"Opening your browser to sign in to {name}...")
    forget_sign_in(name)  # start clean, in case an old one is broken
    client = connect(name, sign_in=True)
    tools = run(_get_tools(name, client), timeout=330)
    if not tools:
        raise RuntimeError(f"{name} doesn't offer the tools we expected")
    _save(sorted({*connected(), name}))
    print(f"Connected. Iniviv can now use: {', '.join(t.name for t in tools)}")


def remove(name: str) -> None:
    forget_sign_in(name)
    _save([n for n in connected() if n != name])
    print(f"Disconnected {name} and deleted its sign-in from this Mac.")


def forget_sign_in(name: str) -> None:
    run(connect(name).transport.auth.token_storage_adapter.clear(), timeout=10)


def _save(names: list[str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONNECTED_FILE.write_text(json.dumps(names))


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m brain.connections")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("add").add_argument("app", choices=APPS)
    commands.add_parser("remove").add_argument("app", choices=APPS)
    args = parser.parse_args()

    if args.command == "list":
        for name in APPS:
            print(f"{name}: {'connected' if name in connected() else 'not connected'}")
        return
    try:
        (add if args.command == "add" else remove)(args.app)
    except Exception as error:
        raise SystemExit(f"That didn't work: {str(error) or type(error).__name__}")


if __name__ == "__main__":
    main()
