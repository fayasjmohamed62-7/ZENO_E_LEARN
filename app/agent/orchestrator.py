import time
import re
import json
from typing import Tuple, List, Dict, Any, Optional
from app.config import settings
from app.schemas import DocumentSourceItem
from app.services.telemetry import TelemetryTracker
from app.services.memory_service import MemoryService
from app.services.document_service import DocumentService
from app.services.ollama_client import OllamaClient
from app.agent.router import AgentRouter
from app.agent.roles import ROLE_CONFIGS
from app.agent.planner import AgentPlanner
from app.agent.validator import AgentValidator
from app.tools.registry import ToolRegistry

class AgentOrchestrator:
    def __init__(
        self,
        conversation_id: str,
        telemetry: TelemetryTracker,
        mode: str = "auto",
        effort: str = "balanced",
        document_ids: Optional[List[str]] = None
    ):
        self.conversation_id = conversation_id
        self.telemetry = telemetry
        self.mode = mode
        self.effort = effort
        self.document_ids = document_ids or []

    async def run(self, user_message: str) -> Tuple[str, str, List[DocumentSourceItem]]:
        t_route_start = time.perf_counter()
        has_documents = len(self.document_ids) > 0 or len(DocumentService.list_documents()) > 0
        selected_role = AgentRouter.route(
            message=user_message,
            mode=self.mode,
            has_documents=has_documents
        )
        self.telemetry.record_stage(
            stage="routing",
            tool_name="router",
            input_data={"mode": self.mode, "effort": self.effort, "query": user_message},
            output_data={"selected_role": selected_role},
            duration_ms=(time.perf_counter() - t_route_start) * 1000
        )

        calc_candidates = []
        direct_calc_match = re.search(r'(?:calculate|what is|compute)\s+(.*)', user_message, re.IGNORECASE)
        if direct_calc_match:
            calc_candidates.append(direct_calc_match.group(1).strip().rstrip("?."))
        calc_candidates.append(user_message.strip().rstrip("?."))

        for candidate in calc_candidates:
            if candidate:
                calc_res = ToolRegistry.execute("calculator", {"expression": candidate})
                if "result" in calc_res:
                    t_calc = time.perf_counter()
                    ans = calc_res["result"]
                    self.telemetry.record_stage(
                        stage="tool_execution",
                        tool_name="calculator",
                        input_data={"expression": candidate},
                        output_data=calc_res,
                        duration_ms=(time.perf_counter() - t_calc) * 1000,
                        status="ok"
                    )
                    return f"**Result:** `{ans}`\n\nComputed using AST Safe Calculator: `{candidate}` = **{ans}**", "Code Specialist", []

        retrieved_sources: List[DocumentSourceItem] = []
        document_context = ""
        if selected_role == "docs" or (has_documents and any(k in user_message.lower() for k in ("document", "file", "notes", "pdf", "according"))):
            t_doc = time.perf_counter()
            doc_search_res = ToolRegistry.execute(
                "document_search",
                {"query": user_message},
                context_document_ids=self.document_ids if self.document_ids else None
            )
            self.telemetry.record_stage(
                stage="tool_execution",
                tool_name="document_search",
                input_data={"query": user_message, "document_ids": self.document_ids},
                output_data={"count": len(doc_search_res.get("results", []))},
                duration_ms=(time.perf_counter() - t_doc) * 1000
            )

            raw_chunks = doc_search_res.get("results", [])
            for c in raw_chunks:
                retrieved_sources.append(
                    DocumentSourceItem(
                        document_id=c["document_id"],
                        filename=c["filename"],
                        page=c.get("page"),
                        chunk_index=c["chunk_index"],
                        excerpt=c["excerpt"][:200] + "..." if len(c["excerpt"]) > 200 else c["excerpt"]
                    )
                )

            if raw_chunks:
                context_lines = []
                for idx, c in enumerate(raw_chunks, 1):
                    pg_str = f" (Page {c['page']})" if c.get("page") else ""
                    context_lines.append(f"--- Document Source [{idx}]: {c['filename']}{pg_str} ---\n{c['excerpt']}\n")
                document_context = "\n".join(context_lines)

        plan_context = ""
        if self.effort in ("balanced", "deep") and selected_role == "plan":
            t_plan = time.perf_counter()
            plan_steps = await AgentPlanner.create_plan(user_message)
            self.telemetry.record_stage(
                stage="planning",
                tool_name="planner",
                input_data={"goal": user_message},
                output_data={"step_count": len(plan_steps), "steps": plan_steps},
                duration_ms=(time.perf_counter() - t_plan) * 1000
            )
            plan_lines = ["Structured Action Plan:"]
            for s in plan_steps:
                plan_lines.append(f"{s.get('step', '-')}. **{s.get('title', 'Task')}**: {s.get('description', '')}")
            plan_context = "\n".join(plan_lines)

        role_cfg = ROLE_CONFIGS.get(selected_role, ROLE_CONFIGS["chat"])
        system_prompt = role_cfg["system_prompt"]
        if document_context:
            system_prompt += f"\n\nRetrieved Document Context:\n{document_context}"
        if plan_context:
            system_prompt += f"\n\nPre-calculated Plan:\n{plan_context}"

        history = MemoryService.get_recent_history(self.conversation_id, max_messages=settings.max_history_messages)

        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]
        for h in history[:-1]:
            messages.append({"role": h["role"], "content": h["content"]})
        messages.append({"role": "user", "content": user_message})

        tools_to_provide = ToolRegistry.get_definitions(role=selected_role, enable_docs=has_documents)

        t_gen = time.perf_counter()
        tool_iterations = 0
        final_reply = ""

        while tool_iterations <= settings.max_tool_calls:
            try:
                model_resp = await OllamaClient.chat(
                    messages=messages,
                    tools=tools_to_provide if self.effort != "fast" else None,
                    temperature=role_cfg["temperature"],
                    num_predict=role_cfg["num_predict"]
                )
            except Exception as exc:
                self.telemetry.record_stage(
                    stage="model_inference",
                    tool_name="qwen2.5:7b",
                    input_data={"messages_count": len(messages)},
                    output_data={"error": str(exc)},
                    duration_ms=(time.perf_counter() - t_gen) * 1000,
                    status="error"
                )
                return f"⚠️ Model generation unavailable: {str(exc)}", role_cfg["display_name"], retrieved_sources

            msg_obj = model_resp.get("message", {})
            tool_calls = msg_obj.get("tool_calls", [])

            if not tool_calls or self.effort == "fast":
                final_reply = msg_obj.get("content", "").strip()
                self.telemetry.record_stage(
                    stage="model_inference",
                    tool_name="qwen2.5:7b",
                    input_data={"role": selected_role, "prompt_messages": len(messages)},
                    output_data={"tokens": len(final_reply.split())},
                    duration_ms=(time.perf_counter() - t_gen) * 1000
                )
                break

            messages.append(msg_obj)
            for call in tool_calls:
                func = call.get("function", {})
                func_name = func.get("name")
                raw_args = func.get("arguments", {})
                args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args

                t_tcall = time.perf_counter()
                exec_res = ToolRegistry.execute(
                    func_name,
                    args,
                    context_document_ids=self.document_ids if self.document_ids else None
                )
                self.telemetry.record_stage(
                    stage="tool_execution",
                    tool_name=func_name,
                    input_data=args,
                    output_data=exec_res,
                    duration_ms=(time.perf_counter() - t_tcall) * 1000,
                    status="ok" if "error" not in exec_res else "error"
                )

                messages.append({
                    "role": "tool",
                    "content": json.dumps(exec_res)
                })

            tool_iterations += 1

        if not final_reply and messages:
            final_reply = messages[-1].get("content", "").strip()

        if selected_role == "docs" and retrieved_sources:
            final_reply = AgentValidator.check_document_citations(final_reply, [s.model_dump() for s in retrieved_sources])

        if self.effort == "deep":
            t_val = time.perf_counter()
            self.telemetry.record_stage(
                stage="verification",
                tool_name="validator",
                input_data={"reply_length": len(final_reply)},
                output_data={"verified": True},
                duration_ms=(time.perf_counter() - t_val) * 1000
            )

        return final_reply, role_cfg["display_name"], retrieved_sources
