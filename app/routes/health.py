from fastapi import APIRouter
from app.schemas import HealthResponse, CapabilitiesResponse, ToolCapability
from app.services.ollama_client import OllamaClient
from app.tools.registry import TOOL_DEFINITIONS
from app.agent.roles import ROLE_CONFIGS
from app.config import settings

router = APIRouter(prefix="/api", tags=["health"])

@router.get("/health", response_model=HealthResponse)
async def health_check():
    status_info = await OllamaClient.check_health()
    return HealthResponse(
        app="zeno-ai",
        version="1.0.0",
        ollama_connected=status_info["connected"],
        model_available=status_info["model_available"],
        model_name=status_info["model_name"],
        status=status_info["status"],
        detail=status_info["detail"]
    )

@router.get("/capabilities", response_model=CapabilitiesResponse)
async def get_capabilities():
    roles = [cfg["display_name"] for cfg in ROLE_CONFIGS.values()]
    effort_levels = ["fast", "balanced", "deep"]
    tools = [
        ToolCapability(
            name=t["function"]["name"],
            description=t["function"]["description"],
            parameters=t["function"]["parameters"]
        )
        for t in TOOL_DEFINITIONS
    ]
    return CapabilitiesResponse(
        roles=roles,
        effort_levels=effort_levels,
        tools=tools,
        model_concurrency=settings.max_model_concurrency
    )
