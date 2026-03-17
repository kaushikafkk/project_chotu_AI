# ⚡ CHOTU — Local Autonomous AI Software Engineer

> A fully local, multi-agent AI system that understands your codebase, plans tasks, writes code, debugs errors, and generates tests — 100% private, zero cloud.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Local AI](https://img.shields.io/badge/AI-100%25%20Local-purple?style=flat-square)

---

## What is CHOTU?

CHOTU is **not** a code autocomplete tool. It is a complete autonomous AI software engineer that:

- **Understands** your entire codebase via RAG (Retrieval-Augmented Generation)
- **Plans** complex tasks by breaking them into subtasks
- **Writes** production-quality code using tool-calling agents
- **Debugs** errors by reading stack traces and fixing root causes
- **Generates** tests and runs them automatically
- **Learns** your coding preferences over time
- **Runs fully locally** via Ollama — no API keys, no cloud, no data leaks

---

## Architecture

```
┌─────────────────────────────────────────────┐
│              Interface Layer                 │
│         CLI  ·  FastAPI  ·  Dashboard        │
└──────────────────┬──────────────────────────┘
                   │
┌──────────────────▼──────────────────────────┐
│             AI Agent System                  │
│  Planner · Coder · Debugger · Tester · Refactor │
└──────────┬──────────────┬───────────────────┘
           │              │
┌──────────▼────┐  ┌──────▼──────────────────┐
│   Codebase    │  │    Tool Execution        │
│  Intelligence │  │  read/write · terminal  │
│  AST · RAG    │  │  tests · git · search   │
│  Graph · Emb  │  └─────────────────────────┘
└──────────┬────┘
           │
┌──────────▼────────────────────────────────┐
│              Ollama (Local LLMs)           │
│  deepseek-coder · llama3 · nomic-embed    │
└───────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running

### 1. Clone and install

```bash
git clone https://github.com/yourusername/chotu.git
cd chotu
python -m venv venv
source venv/Scripts/activate # On Windows
pip install -r requirements.txt
pip install -e .
```

### 2. Pull Ollama models

```bash
# Start Ollama
ollama serve

# In another terminal, pull models:
ollama pull dolphin3:latest      # Planning/Chat
ollama pull dolphin3:8b          # Coding/Embeddings

# Note: The project is configured to use your available models:
# - dolphin3:8b
# - nous-hermes2-mixtral:latest
```

### 3. Initialize CHOTU

```bash
chotu init
```

### 4. Index your project

```bash
chotu index /path/to/your/project
```

### 5. Start using it!

```bash
# Start interactive chat (New!)
chotu chat

# Ask CHOTU to write code
chotu ask "add a /health endpoint to app.py"

# Plan a complex task
chotu plan "add JWT authentication to this Flask app"

# Debug an error
chotu debug "NameError: name 'db' is not defined at line 42"

# Search your codebase
chotu search "authentication middleware"

# Start the web dashboard
chotu serve
# Then open http://localhost:8000/dashboard
```

---

## CLI Reference

| Command | Description | Example |
|---------|-------------|---------|
| `chotu init` | Create config file | `chotu init` |
| `chotu index <path>` | Index a project | `chotu index ./myapp` |
| `chotu chat` | Start interactive chat | `chotu chat` |
| `chotu ask <prompt>` | Ask any agent | `chotu ask "refactor utils.py"` |
| `chotu ask <prompt> -a coder` | Use specific agent | `chotu ask "write tests" -a tester` |
| `chotu plan <prompt>` | Get a task plan | `chotu plan "add pagination"` |
| `chotu debug <error>` | Debug an error | `chotu debug "TypeError: ..."` |
| `chotu search <query>` | Search codebase | `chotu search "database models"` |
| `chotu status` | Show system status | `chotu status` |
| `chotu serve` | Start API server | `chotu serve --port 8000` |
| `chotu memory show` | Show memory/prefs | `chotu memory show` |
| `chotu memory set <k> <v>` | Set a preference | `chotu memory set style "Google docstrings"` |
| `chotu feedback <id> accept` | Teach CHOTU | `chotu feedback 3 accept` |

---

## API Server

Start the server:
```bash
chotu serve
```

---

## Project Structure

```
chotu/
├── devmind/
│   ├── cli.py              # Click CLI
│   ├── server.py           # FastAPI + WebSocket server
│   ├── config.py           # Configuration
│   ├── agents/             # AI Agents (Planner, Coder, Debugger, Tester, Refactor)
│   ├── intelligence/       # Codebase Intelligence (Parser, Chunker, Embedder, RAG)
│   ├── tools/              # Tool execution (file, terminal, git)
│   ├── memory/             # SQLite memory system
│   └── llm/                # Ollama client + model router
├── tests/                  # pytest test suite
├── requirements.txt
├── setup.py
└── docker-compose.yml
```

---

## License

MIT — use it, fork it, ship it.

