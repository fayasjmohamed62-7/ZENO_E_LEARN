# Requirements Explained

This document describes each dependency specified in `requirements.txt`.

| Package | Purpose in ZENO AI |
|---|---|
| `fastapi` | High-performance asynchronous web framework providing type-validated REST endpoints, dependency injection, and static file serving. |
| `uvicorn[standard]` | Production-grade ASGI web server with event loop optimizations and reload capabilities. |
| `httpx` | Asynchronous HTTP client used for non-blocking communication with the local Ollama daemon and optional public encyclopedia API. |
| `pydantic` | Data validation and parsing layer ensuring strict types for requests, responses, tool calls, and configuration. |
| `pydantic-settings` | Manages environment-variable configuration loading from `.env` files with type conversion and validation. |
| `python-multipart` | Parser for streaming multipart form-data during file uploads (PDF, TXT, MD). |
| `pypdf` | Local PDF text extraction library that parses page text without cloud services or external binaries. |
| `python-dotenv` | Reads key-value pairs from `.env` into environment variables. |
| `pytest` | Testing framework used to run unit and integration tests across routers, tools, endpoints, and mock Ollama integrations. |

## Standard Library Modules Used
- `sqlite3`: Embedded database engine with WAL journal mode and FTS5 full-text indexing.
- `ast`: Abstract Syntax Tree parsing for safe arithmetic expression evaluation without `eval`.
- `datetime`, `zoneinfo`: Timestamping, session tracking, and real-time clock tool queries.
- `pathlib`, `uuid`: Secure filesystem paths, unique conversation IDs, and document identifiers.
- `asyncio`: Concurrency primitives including model semaphores and non-blocking I/O.
- `json`, `re`: Structured plan extraction and markdown formatting.
