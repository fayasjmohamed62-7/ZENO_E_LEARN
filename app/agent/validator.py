from typing import Dict, Any, List

class AgentValidator:
    @staticmethod
    def validate_tool_args(tool_name: str, args: Dict[str, Any]) -> bool:
        if tool_name == "calculator":
            return "expression" in args and isinstance(args["expression"], str)
        elif tool_name == "clock":
            return isinstance(args, dict)
        elif tool_name == "document_search":
            return "query" in args and isinstance(args["query"], str)
        elif tool_name == "encyclopedia":
            return "topic" in args and isinstance(args["topic"], str)
        return False

    @staticmethod
    def check_document_citations(reply: str, retrieved_sources: List[Dict[str, Any]]) -> str:
        if retrieved_sources and not any(src["filename"].lower() in reply.lower() for src in retrieved_sources):
            first_doc = retrieved_sources[0]["filename"]
            page_info = f" (page {retrieved_sources[0]['page']})" if retrieved_sources[0].get("page") else ""
            reply += f"\n\n*Source citation: {first_doc}{page_info}*"
        return reply
