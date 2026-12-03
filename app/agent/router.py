import re
from typing import Optional, List

class AgentRouter:
    PLAN_KEYWORDS = {
        "plan", "roadmap", "schedule", "routine", "timeline", "study plan", "milestones",
        "steps to", "how to build", "strategy", "curriculum", "breakdown"
    }

    CODE_KEYWORDS = {
        "code", "program", "function", "class", "python", "javascript", "c++", "c program",
        "algorithm", "recursion", "factorial", "loop", "debug", "compile", "sql", "syntax",
        "script", "def ", "int main", "void ", "#include", "import "
    }

    DOC_KEYWORDS = {
        "document", "uploaded", "file", "notes", "pdf", "according to my", "summarize my",
        "in the file", "from the document", "my notes"
    }

    MATH_PATTERNS = [
        re.compile(r'\bcalculate\b', re.IGNORECASE),
        re.compile(r'\bcompute\b', re.IGNORECASE),
        re.compile(r'[\d\)]+\s*[\+\-\*\/]\s*[\(\d]+'),
        re.compile(r'\bsqrt\s*\(', re.IGNORECASE)
    ]

    @classmethod
    def route(
        cls,
        message: str,
        mode: str = "auto",
        has_documents: bool = False
    ) -> str:
        if mode in ("chat", "code", "plan", "docs"):
            return mode

        cleaned = message.lower().strip()

        if has_documents:
            for kw in cls.DOC_KEYWORDS:
                if kw in cleaned:
                    return "docs"

        for pattern in cls.MATH_PATTERNS:
            if pattern.search(cleaned):
                return "code"

        for kw in cls.PLAN_KEYWORDS:
            if kw in cleaned:
                return "plan"

        for kw in cls.CODE_KEYWORDS:
            if kw in cleaned:
                return "code"

        if any(kw in cleaned for kw in cls.DOC_KEYWORDS) and has_documents:
            return "docs"

        return "chat"
