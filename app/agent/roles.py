from typing import Dict, Any, List
from app.agent.prompts import (
    BASE_SYSTEM_PROMPT,
    CHAT_PROMPT,
    CODE_PROMPT,
    PLAN_PROMPT,
    DOCS_PROMPT,
    RESEARCH_PROMPT,
    VERIFY_PROMPT,
)

ROLE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "chat": {
        "display_name": "Conversation Specialist",
        "system_prompt": f"{BASE_SYSTEM_PROMPT}\n\n{CHAT_PROMPT}",
        "temperature": 0.4,
        "num_predict": 1024,
        "tools": ["clock"]
    },
    "code": {
        "display_name": "Code Specialist",
        "system_prompt": f"{BASE_SYSTEM_PROMPT}\n\n{CODE_PROMPT}",
        "temperature": 0.2,
        "num_predict": 1536,
        "tools": ["calculator", "clock"]
    },
    "plan": {
        "display_name": "Planning Specialist",
        "system_prompt": f"{BASE_SYSTEM_PROMPT}\n\n{PLAN_PROMPT}",
        "temperature": 0.3,
        "num_predict": 1280,
        "tools": ["clock"]
    },
    "docs": {
        "display_name": "Document Specialist",
        "system_prompt": f"{BASE_SYSTEM_PROMPT}\n\n{DOCS_PROMPT}",
        "temperature": 0.2,
        "num_predict": 1024,
        "tools": ["document_search"]
    },
    "research": {
        "display_name": "Research Specialist",
        "system_prompt": f"{BASE_SYSTEM_PROMPT}\n\n{RESEARCH_PROMPT}",
        "temperature": 0.3,
        "num_predict": 1280,
        "tools": ["calculator", "clock", "encyclopedia", "document_search"]
    },
    "verify": {
        "display_name": "Verification Specialist",
        "system_prompt": f"{BASE_SYSTEM_PROMPT}\n\n{VERIFY_PROMPT}",
        "temperature": 0.1,
        "num_predict": 800,
        "tools": []
    }
}
