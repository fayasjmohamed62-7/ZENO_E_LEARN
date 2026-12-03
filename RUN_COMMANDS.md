# ZENO AI — Run Commands for Windows 11

## 1. Verify Prerequisites
Open PowerShell and verify Python and Ollama installations:
```powershell
py --version
ollama --version
```

## 2. Pull Qwen2.5:7B Model
Download the required model:
```powershell
ollama pull qwen2.5:7b
ollama list
```

Ensure Ollama is running in the background. If not running as a system tray service, start it in a dedicated terminal:
```powershell
ollama serve
```

## 3. Verify Local Model Responsiveness
```powershell
ollama run qwen2.5:7b "Say: ZENO AI is ready"
```

## 4. Setup Python Environment and Dependencies
From the `zeno-ai` project directory:
```powershell
cd "z:\zeno-ai-astra"
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

If script execution policy prevents activation in PowerShell:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\.venv\Scripts\Activate.ps1
```

Or execute commands directly through the virtual environment binary:
```powershell
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 5. Launch the Server
```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open your browser to:
- App Interface: `http://127.0.0.1:8000`
- Health Status: `http://127.0.0.1:8000/api/health`
- Interactive API Docs: `http://127.0.0.1:8000/docs`

## 6. Run the Test Suite
In a separate terminal with the activated virtual environment:
```powershell
python -m pytest -q
```

## 7. macOS / Linux Equivalents
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## 8. Troubleshooting
- `Address already in use on 11434`: Ollama is already running as a Windows service.
- `Port 8000 busy`: Launch uvicorn on another port with `--port 8080`.
- `Model missing`: Execute `ollama pull qwen2.5:7b`.
- `PDF extraction fails`: Confirm document contains selectable text rather than scanned images without text layers.

