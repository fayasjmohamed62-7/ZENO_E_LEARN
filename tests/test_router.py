from app.agent.router import AgentRouter

def test_router_code_keywords():
    role = AgentRouter.route("Explain recursion and write a C program")
    assert role == "code"

def test_router_math_keywords():
    role = AgentRouter.route("Calculate (17 * 23) + sqrt(81)")
    assert role == "code"

def test_router_planning_keywords():
    role = AgentRouter.route("Plan a 3-day roadmap for Python development")
    assert role == "plan"

def test_router_doc_keywords_with_docs():
    role = AgentRouter.route("According to my uploaded file, what is the conclusion?", has_documents=True)
    assert role == "docs"

def test_router_explicit_mode():
    role = AgentRouter.route("General query", mode="code")
    assert role == "code"
    role2 = AgentRouter.route("Write code", mode="chat")
    assert role2 == "chat"

def test_router_fallback():
    role = AgentRouter.route("Hello, how are you today?")
    assert role == "chat"
