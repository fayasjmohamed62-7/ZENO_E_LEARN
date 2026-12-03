from typing import List
from fastapi import APIRouter, HTTPException
from app.schemas import (
    ConversationCreateRequest,
    ConversationSummary,
    ConversationDetail,
    MessageItem
)
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/api/conversations", tags=["conversations"])

@router.get("", response_model=List[ConversationSummary])
async def list_conversations():
    convs = MemoryService.list_conversations()
    return [
        ConversationSummary(
            id=c["id"],
            title=c["title"],
            created_at=c["created_at"],
            updated_at=c["updated_at"],
            message_count=c["message_count"]
        )
        for c in convs
    ]

@router.post("", response_model=ConversationSummary)
async def create_conversation(req: ConversationCreateRequest):
    conv = MemoryService.create_conversation(title=req.title)
    return ConversationSummary(
        id=conv["id"],
        title=conv["title"],
        created_at=conv["created_at"],
        updated_at=conv["updated_at"],
        message_count=0
    )

@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str):
    conv = MemoryService.get_conversation(conversation_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    messages = [
        MessageItem(
            id=m["id"],
            conversation_id=m["conversation_id"],
            role=m["role"],
            content=m["content"],
            selected_role=m.get("selected_role"),
            created_at=m["created_at"]
        )
        for m in conv.get("messages", [])
    ]
    return ConversationDetail(
        id=conv["id"],
        title=conv["title"],
        created_at=conv["created_at"],
        updated_at=conv["updated_at"],
        messages=messages
    )

@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    deleted = MemoryService.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"status": "deleted", "id": conversation_id}
