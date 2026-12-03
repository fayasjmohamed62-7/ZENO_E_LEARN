# ZENO AI — Local Agent Studio

**Think. Plan. Act.**
Your private, multi-skill local AI workspace powered by FastAPI, SQLite, and Qwen2.5:7B via Ollama.

## Overview
ZENO AI delivers an offline-first agent experience on consumer laptops (such as ASUS TUF A15 with 16 GB RAM). It avoids heavy frameworks and cloud dependencies, providing deterministic role routing, whitelisted tool execution, persistent session management, and local document retrieval with citation transparency.

All specialized personas run through **one single local model process** (`qwen2.5:7b`) without pretending that role specialization multiplies underlying parameters.

## Core Capabilities
- **Adaptive Specialist Routing**: Automatically directs queries to specialized personas (Conversation, Code, Planning, Document, Research, Verification).
- **Execution Effort Modes**:
  - `Fast`: Single direct model generation.
  - `Balanced`: Focused planning and whitelisted tool execution.
  - `Deep`: Multi-step reasoning with output verification.
- **Auditable Whitelisted Tools**:
  - `calculator`: AST-parsed secure arithmetic (no `eval`/`exec`).
  - `clock`: Real server date, time, and timezone metadata.
  - `document_search`: SQLite full-text search across uploaded files with excerpt and page references.
  - `encyclopedia`: Optional offline-safe knowledge lookup (disabled by default).
- **Document RAG Grounding**: Ingestion and semantic chunking for PDF, TXT, and Markdown files.
- **Dual Theme Consumer UI**: Responsive, accessible interface featuring both Light and Dark modes with instant toggling.
- **Persistent Sessions**: Threaded conversation history stored in SQLite.

## System Architecture

```mermaid
flowchart TD
    Client["Browser UI (Vanilla JS & Modern CSS)"]
    API["FastAPI App (127.0.0.1:8000)"]
    Router["Adaptive Router (Rules + Model Fallback)"]
    Orchestrator["Agent Orchestrator (Fast / Balanced / Deep)"]
    Ollama["Ollama Engine (qwen2.5:7b)"]
    Tools["Tool Registry (AST Calculator, Clock, Doc Search)"]
    SQLite[("SQLite DB (WAL Mode, FTS5)")]

    Client -->|HTTP / JSON| API
    API --> Router
    Router --> Orchestrator
    Orchestrator --> Tools
    Orchestrator --> Ollama
    API --> SQLite
    Tools --> SQLite
```

## Quick Start
1. Ensure Ollama is installed and run:
   ```powershell
   ollama pull qwen2.5:7b
   ```
2. Set up virtual environment and dependencies:
   ```powershell
   py -3.11 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
3. Start the application:
   ```powershell
   python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
4. Access the web interface at `http://127.0.0.1:8000`.

## API Endpoints
- `GET /api/health`: System status, Ollama availability, and model detection.
- `GET /api/capabilities`: Implemented roles, effort levels, and tool definitions.
- `POST /api/chat`: Primary conversation endpoint with mode, effort, and tool orchestration.
- `GET /api/conversations`: List stored conversations.
- `POST /api/conversations`: Create a new conversation thread.
- `GET /api/conversations/{id}`: Retrieve message history for a conversation.
- `DELETE /api/conversations/{id}`: Delete a conversation.
- `GET /api/documents`: List uploaded documents and chunks.
- `POST /api/documents`: Upload and chunk PDF/TXT/MD files.
- `DELETE /api/documents/{id}`: Delete an uploaded document and its chunks.

## Running Tests
Run the test suite using pytest:
```powershell
python -m pytest -q
```
