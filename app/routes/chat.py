from fastapi import APIRouter, HTTPException
from app.schemas import ChatRequest, ChatResponse
from app.services.chat_service import ChatService
from app.services.ollama_client import OllamaClient

router = APIRouter(prefix="/api", tags=["chat"])

@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    cleaned = request.message.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    try:
        response = await ChatService.process_chat(request)
        return response
    except RuntimeError as r_err:
        err_msg = str(r_err)
        if "Failed to communicate with Ollama" in err_msg or "Cannot connect to Ollama" in err_msg:
            raise HTTPException(
                status_code=503,
                detail=f"Ollama local service is offline or unreachable. Please start Ollama with 'ollama serve' and verify model 'qwen2.5:7b'."
            )
        raise HTTPException(status_code=500, detail=err_msg)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(exc)}")
