# 2nd Brain: plan and architecture

A personal AI assistant that runs on your Mac. It **knows your things** (docs and web pages) and **does things for you** (opens YouTube, Gmail, websites and apps).

Status: milestones 1 to 4 are built, except the eval set.

## Goals

- Learn AI engineering by building each part and understanding it.
- Produce a portfolio project that is easy to demo.
- Run free and locally by default. Paid APIs are an optional setting.

The target demo is one request that uses both memory and action: *"Find what we decided about pricing, then open Gmail."* It does not write or send email; you do that yourself.

## Architecture

```
   Terminal        Flask web UI
       │                │
       └───────┬────────┘
               ▼
   ┌────────────────────────┐        ┌─────────────────────────┐
   │ LangGraph agent        │◄──────►│ Model (one setting)     │
   │ choose tool → run it   │        │ Ollama by default       │
   │ → check → answer       │        │ Anthropic / OpenAI opt. │
   └───────────┬────────────┘        └─────────────────────────┘
               │
        needs approval? ── yes ──► pause and ask you
               │
               ▼
   ┌────────────────────────┐        ┌─────────────────────────┐
   │ Tools (plain Python)   │        │ Your apps, through MCP  │
   │ open_youtube, open_url │        │ safe tools only         │
   │ search_brain, add_*    │        └─────────────────────────┘
   │ open_app, remember     │
   └───────────┬────────────┘
               ▼
   ┌────────────────────────┐
   │ Memory (RAG)           │
   │ load → split → embed   │
   │ → Chroma → search      │
   └────────────────────────┘
```

### What happens on a request

"Find what we decided about pricing, then open Gmail":

1. The agent sends the request and the list of tools to the model.
2. The model asks for `search_brain("pricing decision")`. The agent runs it and returns the matching passages with their sources.
3. The model asks for `open_url("https://mail.google.com")`. Gmail is on the trusted list, so it opens straight away. For any other link the model came up with, the graph pauses and asks you.
4. The model answers with the decision and its source.

## Technology choices

| Part | Choice | Why |
|---|---|---|
| Language | Python 3.11 | Broad support across the AI libraries |
| Local model | Ollama, starting with `qwen3:8b` | Supports tool calling and leaves plenty of the 48 GB RAM free. Try a larger model if it picks the wrong tools. |
| Agent | LangGraph | Handles the tool loop, saved conversation state, and pausing for approval |
| Model and document interfaces | LangChain | Same code for Ollama, Anthropic and OpenAI; document loaders and splitters |
| Embeddings | Hugging Face `BAAI/bge-small-en-v1.5` | Small, free and runs locally. English only. |
| Vector database | Chroma | Stores to a local folder, with no server to run |
| Web server | Flask | Small API in front of the agent |
| Web page | React, TypeScript and Vite | Handles chat and approval buttons cleanly |
| Your apps | MCP, with the FastMCP client | One standard way to connect Notion and others |

## Project structure

Files are added as each milestone needs them.

```
Iniviv/
├── docs/ARCHITECTURE.md
├── README.md
├── requirements.txt
├── .env.example            # settings template, no secrets
├── brain/
│   ├── config.py           # model provider, model name, paths
│   ├── llm.py              # returns the configured chat model
│   ├── cli.py              # terminal chat
│   ├── agent/
│   │   ├── graph.py        # LangGraph loop
│   │   ├── approval.py     # which calls need a yes, and the pause
│   │   └── prompts.py
│   ├── tools/
│   │   ├── web.py          # open_youtube, open_url
│   │   ├── apps.py         # open_app
│   │   └── memory.py       # search_brain, add_to_brain, remember
│   ├── memory/
│   │   ├── loaders.py      # PDF, Markdown, text, URL
│   │   ├── ingest.py       # load, split, save
│   │   └── store.py        # embeddings and Chroma: save, search, remove
│   ├── server.py           # Flask API, also serves the page
│   └── connections.py      # MCP client: connects apps such as Notion
├── web/                    # React page
├── evals/                  # questions with known answers and sources
└── data/                   # your files and Chroma storage, never committed
```

Our own tools are ordinary Python functions. Tools from connected apps arrive through MCP and are wrapped to look the same, so the agent treats them alike.

## Memory

- **Adding:** load the file or page, split it into overlapping passages, embed each one, and store it with its source, title, position and date added.
- **Updating:** each source has a stable ID. Adding it again replaces its old passages instead of duplicating them.
- **Forgetting:** deleting a source removes all its passages.
- **Answering:** retrieve the closest passages, answer only from them, and cite the source. If nothing relevant is found, say so.

## Safety

| Action | Rule |
|---|---|
| Search memory, open YouTube, Gmail or an app | Runs straight away |
| Open a URL, or save a URL or file, that you typed | Runs straight away |
| Open or save a URL that the model came up with | Asks first, because a link can carry private data out |
| Save a fact, or a file the model came up with, from the chat | Asks first, so a page can't quietly plant false facts |
| Read a page through your signed-in Chrome | Always asks first, even for links you typed |
| Delete from memory | Only you can, from the Memory page or the terminal |

- Approval is enforced in code, not by instructions to the model.
- Web pages and documents are treated as information, never as instructions. A page could contain text written to trick the assistant.
- Connected apps only offer the tools we pick in `connections.py`. Anything that changes data asks for approval first. Sign-ins are kept in the Mac's Keychain.
- Flask listens only on `127.0.0.1`, so other devices can't reach it. It also refuses requests sent by other websites open in your browser.
- Secrets live in `.env`, and `.env` and `data/` are ignored by git.
- With a cloud model selected, your messages and retrieved passages leave the Mac. The UI shows which provider is active.

## Milestones

| # | Build | Done when | You learn |
|---|---|---|---|
| 1 | Terminal chat, agent loop, `open_youtube`, `open_url` | "Play lo-fi on YouTube" opens YouTube results for lo-fi | Ollama, tool calling, LangGraph |
| 2 | Memory for docs and URLs, plus a small eval set | It answers from your files with correct sources, and says when it doesn't know | Embeddings, Chroma, RAG, evals |
| 3 | Web UI | You can chat, add sources and approve actions in the browser | Flask, JSON APIs, React |
| 4 | Connect apps through MCP | It answers from Notion | MCP, OAuth |
| 5 | Portfolio polish: README, demo video, optional Anthropic/OpenAI | Someone else can set it up from the README | Presentation, comparing models |
| 6 | Voice (optional) | You can speak a request | Speech to text |

Milestone 1 opens YouTube's search results. Starting a specific video automatically needs a video lookup, which can be added later.

## Open decisions

| Decision | Default | Needed by |
|---|---|---|
| First documents to add | A folder of PDF, Markdown and text files | Milestone 2 |
| How to work | Claude builds each milestone and explains the code | Milestone 1 |
