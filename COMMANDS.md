# ZENO AI — Windows PowerShell Commands

All commands run from the project root: z:\zeno-ai-astra

## Prerequisites
- Python 3.11+ (with the py launcher)
- Ollama installed
- Node.js + npm (for the frontend)

## 1. Start Ollama (Local LLM)
`powershell
ollama serve
ollama pull qwen2.5:7b
`

## 2. Set Up Python Environment and Dependencies
`powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
`

If PowerShell blocks script execution:
`powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
`

Or bypass activation and call the venv binary directly:
`powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
`

## 3. Build the Frontend (Required for the Backend-Served UI)
The FastAPI backend serves the built frontend from zeno-ai-frontend/dist.
`powershell
cd zeno-ai-frontend
npm install
npm run build
cd ..
`

## 4. Start Backend (FastAPI on Port 8000)
`powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
`

Open in your browser:
- App Interface: http://127.0.0.1:8000
- Health Status: http://127.0.0.1:8000/api/health
- Interactive API Docs: http://127.0.0.1:8000/docs

## 5. Frontend Dev Server (Optional, hot reload)
Runs on port 5173 and proxies /api to the backend on port 8000:
`powershell
cd zeno-ai-frontend
npm install
npm run dev
`

## 6. Run Automated Tests
`powershell
.\.venv\Scripts\python.exe -m pytest -v
`

## 7. macOS / Linux Equivalents
`ash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
cd zeno-ai-frontend && npm install && npm run build && cd ..
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
python -m pytest -q
`

## Troubleshooting
- Address already in use on 11434: Ollama is already running as a Windows service.
- Port 8000 busy: Launch uvicorn on another port with --port 8080 and update VITE_API_BASE_URL plus CORS accordingly.
- Model missing: Execute ollama pull qwen2.5:7b.
- PowerShell activation blocked: run Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process first, then activate.
- Frontend build not found: Run 
pm run build inside zeno-ai-frontend, or run 
pm run dev on port 5173 alongside the backend.
- PDF extraction fails: Confirm the document contains selectable text rather than scanned images without text layers.
