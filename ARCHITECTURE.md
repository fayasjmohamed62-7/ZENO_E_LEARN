# System Architecture

## Architecture Overview
ZENO AI is an offline-first single-user application architected for consumer hardware. It coordinates a single local Qwen2.5:7B instance through specialized prompt contracts, deterministic routing, safe tool interfaces, and SQLite persistence.

```
+---------------------------------------------------------------+
|                      Browser Frontend                         |
|         (HTML5, Responsive Dual-Theme CSS, Vanilla JS)        |
+-------------------------------+-------------------------------+
                                |
                                | HTTP REST / Static
                                v
+---------------------------------------------------------------+
|                        FastAPI Backend                        |
|                                                               |
|  [routes/health]       [routes/chat]     [routes/documents]   |
|  [routes/conversations]                                       |
+-------------------------------+-------------------------------+
                                |
        +-----------------------+-----------------------+
        |                                               |
        v                                               v
+-----------------------------+         +-------------------------------+
|      Services Layer         |         |         Agent Layer           |
|                             |         |                               |
| - ChatService               |         | - Router (Heuristics + Model) |
| - MemoryService             |         | - Orchestrator (State Machine)|
| - DocumentService (FTS5)    |         | - Planner (Structured Steps)  |
| - OllamaClient (Async HTTP) |         | - Roles (6 Personas)          |
| - Telemetry (Step Timers)   |         | - Validator (Tool & Citation) |
+--------------+--------------+         +---------------+---------------+
               |                                        |
               +-------------------+--------------------+
                                   |
                                   v
+---------------------------------------------------------------+
|                         Tools Layer                           |
|  - Calculator (AST Whitelist)                                 |
|  - Clock (System Time & TZ)                                   |
|  - Documents (Local Chunk Search)                             |
|  - Encyclopedia (Optional Online Knowledge)                   |
+---------------------------------------------------------------+
                                   |
                  +----------------+----------------+
                  |                                 |
                  v                                 v
+-------------------------------+ +-----------------------------+
|        Local Storage          | |      Local Ollama Engine    |
|  SQLite (WAL, FTS5)           | |  http://127.0.0.1:11434     |
|  - conversations, messages    | |  Model: qwen2.5:7b          |
|  - documents, chunks, events  | |  Single Async Semaphore (1) |
+-------------------------------+ +-----------------------------+
```

## Key Principles
1. **Single Model Reuse**: The system does not attempt to instantiate multiple model copies. All six specialist personas share one Qwen2.5:7B instance governed by an asynchronous concurrency semaphore.
2. **Safe Tool Boundary**: Mathematical expressions are evaluated via AST traversal (`ast.parse`) with strict whitelists on operators and functions. No shell execution, arbitrary Python code execution, or dynamic filesystem exploration is permitted.
3. **Grounding & Retrieval**: Document search splits uploaded texts into sliding-window chunks with persistent metadata. Searches utilize SQLite FTS5 with fallback to case-insensitive LIKE queries.
4. **Transparent Execution Trace**: Each user turn produces a structured audit trace logging routing decisions, tool invocations, parameters, results, and step durations.
