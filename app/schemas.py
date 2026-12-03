from typing import List, Optional, Any, Dict
from pydantic import BaseModel, Field

class HealthResponse(BaseModel):
    app: str = "zeno-ai"
    version: str = "1.0.0"
    ollama_connected: bool
    model_available: bool
    model_name: str
    status: str
    detail: str

class ToolCapability(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any]

class CapabilitiesResponse(BaseModel):
    roles: List[str]
    effort_levels: List[str]
    tools: List[ToolCapability]
    model_concurrency: int

class ToolTraceItem(BaseModel):
    stage: str
    tool_name: Optional[str] = None
    input: Optional[Any] = None
    output: Optional[Any] = None
    elapsed_ms: float = 0.0
    status: str = "ok"

class DocumentSourceItem(BaseModel):
    document_id: str
    filename: str
    page: Optional[int] = None
    chunk_index: int
    excerpt: str

class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=16000)
    mode: str = Field(default="auto", pattern="^(auto|chat|code|plan|docs|quick|deep|visual|exam|practice|socratic)$")
    effort: str = Field(default="balanced", pattern="^(fast|balanced|deep)$")
    depth_level: str = Field(default="student", pattern="^(eli5|student|engineer|theory)$")
    document_ids: Optional[List[str]] = None

class ConceptChip(BaseModel):
    term: str
    parent_topic: str = "General"
    micro_def: str = ""

class WidgetItem(BaseModel):
    type: str
    title: str
    data: Dict[str, Any] = Field(default_factory=dict)

class NextAction(BaseModel):
    label: str
    intent: str
    prompt: str

class ZenoTurnResponse(BaseModel):
    title: str
    mode_used: str = "quick"
    depth_level: str = "student"
    learning_objectives: List[str] = Field(default_factory=list)
    explanation_md: str
    concept_chips: List[ConceptChip] = Field(default_factory=list)
    widgets: List[WidgetItem] = Field(default_factory=list)
    next_actions: List[NextAction] = Field(default_factory=list)

class ChatResponse(BaseModel):
    conversation_id: str
    message_id: str
    reply: str
    selected_role: str
    trace: List[ToolTraceItem] = Field(default_factory=list)
    sources: List[DocumentSourceItem] = Field(default_factory=list)
    elapsed_ms: float = 0.0
    structured: Optional[ZenoTurnResponse] = None

class MorphRequest(BaseModel):
    topic: str = ""
    explanation_md: str
    target_depth: str = Field(..., pattern="^(eli5|student|engineer|theory)$")

class MorphResponse(BaseModel):
    depth_level: str
    explanation_md: str

class FeynmanCheckRequest(BaseModel):
    concept: str
    reference_explanation: str
    user_explanation: str

class FeynmanCheckResponse(BaseModel):
    clarity_score: int = Field(ge=0, le=100)
    nailed_it: str
    missing_piece: str

class QuizAttemptRequest(BaseModel):
    topic: str
    question: str
    selected_option: str
    correct_option: str
    confidence: str = Field(..., pattern="^(guessing|sure|certain)$")
    is_correct: bool
    correction: Optional[str] = None

class ConceptLogRequest(BaseModel):
    term: str
    parent_topic: str = "General"
    micro_def: str = ""
    mastery_status: str = Field(default="exploring", pattern="^(exploring|mastered|misconception)$")

class FlashcardCreateRequest(BaseModel):
    topic: str
    front: str
    back: str
    source_type: str = "manual"

class NoteChapter(BaseModel):
    chapter_number: int
    title: str
    summary: str
    prompt: str

class NoteRoadmapResponse(BaseModel):
    document_id: str
    filename: str
    chunk_count: int
    chapters: List[NoteChapter]

class ConversationCreateRequest(BaseModel):
    title: Optional[str] = None

class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int

class MessageItem(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    selected_role: Optional[str] = None
    created_at: str

class ConversationDetail(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    messages: List[MessageItem]

class DocumentItem(BaseModel):
    id: str
    filename: str
    file_type: str
    size_bytes: int
    chunk_count: int
    created_at: str

class DocumentUploadResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    size_bytes: int
    chunk_count: int
    message: str
