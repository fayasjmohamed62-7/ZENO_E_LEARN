import urllib.parse
from typing import Dict, Any
import httpx
from app.config import settings

def query_encyclopedia(topic: str) -> Dict[str, Any]:
    if not settings.enable_encyclopedia:
        return {
            "status": "disabled",
            "message": "Encyclopedia lookup is disabled in offline mode. Enable ENABLE_ENCYCLOPEDIA=true to use online factual lookup."
        }
    cleaned = topic.strip()
    if not cleaned:
        return {"error": "Topic cannot be empty"}
    encoded = urllib.parse.quote(cleaned.replace(" ", "_"))
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{encoded}"
    try:
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            resp = client.get(url, headers={"User-Agent": "ZENO-AI/1.0 (local-agent)"})
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "status": "ok",
                    "title": data.get("title", cleaned),
                    "summary": data.get("extract", "No extract available."),
                    "source": data.get("content_urls", {}).get("desktop", {}).get("page", "")
                }
            elif resp.status_code == 404:
                return {"status": "not_found", "message": f"No encyclopedia article found for '{cleaned}'."}
            else:
                return {"status": "error", "message": f"HTTP {resp.status_code} from encyclopedia service"}
    except Exception as exc:
        return {"status": "error", "message": f"Encyclopedia request failed: {str(exc)}"}
