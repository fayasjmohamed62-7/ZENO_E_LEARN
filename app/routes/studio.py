from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.schemas import (
    ChatRequest,
    ZenoTurnResponse,
    MorphRequest,
    MorphResponse,
    FeynmanCheckRequest,
    FeynmanCheckResponse,
    QuizAttemptRequest,
    ConceptLogRequest,
    FlashcardCreateRequest,
    NoteChapter,
    NoteRoadmapResponse,
)
from app.services.structured_llm import (
    generate_structured_turn,
    morph_explanation,
    evaluate_feynman,
)
from app.services.learning_memory import LearningMemoryService
from app.services.document_service import DocumentService

router = APIRouter(prefix="/api", tags=["studio"])

@router.post("/studio/chat", response_model=ZenoTurnResponse)
async def studio_chat(request: ChatRequest):
    memory_snippets = LearningMemoryService.get_relevant_memory_snippets(request.message, limit=3)
    doc_snippets: List[str] = []
    if request.document_ids:
        chunks = DocumentService.search_chunks(request.message, document_ids=request.document_ids, limit=3)
        doc_snippets = [c.get("content", "") for c in chunks if c.get("content")]

    turn = await generate_structured_turn(
        user_message=request.message,
        mode=request.mode,
        depth_level=request.depth_level,
        memory_snippets=memory_snippets,
        doc_snippets=doc_snippets,
    )

    for chip in turn.concept_chips:
        LearningMemoryService.upsert_concept_node(
            term=chip.term,
            parent_topic=chip.parent_topic or turn.title,
            micro_def=chip.micro_def,
            mastery_status="exploring",
        )
        if turn.title and chip.term.lower() != turn.title.lower():
            LearningMemoryService.add_concept_edge(turn.title, chip.term, "introduces")

    return turn

@router.post("/morph", response_model=MorphResponse)
async def morph_endpoint(request: MorphRequest):
    return await morph_explanation(
        topic=request.topic,
        explanation_md=request.explanation_md,
        target_depth=request.target_depth,
    )

@router.post("/feynman", response_model=FeynmanCheckResponse)
async def feynman_endpoint(request: FeynmanCheckRequest):
    return await evaluate_feynman(
        concept=request.concept,
        reference_explanation=request.reference_explanation,
        user_explanation=request.user_explanation,
    )

@router.post("/upload-notes", response_model=NoteRoadmapResponse)
async def upload_notes(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    doc = DocumentService.ingest_file(filename=file.filename, content=content)
    chunks = DocumentService.get_document_chunks(doc.id, limit=6)
    chapters: List[NoteChapter] = []
    for idx, ch in enumerate(chunks[:6], start=1):
        text = ch.get("content", "").strip()
        first_line = text.splitlines()[0][:60] if text else f"Section {idx}"
        chapters.append(
            NoteChapter(
                chapter_number=idx,
                title=first_line or f"Chapter {idx}",
                summary=text[:180] + ("..." if len(text) > 180 else ""),
                prompt=f"Teach me Chapter {idx} ({first_line}) from my uploaded notes with a visual diagram and a quick check.",
            )
        )
    if not chapters:
        chapters.append(
            NoteChapter(
                chapter_number=1,
                title=file.filename,
                summary="Uploaded study material ready for interactive exploration.",
                prompt=f"Summarize the key concepts from {file.filename}.",
            )
        )

    return NoteRoadmapResponse(
        document_id=doc.id,
        filename=doc.filename,
        chunk_count=doc.chunk_count,
        chapters=chapters,
    )

@router.get("/memory/constellation")
async def get_constellation():
    return LearningMemoryService.get_constellation()

@router.post("/memory/concept")
async def log_concept(request: ConceptLogRequest):
    return LearningMemoryService.upsert_concept_node(
        term=request.term,
        parent_topic=request.parent_topic,
        micro_def=request.micro_def,
        mastery_status=request.mastery_status,
    )

@router.post("/memory/quiz-attempt")
async def log_quiz_attempt(request: QuizAttemptRequest):
    return LearningMemoryService.record_quiz_attempt(
        topic=request.topic,
        question=request.question,
        selected_option=request.selected_option,
        correct_option=request.correct_option,
        confidence=request.confidence,
        is_correct=request.is_correct,
        correction=request.correction,
    )

@router.get("/memory/flashcards")
async def list_flashcards():
    return {"flashcards": LearningMemoryService.list_flashcards()}

@router.post("/memory/flashcards")
async def create_flashcard(request: FlashcardCreateRequest):
    return LearningMemoryService.add_flashcard(
        topic=request.topic,
        front=request.front,
        back=request.back,
        source_type=request.source_type,
    )

@router.delete("/memory")
async def clear_memory():
    LearningMemoryService.clear_learning_memory()
    return {"status": "cleared"}

