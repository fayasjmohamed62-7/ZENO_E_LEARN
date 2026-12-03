from typing import Dict, Any, Callable, List, Optional
from app.tools.calculator import evaluate_expression
from app.tools.clock import get_current_time
from app.tools.documents import search_documents
from app.tools.encyclopedia import query_encyclopedia

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": "Perform accurate mathematical and arithmetic computations using an AST parser. Use for any math expression.",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Mathematical expression such as '(17 * 23) + sqrt(81)'"
                    }
                },
                "required": ["expression"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "clock",
            "description": "Get current real-time date, time, day of week, and timezone of the host system.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "document_search",
            "description": "Search uploaded documents and notes for relevant excerpts and citations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Keywords or question to search within uploaded documents"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "encyclopedia",
            "description": "Search an encyclopedia for verified general knowledge summaries.",
            "parameters": {
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "Specific topic name to look up"
                    }
                },
                "required": ["topic"]
            }
        }
    }
]

class ToolRegistry:
    @staticmethod
    def get_definitions(role: str = "chat", enable_docs: bool = True) -> List[Dict[str, Any]]:
        tools = [t for t in TOOL_DEFINITIONS if t["function"]["name"] in ("calculator", "clock")]
        if enable_docs:
            doc_tool = next(t for t in TOOL_DEFINITIONS if t["function"]["name"] == "document_search")
            tools.append(doc_tool)
        if role in ("research", "balanced", "deep"):
            encyclopedia_tool = next(t for t in TOOL_DEFINITIONS if t["function"]["name"] == "encyclopedia")
            tools.append(encyclopedia_tool)
        return tools

    @staticmethod
    def execute(tool_name: str, arguments: Dict[str, Any], context_document_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        if tool_name == "calculator":
            expr = str(arguments.get("expression", ""))
            return evaluate_expression(expr)
        elif tool_name == "clock":
            return get_current_time()
        elif tool_name == "document_search":
            q = str(arguments.get("query", ""))
            return search_documents(query=q, document_ids=context_document_ids)
        elif tool_name == "encyclopedia":
            t = str(arguments.get("topic", ""))
            return query_encyclopedia(t)
        else:
            return {"error": f"Tool '{tool_name}' is not registered."}
