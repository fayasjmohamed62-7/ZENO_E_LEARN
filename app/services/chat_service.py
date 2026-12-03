import uuid
from typing import Dict, Any, List, Optional
from app.schemas import ChatRequest, ChatResponse, ToolTraceItem, DocumentSourceItem
from app.services.memory_service import MemoryService
from app.services.telemetry import TelemetryTracker
from app.agent.orchestrator import AgentOrchestrator

class ChatService:
    @classmethod
    async def process_chat(cls, request: ChatRequest) -> ChatResponse:
        telemetry = TelemetryTracker()
        conversation_id = request.conversation_id or str(uuid.uuid4())

        user_msg_id = MemoryService.save_message(
            conversation_id=conversation_id,
            role="user",
            content=request.message
        )

        orchestrator = AgentOrchestrator(
            conversation_id=conversation_id,
            telemetry=telemetry,
            mode=request.mode,
            effort=request.effort,
            document_ids=request.document_ids
        )

        reply, selected_role, sources = await orchestrator.run(
            user_message=request.message
        )

        assistant_msg_id = MemoryService.save_message(
            conversation_id=conversation_id,
            role="assistant",
            content=reply,
            selected_role=selected_role
        )

        for trace_item in telemetry.traces:
            MemoryService.record_tool_event(
                conversation_id=conversation_id,
                message_id=assistant_msg_id,
                stage=trace_item.stage,
                tool_name=trace_item.tool_name,
                input_payload=trace_item.input,
                output_payload=trace_item.output,
                elapsed_ms=trace_item.elapsed_ms,
                status=trace_item.status
            )

        return ChatResponse(
            conversation_id=conversation_id,
            message_id=assistant_msg_id,
            reply=reply,
            selected_role=selected_role,
            trace=telemetry.traces,
            sources=sources,
            elapsed_ms=telemetry.total_elapsed_ms()
        )
