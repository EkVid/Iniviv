# Iniviv

A personal AI assistant that runs locally on your own computer. The goal is an assistant that **knows your things** (documents and web pages) and **does things for you** (opens YouTube, Gmail, websites and apps).

It is free to run: the language model runs on your machine through [Ollama](https://ollama.com), so no API key is needed.

## Status

Early development. What works today is a chat, in the browser or the terminal, that can open YouTube, websites and Mac apps, and answer questions from your own files and web pages.

| Milestone | Status |
|---|---|
| 1. Terminal chat, agent loop and simple tools | Done |
| 2. Memory for documents and URLs (RAG) | Done |
| 3. Web UI (Flask and React) | Done |
| 4. Connect apps through MCP | In progress (Notion) |

The full design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Setup

These steps are for macOS with [Homebrew](https://brew.sh). You need about 8 GB of free disk space for the models and packages, and 16 GB of RAM is recommended.

### 1. Install Python and Ollama

```bash
brew install python@3.11 ollama
```

### 2. Start Ollama and download the model

```bash
brew services run ollama
ollama pull qwen3:8b
```

`brew services run` starts Ollama until you log out or restart. Run it again after a restart, or use `brew services start ollama` to start it at every login.

### 3. Get the code

```bash
git clone https://github.com/EkVid/Iniviv.git
cd Iniviv
```

### 4. Install the Python packages

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 5. Build the web page

This needs [Node.js](https://nodejs.org) 22.12 or newer (`brew install node`).

```bash
cd web
npm install
npm run build
cd ..
```

## Run

```bash
source .venv/bin/activate
python -m brain.server
```

Then open http://127.0.0.1:5050. It only accepts connections from your own computer.

To chat in the terminal instead:

```bash
python -m brain.cli
```

Type a message and press Enter. In the terminal, type `new` for a new conversation or `q` to stop.

## Give it a memory

Open the **Memory** page to add PDF, Markdown or text files and web links, see what is saved, and remove things.

From the terminal, you can also add whole folders:

```bash
python -m brain.memory add ~/Documents/notes.pdf
python -m brain.memory add ~/Documents/work
python -m brain.memory add https://en.wikipedia.org/wiki/Lentil
python -m brain.memory list
python -m brain.memory remove https://en.wikipedia.org/wiki/Lentil
```

Then ask about them in the chat. You can also say "remember that ..." to save a single fact.

The first use downloads a small embedding model. Your files are stored only on your computer, in `data/`, which git ignores. Scanned PDFs without a text layer can't be read.

## Ask for the news

Ask "What's the major news today?" or "Big financial news". Headlines come from the free feeds of BBC, CBC, NPR, CNBC and the Wall Street Journal, with links to each story. To change the sites, edit `FEEDS` in `brain/tools/news.py`.

## Look up a stock

Ask "Show me Nvidia stock for the past week". You get a chart and a short summary, for periods from 1 day to 5 years. Prices come from Yahoo Finance's unofficial free data, so they may be delayed or stop working. This is not investment advice.

## Ask about a web page

Paste a link in the chat, for example "What does https://en.wikipedia.org/wiki/Lentil say about growing them?". Iniviv reads the page and answers, without saving it. To keep a page, say "add <link> to my brain".

### Pages that need a sign-in

Iniviv can read these through your own Chrome, where you are already signed in. It asks every time, opens the link in a background tab, copies the text and closes the tab. It never clicks or types.

Turn this on once, in Chrome's menu bar: **View > Developer > Allow JavaScript from Apple Events**. The first time, macOS also asks whether your terminal may control Chrome. This setting lets any app you have allowed to control Chrome read your pages, not just Iniviv, so turn it off if you stop using it.

## Connect your apps

Iniviv can use your own apps through [MCP](https://modelcontextprotocol.io). Notion works today, and can only be read:

```bash
python -m brain.connections add notion      # opens your browser to sign in
python -m brain.connections list
python -m brain.connections remove notion
```

Restart Iniviv after adding or removing an app, then ask "Search my Notion for ...". The sign-in is kept in your Mac's Keychain. Notion receives your searches, but the answers are written by the model on your computer.

## Settings

The defaults work without any configuration. To change them, copy the template and edit it:

```bash
cp .env.example .env
```

| Setting | Default | Meaning |
|---|---|---|
| `BRAIN_MODEL` | `qwen3:8b` | The Ollama model to use. Download it first with `ollama pull <name>`. |
| `BRAIN_DATA` | `data/` | Where the memory database is stored. |

On a computer with less memory, try a smaller model such as `qwen3:4b`.

## Troubleshooting

| Problem | Fix |
|---|---|
| Connection refused, or it can't connect to Ollama | Start it with `brew services run ollama` |
| Model not found | Run `ollama pull qwen3:8b`, or the model set in `.env` |
| `No module named brain` | Run the command from the project folder |
| `No module named langchain_ollama` | Activate the environment with `source .venv/bin/activate`, then repeat step 4 |

## Changing the web page

Keep `python -m brain.server` running, and in a second terminal run `cd web && npm run dev`. Open the address it prints; the page updates as you save. Run `npm run build` when you are done.

## Project structure

```
brain/
├── config.py    # settings
├── llm.py       # connects to the model
├── cli.py       # terminal chat
├── server.py    # web server (Flask)
├── connections.py  # connects apps such as Notion (MCP)
├── agent/       # LangGraph loop and approval rules
├── memory/      # load, split, embed, store and search
└── tools/       # what the assistant can do
web/             # web page (React)
docs/
└── ARCHITECTURE.md
```
