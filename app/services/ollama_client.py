import asyncio
from typing import List, Dict, Any, Optional
import httpx
from app.config import settings

class OllamaClient:
    _semaphore = asyncio.Semaphore(settings.max_model_concurrency)

    @classmethod
    async def check_health(cls) -> Dict[str, Any]:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/tags"
        try:
            timeout_cfg = httpx.Timeout(4.0, connect=2.0)
            async with httpx.AsyncClient(timeout=timeout_cfg) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    models = [m.get("name", "") for m in data.get("models", [])]
                    has_model = any(
                        settings.ollama_model in m or m.startswith(settings.ollama_model)
                        for m in models
                    )
                    return {
                        "connected": True,
                        "model_available": has_model,
                        "model_name": settings.ollama_model,
                        "models_found": models,
                        "status": "ready" if has_model else "model_missing",
                        "detail": "Ollama connected and model ready" if has_model else f"Ollama is running, but '{settings.ollama_model}' is not installed. Run: ollama pull {settings.ollama_model}"
                    }
                return {
                    "connected": False,
                    "model_available": False,
                    "model_name": settings.ollama_model,
                    "status": "offline",
                    "detail": f"Ollama returned HTTP status {resp.status_code}"
                }
        except Exception as exc:
            return {
                "connected": False,
                "model_available": False,
                "model_name": settings.ollama_model,
                "status": "offline",
                "detail": f"Cannot connect to Ollama at {settings.ollama_base_url}. Ensure Ollama is running ('ollama serve')."
            }

    @classmethod
    async def chat(
        cls,
        messages: List[Dict[str, Any]],
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: float = 0.3,
        num_predict: int = 1024,
        format_type: Optional[str] = None
    ) -> Dict[str, Any]:
        url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
        payload: Dict[str, Any] = {
            "model": settings.ollama_model,
            "messages": messages,
            "stream": False,
            "keep_alive": settings.ollama_keep_alive,
            "options": {
                "temperature": temperature,
                "num_ctx": settings.ollama_num_ctx,
                "num_predict": num_predict
            }
        }
        if tools:
            payload["tools"] = tools
        if format_type:
            payload["format"] = format_type

        async with cls._semaphore:
            attempts = 2
            last_error = None
            timeout_cfg = httpx.Timeout(settings.model_timeout_seconds, connect=3.0)
            for attempt in range(attempts):
                try:
                    async with httpx.AsyncClient(timeout=timeout_cfg) as client:
                        resp = await client.post(url, json=payload)
                        if resp.status_code == 200:
                            return resp.json()
                        elif resp.status_code == 404:
                            raise RuntimeError(
                                f"Model '{settings.ollama_model}' not found in Ollama. Run: ollama pull {settings.ollama_model}"
                            )
                        else:
                            raise RuntimeError(f"Ollama returned HTTP {resp.status_code}: {resp.text}")
                except (httpx.ConnectError, httpx.TimeoutException) as exc:
                    last_error = exc
                    if attempt < attempts - 1:
                        await asyncio.sleep(0.5)
                        continue
                    raise RuntimeError(f"Failed to communicate with Ollama: {str(last_error)}")
            raise RuntimeError(f"Failed to communicate with Ollama: {str(last_error)}")
