# Iniviv

A personal AI assistant that runs locally on your own computer. The goal is an assistant that **knows your things** (documents and web pages) and **does things for you** (opens YouTube, sends email with your approval).

It is free to run: the language model runs on your machine through [Ollama](https://ollama.com), so no API key is needed.

## Status

Early development. What works today is a terminal chat with a local model that remembers the current conversation.

| Milestone | Status |
|---|---|
| 1. Terminal chat, agent loop and simple tools | In progress (chat works) |
| 2. Memory for documents and URLs (RAG) | Planned |
| 3. Email with approval | Planned |
| 4. Flask web UI | Planned |
| 5. MCP server | Planned |

The full design is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Setup

These steps are for macOS with [Homebrew](https://brew.sh). You need about 5 GB of free disk space for the model, and 16 GB of RAM is recommended.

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

## Run

```bash
source .venv/bin/activate
python -m brain.cli
```

Type a message and press Enter. Type `q` to stop.

## Settings

The defaults work without any configuration. To change them, copy the template and edit it:

```bash
cp .env.example .env
```

| Setting | Default | Meaning |
|---|---|---|
| `BRAIN_MODEL` | `qwen3:8b` | The Ollama model to use. Download it first with `ollama pull <name>`. |

On a computer with less memory, try a smaller model such as `qwen3:4b`.

## Troubleshooting

| Problem | Fix |
|---|---|
| Connection refused, or it can't connect to Ollama | Start it with `brew services run ollama` |
| Model not found | Run `ollama pull qwen3:8b`, or the model set in `.env` |
| `No module named brain` | Run the command from the project folder |
| `No module named langchain_ollama` | Activate the environment with `source .venv/bin/activate`, then repeat step 4 |

## Project structure

```
brain/
├── config.py    # settings
├── llm.py       # connects to the model
└── cli.py       # terminal chat
docs/
└── ARCHITECTURE.md
```
